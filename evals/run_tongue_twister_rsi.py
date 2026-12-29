"""11-Language Tongue-Twister Closed-Loop Acoustic RSI Benchmark.

Evaluates the primary tongue twister for each of the 11 Sarvam-supported languages
(en-IN, hi-IN, mr-IN, ta-IN, te-IN, bn-IN, gu-IN, kn-IN, ml-IN, pa-IN, od-IN)
across 2 conditions (Raw vs. RSI-Cleaned = 22 live TTS + 22 live Saaras v4 STT round-trips)
using Sarvam's latest TTS model and EVAL-01 Unicode-aware WER/CER metrics.

Saves:
  - app/static/benchmarks/tongue_twister_11lang_results.json (tiny JSON, no base64 audio)
  - app/static/audio_proofs/tt_<lang>_{raw,clean}.wav (4 best Before/After WAV proof pairs)
"""

from __future__ import annotations

import base64
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from avinya.config import SUPPORTED_LANGUAGES, settings
from avinya.tongue_twister_rsi import load_tongue_twisters, run_single_tongue_twister_rsi


REPO_ROOT = Path(__file__).resolve().parent.parent
BENCHMARK_JSON_PATH = REPO_ROOT / "app" / "static" / "benchmarks" / "tongue_twister_11lang_results.json"
AUDIO_PROOFS_DIR = REPO_ROOT / "app" / "static" / "audio_proofs"

MODEL_LABEL = "Sarvam's latest TTS model"
CORE_PROOF_LANGS: tuple[str, ...] = ("mr-IN", "hi-IN", "en-IN")
SOUTH_EAST_LANGS: tuple[str, ...] = ("ta-IN", "kn-IN", "bn-IN", "te-IN", "ml-IN", "od-IN")
PROOF_PAIR_COUNT = 4


def _pick_primary_twisters(dataset: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select the first (primary) tongue twister for each of the 11 SUPPORTED_LANGUAGES."""
    by_lang: dict[str, dict[str, Any]] = {}
    for entry in dataset:
        code = entry.get("language_code")
        if code in SUPPORTED_LANGUAGES and code not in by_lang:
            by_lang[code] = entry

    missing = [code for code in SUPPORTED_LANGUAGES if code not in by_lang]
    if missing:
        raise ValueError(f"storage/tongue_twisters_11lang.json missing languages: {missing}")

    return [by_lang[code] for code in SUPPORTED_LANGUAGES]


def _classify_outcome(delta_word_acc_pp: float, delta_cer_pp: float, accepted: bool) -> str:
    """Classify per-language RSI result into improved / held / regressed.

    Sign conventions:
      - delta_word_acc_pp > 0 is an improvement (higher word accuracy)
      - delta_cer_pp < 0 is an improvement (lower character error rate)
    """
    if not accepted:
        return "regressed"
    if delta_word_acc_pp == 0.0 and delta_cer_pp == 0.0:
        return "held"
    if (delta_word_acc_pp > 0.0 and delta_cer_pp <= 0.0) or (
        delta_word_acc_pp >= 0.0 and delta_cer_pp < 0.0
    ):
        return "improved"
    if (delta_word_acc_pp < 0.0 and delta_cer_pp >= 0.0) or (
        delta_word_acc_pp <= 0.0 and delta_cer_pp > 0.0
    ):
        return "regressed"
    # Mixed (one metric improved, one slightly worse): break tie by combined percentage-point gain
    net_gain = round(delta_word_acc_pp - delta_cer_pp, 4)
    if net_gain > 0.0:
        return "improved"
    if net_gain < 0.0:
        return "regressed"
    return "held"


def _gain_score(row: dict[str, Any]) -> float:
    """Combined acoustic improvement score (higher = larger word-acc lift + CER drop)."""
    return round(float(row["delta_word_acc_pp"]) - float(row["delta_cer_pp"]), 4)


def _eval_language_with_retry(entry: dict[str, Any], max_retries: int = 1) -> dict[str, Any]:
    """Run live Raw vs. RSI-Cleaned acoustic round-trip for 1 language with 1 transient retry."""
    lang_code = entry["language_code"]
    raw_text = entry["text"]
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        t0 = time.monotonic()
        try:
            res = run_single_tongue_twister_rsi(
                text=raw_text,
                language_code=lang_code,
                expressive=True,
            )
            elapsed_ms = int((time.monotonic() - t0) * 1000)

            raw_wav = base64.b64decode(res["raw_audio_base64"])
            clean_wav = base64.b64decode(res["clean_audio_base64"])
            if not raw_wav or not clean_wav:
                raise RuntimeError(f"Empty WAV payload returned for {lang_code}")

            outcome = _classify_outcome(
                res["delta_word_acc_pp"],
                res["delta_cer_pp"],
                res["accepted"],
            )
            row = {
                "id": entry["id"],
                "language_code": lang_code,
                "language_name": entry["language_name"],
                "script_name": entry["script_name"],
                "target_phonemes": entry["target_phonemes"],
                "english_gloss": entry.get("english_gloss", ""),
                "raw_text": res["raw_text"],
                "cleaned_text": res["cleaned_text"],
                "interventions": res["interventions"],
                "stress_score": res["stress_score"],
                "recommended_pace": res["recommended_pace"],
                "recommended_temperature": res["recommended_temperature"],
                "raw_stt_heard": res["raw_stt_heard"],
                "clean_stt_heard": res["clean_stt_heard"],
                "raw_word_acc": res["raw_word_acc"],
                "clean_word_acc": res["clean_word_acc"],
                "delta_word_acc_pp": res["delta_word_acc_pp"],
                "raw_cer": res["raw_cer"],
                "clean_cer": res["clean_cer"],
                "delta_cer_pp": res["delta_cer_pp"],
                "accepted": res["accepted"],
                "outcome": outcome,
                "proof_audio_raw": None,
                "proof_audio_clean": None,
            }
            return {
                "ok": True,
                "row": row,
                "raw_wav": raw_wav,
                "clean_wav": clean_wav,
                "elapsed_ms": elapsed_ms,
                "attempts": attempt + 1,
            }
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                print(
                    f"[retry] {lang_code} ({entry['id']}) transient error on attempt {attempt + 1}: "
                    f"{type(exc).__name__} — retrying in 2s...",
                    flush=True,
                )
                time.sleep(2.0)

    raise RuntimeError(f"Failed live tongue-twister RSI for {lang_code} after {max_retries + 1} attempts: {last_exc}")


def _select_proof_languages(rows: list[dict[str, Any]], count: int = PROOF_PAIR_COUNT) -> list[str]:
    """Choose 4 languages for Before/After WAV proofs.

    Prioritizes clearest improvements while ideally including mr-IN, hi-IN, en-IN,
    and the highest-gain South/East Indian language (ta-IN / kn-IN / bn-IN / te-IN / ml-IN / od-IN).
    """
    by_code = {r["language_code"]: r for r in rows}
    selected: list[str] = []

    # 1. Pick highest-gain South/East Indian language
    se_candidates = [by_code[c] for c in SOUTH_EAST_LANGS if c in by_code]
    if se_candidates:
        best_se = max(se_candidates, key=lambda r: (_gain_score(r), -SOUTH_EAST_LANGS.index(r["language_code"])))
        selected.append(best_se["language_code"])

    # 2. Include core showcase languages (mr-IN, hi-IN, en-IN) that show clear improvement
    for code in CORE_PROOF_LANGS:
        if len(selected) >= count:
            break
        if code in by_code and code not in selected and _gain_score(by_code[code]) > 0.0:
            selected.append(code)

    # 3. Fill remaining slots with highest-gain languages across all 11 (positive gain first)
    remaining_improved = sorted(
        [r for r in rows if r["language_code"] not in selected and _gain_score(r) > 0.0],
        key=lambda r: _gain_score(r),
        reverse=True,
    )
    for r in remaining_improved:
        if len(selected) >= count:
            break
        selected.append(r["language_code"])

    # 4. If fewer than `count` languages showed strictly positive gain, fill from core showcase then best gain
    for code in CORE_PROOF_LANGS:
        if len(selected) >= count:
            break
        if code in by_code and code not in selected:
            selected.append(code)

    for r in sorted(rows, key=lambda x: _gain_score(x), reverse=True):
        if len(selected) >= count:
            break
        if r["language_code"] not in selected:
            selected.append(r["language_code"])

    return selected[:count]


def run_benchmark(max_workers: int = 3) -> dict[str, Any]:
    """Execute the full 11-language live tongue-twister RSI benchmark and save artifacts."""
    if not settings.is_live:
        raise RuntimeError("SARVAM_API_KEY must be configured in .env for live 11-language tongue-twister RSI.")

    dataset = load_tongue_twisters()
    primary_entries = _pick_primary_twisters(dataset)
    print(
        f"Starting 11-language Tongue-Twister RSI benchmark ({len(primary_entries)} languages x 2 = "
        f"{len(primary_entries) * 2} TTS + {len(primary_entries) * 2} Saaras v4 STT calls) "
        f"on {MODEL_LABEL}...",
        flush=True,
    )

    results_by_lang: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {
            pool.submit(_eval_language_with_retry, entry, 1): entry["language_code"]
            for entry in primary_entries
        }
        completed = 0
        for fut in as_completed(future_map):
            lang_code = future_map[fut]
            res = fut.result()
            results_by_lang[lang_code] = res
            completed += 1
            row = res["row"]
            print(
                f"  [{completed:02d}/{len(primary_entries)}] {lang_code} ({row['language_name']:15s}) | "
                f"WordAcc: {row['raw_word_acc']:.1%} -> {row['clean_word_acc']:.1%} ({row['delta_word_acc_pp']:+.2f} pp) | "
                f"CER: {row['raw_cer']:.1%} -> {row['clean_cer']:.1%} ({row['delta_cer_pp']:+.2f} pp) | "
                f"{row['outcome'].upper()} (gate={'ACCEPT' if row['accepted'] else 'REJECT'}, {res['elapsed_ms']} ms)",
                flush=True,
            )

    # Order rows identically to SUPPORTED_LANGUAGES
    ordered_rows = [results_by_lang[code]["row"] for code in SUPPORTED_LANGUAGES]

    # Save 4 best Before/After WAV proof pairs (clean up any stale tt_*.wav first)
    AUDIO_PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    for stale in AUDIO_PROOFS_DIR.glob("tt_*.wav"):
        stale.unlink()

    proof_langs = _select_proof_languages(ordered_rows, count=PROOF_PAIR_COUNT)
    saved_proof_files: list[str] = []
    for row in ordered_rows:
        code = row["language_code"]
        if code in proof_langs:
            lang_short = code.split("-")[0]
            raw_fname = f"tt_{lang_short}_raw.wav"
            clean_fname = f"tt_{lang_short}_clean.wav"
            (AUDIO_PROOFS_DIR / raw_fname).write_bytes(results_by_lang[code]["raw_wav"])
            (AUDIO_PROOFS_DIR / clean_fname).write_bytes(results_by_lang[code]["clean_wav"])
            row["proof_audio_raw"] = f"/static/audio_proofs/{raw_fname}"
            row["proof_audio_clean"] = f"/static/audio_proofs/{clean_fname}"
            saved_proof_files.extend([raw_fname, clean_fname])

    # Aggregate summary metrics
    n = len(ordered_rows)
    avg_raw_word_acc = round(sum(r["raw_word_acc"] for r in ordered_rows) / n, 4)
    avg_clean_word_acc = round(sum(r["clean_word_acc"] for r in ordered_rows) / n, 4)
    avg_delta_word_acc_pp = round((avg_clean_word_acc - avg_raw_word_acc) * 100.0, 2)

    avg_raw_cer = round(sum(r["raw_cer"] for r in ordered_rows) / n, 4)
    avg_clean_cer = round(sum(r["clean_cer"] for r in ordered_rows) / n, 4)
    avg_delta_cer_pp = round((avg_clean_cer - avg_raw_cer) * 100.0, 2)

    improved_count = sum(1 for r in ordered_rows if r["outcome"] == "improved")
    held_count = sum(1 for r in ordered_rows if r["outcome"] == "held")
    regressed_count = sum(1 for r in ordered_rows if r["outcome"] == "regressed")
    monotone_accepted_count = sum(1 for r in ordered_rows if r["accepted"])

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_label": MODEL_LABEL,
        "total_languages": n,
        "total_samples": n * 2,
        "summary": {
            "avg_raw_word_acc": avg_raw_word_acc,
            "avg_clean_word_acc": avg_clean_word_acc,
            "avg_delta_word_acc_pp": avg_delta_word_acc_pp,
            "avg_raw_cer": avg_raw_cer,
            "avg_clean_cer": avg_clean_cer,
            "avg_delta_cer_pp": avg_delta_cer_pp,
            "improved_count": improved_count,
            "held_count": held_count,
            "regressed_count": regressed_count,
            "monotone_accepted_count": monotone_accepted_count,
        },
        "rows": ordered_rows,
    }

    BENCHMARK_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    BENCHMARK_JSON_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\n=== 11-LANGUAGE TONGUE-TWISTER RSI BENCHMARK COMPLETE ===")
    print(f"Model Label          : {MODEL_LABEL}")
    print(
        f"Avg Word Accuracy    : {avg_raw_word_acc:.1%} -> {avg_clean_word_acc:.1%} "
        f"({avg_delta_word_acc_pp:+.2f} pp)"
    )
    print(
        f"Avg Unicode CER      : {avg_raw_cer:.1%} -> {avg_clean_cer:.1%} "
        f"({avg_delta_cer_pp:+.2f} pp)"
    )
    print(
        f"Outcomes             : {improved_count} improved | {held_count} held | "
        f"{regressed_count} regressed | monotone accepted {monotone_accepted_count}/{n}"
    )
    print(f"Saved Benchmark JSON : {BENCHMARK_JSON_PATH}")
    print(f"Saved Audio Proofs   : {', '.join(saved_proof_files)}")
    return payload


if __name__ == "__main__":
    run_benchmark()
