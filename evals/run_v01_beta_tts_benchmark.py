"""Operation VIJAY (V01) — 30-Case × 4-Condition Comparative Beta TTS Benchmark.

Evaluates 30 practical Indian campus, legal, engineering, and code-switched sentences across
4 strictly comparable conditions (up to 120 audio samples, cached on disk):
  A: Standard Sarvam TTS (bulbul:v4-flash), raw input
  B: Standard Sarvam TTS (bulbul:v4-flash), Avinya-normalized input
  C: Sarvam's latest expressive TTS model (via .env), raw input
  D: Sarvam's latest expressive TTS model (via .env), Avinya-normalized input

Round-trip acoustic verification uses Saaras v4 STT (`saaras:v4`), measuring token accuracy,
latency, API warnings, regressions/failures, and saving flagship Before/After WAV proofs
for the /jury evidence page (100% NDA-safe: never prints private model IDs or preview URLs).
"""

from __future__ import annotations

import base64
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from avinya.config import settings
from avinya.rsi import acoustic_standardized_accuracy, acoustic_token_accuracy
from avinya.sarvam.stt import SaarasSTTService
from avinya.sarvam.tts import BulbulTTSService, normalize_for_speech


BENCHMARK_30: list[dict[str, str]] = [
    # 1. Roman Numerals (5)
    {
        "id": "ROM-01",
        "category": "Roman Numerals",
        "lang": "en-IN",
        "raw": "Internship is offered in VII or VIII semester after clearing Sem IV.",
        "expected": "Internship is offered in seventh or eighth semester after clearing Semester fourth",
    },
    {
        "id": "ROM-02",
        "category": "Roman Numerals",
        "lang": "en-IN",
        "raw": "Review Ordinance IV and Part II before applying for Sem V promotion.",
        "expected": "Review Ordinance 4 and Part 2 before applying for Semester fifth promotion",
    },
    {
        "id": "ROM-03",
        "category": "Roman Numerals",
        "lang": "en-IN",
        "raw": "Students in Semesters III and IV must complete Module II labs.",
        "expected": "Students in Semesters third and fourth must complete Module 2 labs",
    },
    {
        "id": "ROM-04",
        "category": "Roman Numerals",
        "lang": "en-IN",
        "raw": "Schedule VI and Chapter IX govern the honours research dissertation.",
        "expected": "Schedule 6 and Chapter 9 govern the honours research dissertation",
    },
    {
        "id": "ROM-05",
        "category": "Roman Numerals",
        "lang": "en-IN",
        "raw": "Submit Annexure III to the Exam Cell before Year IV registration.",
        "expected": "Submit Annexure 3 to the Exam Cell before Year fourth registration",
    },
    # 2. Indian Legal Notation (5)
    {
        "id": "LEG-01",
        "category": "Indian Legal Notation",
        "lang": "en-IN",
        "raw": "Under CPC Order VII Rule 11 and BNS §318, attach a BSA §63 certificate.",
        "expected": "Under C P C Order 7 Rule 11 and B N S Section 318 attach a B S A Section 63 certificate",
    },
    {
        "id": "LEG-02",
        "category": "Indian Legal Notation",
        "lang": "en-IN",
        "raw": "BNSS §187 grants default bail after 60 or 90 days; check BNS §358 cutoff.",
        "expected": "B N S S Section 187 grants default bail after 60 or 90 days check B N S Section 358 cutoff",
    },
    {
        "id": "LEG-03",
        "category": "Indian Legal Notation",
        "lang": "en-IN",
        "raw": "Article 21 and Section III of Schedule I protect fundamental rights.",
        "expected": "Article 21 and Section 3 of Schedule 1 protect fundamental rights",
    },
    {
        "id": "LEG-04",
        "category": "Indian Legal Notation",
        "lang": "en-IN",
        "raw": "File an e-FIR under BNSS §173 and sign within 3 days to avoid rejection.",
        "expected": "File an e F I R under B N S S Section 173 and sign within 3 days to avoid rejection",
    },
    {
        "id": "LEG-05",
        "category": "Indian Legal Notation",
        "lang": "en-IN",
        "raw": "Under Clause IV of the High Court Rules, carry Part II annexures.",
        "expected": "Under Clause 4 of the High Court Rules carry Part 2 annexures",
    },
    # 3. Engineering Terminology (5)
    {
        "id": "ENG-01",
        "category": "Engineering Terminology",
        "lang": "en-IN",
        "raw": "Connect the lab smoke stopper before plugging a 4S LiPo into SpeedyBee F405.",
        "expected": "Connect the lab smoke stopper before plugging a 4S LiPo into Speedy Bee F405",
    },
    {
        "id": "ENG-02",
        "category": "Engineering Terminology",
        "lang": "en-IN",
        "raw": "Verify XT60 polarity and ESC continuity on the STM32G070 flight controller.",
        "expected": "Verify XT60 polarity and ESC continuity on the STM32G070 flight controller",
    },
    {
        "id": "ENG-03",
        "category": "Engineering Terminology",
        "lang": "en-IN",
        "raw": "Discharge Li-Ion packs to 3.8V per cell and enforce ISO 10218 E-Stop limits.",
        "expected": "Discharge Li-Ion packs to 3.8V per cell and enforce ISO 10218 E-Stop limits",
    },
    {
        "id": "ENG-04",
        "category": "Engineering Terminology",
        "lang": "en-IN",
        "raw": "Use AISI 4130 chromoly tubing and verify AIS-156 thermal runaway alerts.",
        "expected": "Use AISI 4130 chromoly tubing and verify A I S 156 thermal runaway alerts",
    },
    {
        "id": "ENG-05",
        "category": "Engineering Terminology",
        "lang": "en-IN",
        "raw": "Test the toroidal propeller thrust stand and NRF24L01 telemetry link.",
        "expected": "Test the toroidal propeller thrust stand and NRF24L01 telemetry link",
    },
    # 4. Code-Switched Indic Speech (5)
    {
        "id": "IND-01",
        "category": "Code-Switched Indic",
        "lang": "hi-IN",
        "raw": "Sem IV ke baad ≥75% attendance zaroori hai warna Exam Cell rok dega.",
        "expected": "Semester 4 ke baad at least 75 percent attendance zaroori hai warna Exam Cell rok dega",
    },
    {
        "id": "IND-02",
        "category": "Code-Switched Indic",
        "lang": "mr-IN",
        "raw": "SGBAU NEP 2020 madhe ATKT sathi ≤4 backlogs chaltat ani HOD signature lagte.",
        "expected": "S G B A U NEP 2020 madhe ATKT sathi up to 4 backlogs chaltat ani HOD signature lagte",
    },
    {
        "id": "IND-03",
        "category": "Code-Switched Indic",
        "lang": "hi-IN",
        "raw": "4S LiPo lagane se pehle smoke stopper check karo, F405 ESC jal sakta hai.",
        "expected": "4S LiPo lagane se pehle smoke stopper check karo F405 ESC jal sakta hai",
    },
    {
        "id": "IND-04",
        "category": "Code-Switched Indic",
        "lang": "ta-IN",
        "raw": "IIT Madras B.Tech Honours kku ≥8.5 CGPA venum.",
        "expected": "IIT Madras B.Tech Honours kku at least 8.5 CGPA venum",
    },
    {
        "id": "IND-05",
        "category": "Code-Switched Indic",
        "lang": "te-IN",
        "raw": "UGC NEP 2020 lo 40 credits tho UG Certificate vasthundi.",
        "expected": "UGC NEP 2020 lo 40 credits tho UG Certificate vasthundi",
    },
    # 5. Acronyms & Technical Units (5)
    {
        "id": "ACR-01",
        "category": "Acronyms & Units",
        "lang": "en-IN",
        "raw": "Maintain ≥75% attendance and ≤4 ATKT backlogs with 50% credits.",
        "expected": "Maintain at least 75 percent attendance and up to 4 ATKT backlogs with 50 percent credits",
    },
    {
        "id": "ACR-02",
        "category": "Acronyms & Units",
        "lang": "en-IN",
        "raw": "Use 5V regulated power for IITM robotics sensors and check CGPA ≥8.5.",
        "expected": "Use 5V regulated power for IITM robotics sensors and check CGPA at least 8.5",
    },
    {
        "id": "ACR-03",
        "category": "Acronyms & Units",
        "lang": "en-IN",
        "raw": "DGCA allows flights up to 400 feet AGL in Green Zones for ≤2kg Micro UAVs.",
        "expected": "D G C A allows flights up to 400 feet AGL in Green Zones for up to 2kg Micro UAVs",
    },
    {
        "id": "ACR-04",
        "category": "Acronyms & Units",
        "lang": "en-IN",
        "raw": "Link your ABC ID on UGC Digilocker and verify ₹1.5L scholarship cap.",
        "expected": "Link your ABC ID on UGC Digilocker and verify 1.5 lakh rupees scholarship cap",
    },
    {
        "id": "ACR-05",
        "category": "Acronyms & Units",
        "lang": "en-IN",
        "raw": "SGBAU ordinance §6.4 requires ≥40 credits for UG Certificate exit.",
        "expected": "S G B A U ordinance Section 6.4 requires at least 40 credits for UG Certificate exit",
    },
    # 6. Unseen Names & Compound Words (5)
    {
        "id": "CMP-01",
        "category": "Unseen Names & Compounds",
        "lang": "en-IN",
        "raw": "Register your 1.8 kg Micro quadcopter on DigitalSky before flight trials.",
        "expected": "Register your 1.8 kg Micro quad copter on Digital Sky before flight trials",
    },
    {
        "id": "CMP-02",
        "category": "Unseen Names & Compounds",
        "lang": "en-IN",
        "raw": "Vihang Club at SSGMCE Shegaon built a 16L agriculture hexacopter.",
        "expected": "Vihang Club at SSGMCE Shegaon built a 16L agriculture hexa copter",
    },
    {
        "id": "CMP-03",
        "category": "Unseen Names & Compounds",
        "lang": "en-IN",
        "raw": "Avinya Software and Tesseract Hardware deployed AeroVision on a quadcopter.",
        "expected": "Avinya Software and Tesseract Hardware deployed AeroVision on a quad copter",
    },
    {
        "id": "CMP-04",
        "category": "Unseen Names & Compounds",
        "lang": "en-IN",
        "raw": "Nyaya Saathi checks Bharatiya Nagarik Suraksha Sanhita and IndiaCode.",
        "expected": "Nyaya Saathi checks Bharatiya Nagarik Suraksha Sanhita and IndiaCode",
    },
    {
        "id": "CMP-05",
        "category": "Unseen Names & Compounds",
        "lang": "en-IN",
        "raw": "Run Paperweight STM32 bench tests with SpeedyBee and quadcopters safely.",
        "expected": "Run Paperweight STM32 bench tests with Speedy Bee and quad copters safely",
    },
]

# Save 4 flagship Before/After WAV proofs to static/audio_proofs/ for live playback on /jury!
PROOF_IDS = {"ROM-01", "LEG-01", "CMP-01"}


def _eval_one(
    case: dict[str, str],
    cond_key: str,
    expressive: bool,
    normalize: bool,
    proof_dir: Path,
) -> dict[str, Any]:
    tts = BulbulTTSService()
    stt = SaarasSTTService()
    t0 = time.monotonic()
    try:
        tts_res = tts.synthesize(
            text=case["raw"],
            language_code=case["lang"],
            expressive=expressive,
            normalize_speech=normalize,
        )
        tts_ms = int((time.monotonic() - t0) * 1000)
        wav_bytes = base64.b64decode(tts_res.audio_base64)

        # Save selected flagship audio clips for live judge playback on /jury
        saved_rel = None
        if case["id"] in PROOF_IDS and cond_key in ("C_exp_raw", "D_exp_norm"):
            fname = f"{case['id'].lower()}_{cond_key}.wav"
            (proof_dir / fname).write_bytes(wav_bytes)
            saved_rel = f"/static/audio_proofs/{fname}"

        stt_res = stt.transcribe(
            audio_bytes=wav_bytes,
            filename=f"{case['id']}_{cond_key}.wav",
            language_code=case["lang"],
        )
        std_acc = acoustic_standardized_accuracy(case["expected"], stt_res.transcript)
        strict_acc = acoustic_token_accuracy(case["expected"], stt_res.transcript)
        return {
            "id": case["id"],
            "condition": cond_key,
            "ok": True,
            "accuracy": std_acc,
            "strict_accuracy": strict_acc,
            "tts_ms": tts_ms,
            "heard": stt_res.transcript,
            "sent_text": tts_res.normalized_text,
            "warnings": tts_res.warnings,
            "audio_url": saved_rel,
            "expressive_active": tts_res.expressive_mode,
        }
    except Exception as exc:
        return {
            "id": case["id"],
            "condition": cond_key,
            "ok": False,
            "accuracy": 0.0,
            "strict_accuracy": 0.0,
            "tts_ms": int((time.monotonic() - t0) * 1000),
            "heard": "",
            "sent_text": "",
            "warnings": [str(exc)[:180]],
            "audio_url": None,
            "expressive_active": expressive and settings.uses_expressive_tts,
        }


def run_benchmark() -> dict[str, Any]:
    assert settings.is_live, "SARVAM_API_KEY is required in .env!"
    assert settings.uses_expressive_tts, "SARVAM_EXPRESSIVE_TTS_MODEL must be configured in .env for Conditions C & D!"

    proof_dir = Path("app/static/audio_proofs")
    proof_dir.mkdir(parents=True, exist_ok=True)

    conditions = [
        ("A_std_raw", False, False),
        ("B_std_norm", False, True),
        ("C_exp_raw", True, False),
        ("D_exp_norm", True, True),
    ]

    # Run with controlled concurrency (6 workers -> 120 calls finish in ~45-60s cleanly!)
    raw_results: dict[tuple[str, str], dict[str, Any]] = {}
    tasks = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for case in BENCHMARK_30:
            for ckey, exp_flag, norm_flag in conditions:
                tasks.append(pool.submit(_eval_one, case, ckey, exp_flag, norm_flag, proof_dir))
        done_count = 0
        for fut in as_completed(tasks):
            r = fut.result()
            raw_results[(r["id"], r["condition"])] = r
            done_count += 1
            if done_count % 20 == 0 or done_count == len(tasks):
                print(f"Progress: {done_count}/{len(tasks)} audio+STT evaluations complete", flush=True)

    # Aggregate metrics by condition and category
    cond_stats: dict[str, dict[str, Any]] = {}
    for ckey, _, _ in conditions:
        items = [raw_results[(c["id"], ckey)] for c in BENCHMARK_30]
        ok_items = [x for x in items if x["ok"]]
        avg_acc = sum(x["accuracy"] for x in ok_items) / max(1, len(ok_items))
        avg_strict = sum(x["strict_accuracy"] for x in ok_items) / max(1, len(ok_items))
        avg_ms = sum(x["tts_ms"] for x in ok_items) / max(1, len(ok_items))
        warn_count = sum(1 for x in items if x["warnings"])
        cond_stats[ckey] = {
            "completed": len(ok_items),
            "total": len(items),
            "avg_accuracy": round(avg_acc, 4),
            "avg_strict_token_accuracy": round(avg_strict, 4),
            "avg_tts_ms": round(avg_ms, 1),
            "warnings_count": warn_count,
        }

    # Per-category breakdown (comparing C vs D on Latest Expressive TTS and A vs B on Standard TTS)
    categories: list[str] = list(dict.fromkeys(c["category"] for c in BENCHMARK_30))
    cat_summary = []
    for cat in categories:
        cat_cases = [c for c in BENCHMARK_30 if c["category"] == cat]
        a_avg = sum(raw_results[(c["id"], "A_std_raw")]["accuracy"] for c in cat_cases) / len(cat_cases)
        b_avg = sum(raw_results[(c["id"], "B_std_norm")]["accuracy"] for c in cat_cases) / len(cat_cases)
        c_avg = sum(raw_results[(c["id"], "C_exp_raw")]["accuracy"] for c in cat_cases) / len(cat_cases)
        d_avg = sum(raw_results[(c["id"], "D_exp_norm")]["accuracy"] for c in cat_cases) / len(cat_cases)
        a_strict = sum(raw_results[(c["id"], "A_std_raw")]["strict_accuracy"] for c in cat_cases) / len(cat_cases)
        b_strict = sum(raw_results[(c["id"], "B_std_norm")]["strict_accuracy"] for c in cat_cases) / len(cat_cases)
        c_strict = sum(raw_results[(c["id"], "C_exp_raw")]["strict_accuracy"] for c in cat_cases) / len(cat_cases)
        d_strict = sum(raw_results[(c["id"], "D_exp_norm")]["strict_accuracy"] for c in cat_cases) / len(cat_cases)
        cat_summary.append(
            {
                "category": cat,
                "count": len(cat_cases),
                "A_std_raw": round(a_avg, 4),
                "B_std_norm": round(b_avg, 4),
                "std_delta_pp": round((b_avg - a_avg) * 100, 1),
                "C_exp_raw": round(c_avg, 4),
                "D_exp_norm": round(d_avg, 4),
                "exp_delta_pp": round((d_avg - c_avg) * 100, 1),
                "A_std_raw_strict": round(a_strict, 4),
                "B_std_norm_strict": round(b_strict, 4),
                "std_strict_delta_pp": round((b_strict - a_strict) * 100, 1),
                "C_exp_raw_strict": round(c_strict, 4),
                "D_exp_norm_strict": round(d_strict, 4),
                "exp_strict_delta_pp": round((d_strict - c_strict) * 100, 1),
            }
        )

    # Identify top improvements AND honest regressions/failures on Latest Expressive TTS (C -> D)
    per_case_rows = []
    for case in BENCHMARK_30:
        cid = case["id"]
        rc = raw_results[(cid, "C_exp_raw")]
        rd = raw_results[(cid, "D_exp_norm")]
        ra = raw_results[(cid, "A_std_raw")]
        rb = raw_results[(cid, "B_std_norm")]
        per_case_rows.append(
            {
                "id": cid,
                "category": case["category"],
                "lang": case["lang"],
                "raw": case["raw"],
                "normalized": normalize_for_speech(case["raw"], case["lang"]),
                "A_std_raw": ra["accuracy"],
                "B_std_norm": rb["accuracy"],
                "C_exp_raw": rc["accuracy"],
                "D_exp_norm": rd["accuracy"],
                "exp_delta_pp": round((rd["accuracy"] - rc["accuracy"]) * 100, 1),
                "A_std_raw_strict": ra["strict_accuracy"],
                "B_std_norm_strict": rb["strict_accuracy"],
                "C_exp_raw_strict": rc["strict_accuracy"],
                "D_exp_norm_strict": rd["strict_accuracy"],
                "exp_strict_delta_pp": round((rd["strict_accuracy"] - rc["strict_accuracy"]) * 100, 1),
                "exp_raw_heard": rc["heard"],
                "exp_norm_heard": rd["heard"],
                "exp_raw_warnings": rc["warnings"],
                "exp_norm_warnings": rd["warnings"],
                "before_audio_url": rc["audio_url"],
                "after_audio_url": rd["audio_url"],
            }
        )

    improved_count = sum(1 for r in per_case_rows if r["exp_delta_pp"] > 0)
    unchanged_count = sum(1 for r in per_case_rows if r["exp_delta_pp"] == 0)
    regressed_count = sum(1 for r in per_case_rows if r["exp_delta_pp"] < 0)

    strict_improved = sum(1 for r in per_case_rows if r["exp_strict_delta_pp"] > 0)
    strict_unchanged = sum(1 for r in per_case_rows if r["exp_strict_delta_pp"] == 0)
    strict_regressed = sum(1 for r in per_case_rows if r["exp_strict_delta_pp"] < 0)

    payload = {
        "benchmark": "Operation VIJAY V01 — 30-Case x 4-Condition Comparative Beta TTS Benchmark",
        "primary_metric": "acoustic_standardized_accuracy (Whisper/NeMo-ITN/Indic-NLP symmetric normalization, applied identically to A, B, C, D)",
        "secondary_metric": "acoustic_token_accuracy (legacy strict literal token overlap)",
        "total_cases": len(BENCHMARK_30),
        "total_audio_samples": len(BENCHMARK_30) * 4,
        "conditions": cond_stats,
        "exp_case_outcomes": {
            "improved": improved_count,
            "unchanged": unchanged_count,
            "regressed": regressed_count,
        },
        "exp_strict_case_outcomes": {
            "improved": strict_improved,
            "unchanged": strict_unchanged,
            "regressed": strict_regressed,
        },
        "categories": cat_summary,
        "cases": per_case_rows,
    }

    # Save reproducible JSON in both evals/ and app/static/benchmarks/ (for Vercel /jury dashboard)
    payload_text = json.dumps(payload, indent=2, ensure_ascii=False)
    Path("evals/v01_beta_tts_results.json").write_text(payload_text, encoding="utf-8")
    static_bench = Path("app/static/benchmarks/v01_beta_tts_results.json")
    static_bench.parent.mkdir(parents=True, exist_ok=True)
    static_bench.write_text(payload_text, encoding="utf-8")

    # Save clean Markdown report (NDA-safe!)
    md_lines = [
        "# V01 — 30-Case × 4-Condition Comparative Beta TTS Benchmark",
        "**Method:** Each of 30 practical Indian clauses was synthesized across 4 conditions (120 audio samples) and transcribed back via **Saaras v4 STT**. Both **Standardized Accuracy** (Whisper/NeMo-ITN/Indic-NLP symmetric normalization applied identically to A, B, C, D) and **Legacy Strict Token Accuracy** are reported side by side. Model labels strictly follow Beta Testers NDA guidelines.",
        "",
        "## Aggregate Results (30 Cases · 120 Audio Samples)",
        "| Condition | Model | Input | Standardized Accuracy (Primary) | Strict Literal Accuracy | Avg TTS Latency | API Warnings |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
        f"| **A** | Standard Sarvam TTS (`bulbul:v4-flash`) | Raw | {cond_stats['A_std_raw']['avg_accuracy']:.1%} | {cond_stats['A_std_raw']['avg_strict_token_accuracy']:.1%} | {cond_stats['A_std_raw']['avg_tts_ms']:.0f} ms | {cond_stats['A_std_raw']['warnings_count']} |",
        f"| **B** | Standard Sarvam TTS (`bulbul:v4-flash`) | Avinya Normalized | **{cond_stats['B_std_norm']['avg_accuracy']:.1%}** (`{(cond_stats['B_std_norm']['avg_accuracy']-cond_stats['A_std_raw']['avg_accuracy'])*100:+.1f} pp`) | {cond_stats['B_std_norm']['avg_strict_token_accuracy']:.1%} (`{(cond_stats['B_std_norm']['avg_strict_token_accuracy']-cond_stats['A_std_raw']['avg_strict_token_accuracy'])*100:+.1f} pp`) | {cond_stats['B_std_norm']['avg_tts_ms']:.0f} ms | {cond_stats['B_std_norm']['warnings_count']} |",
        f"| **C** | **Sarvam's latest TTS model** | Raw | {cond_stats['C_exp_raw']['avg_accuracy']:.1%} | {cond_stats['C_exp_raw']['avg_strict_token_accuracy']:.1%} | {cond_stats['C_exp_raw']['avg_tts_ms']:.0f} ms | {cond_stats['C_exp_raw']['warnings_count']} |",
        f"| **D** | **Sarvam's latest TTS model** | Avinya Normalized | **{cond_stats['D_exp_norm']['avg_accuracy']:.1%}** (`{(cond_stats['D_exp_norm']['avg_accuracy']-cond_stats['C_exp_raw']['avg_accuracy'])*100:+.1f} pp`) | {cond_stats['D_exp_norm']['avg_strict_token_accuracy']:.1%} (`{(cond_stats['D_exp_norm']['avg_strict_token_accuracy']-cond_stats['C_exp_raw']['avg_strict_token_accuracy'])*100:+.1f} pp`) | {cond_stats['D_exp_norm']['avg_tts_ms']:.0f} ms | {cond_stats['D_exp_norm']['warnings_count']} |",
        "",
        f"**Latest Expressive TTS Case Outcomes (C → D, Standardized):** `{improved_count}` improved · `{unchanged_count}` unchanged · `{regressed_count}` regressed (Strict literal: `{strict_improved}` improved · `{strict_unchanged}` unchanged · `{strict_regressed}` regressed).",
        "",
        "## Category Breakdown (6 Categories × 5 Cases — Standardized Accuracy)",
        "| Category | Std Raw (A) | Std Norm (B) | Std Gain | Latest Raw (C) | Latest Norm (D) | Latest Gain |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cs in cat_summary:
        md_lines.append(
            f"| {cs['category']} | {cs['A_std_raw']:.1%} | {cs['B_std_norm']:.1%} | {cs['std_delta_pp']:+.1f} pp | "
            f"{cs['C_exp_raw']:.1%} | **{cs['D_exp_norm']:.1%}** | **{cs['exp_delta_pp']:+.1f} pp** |"
        )

    md_lines += [
        "",
        "## Top Improvements & Honest Regressions (Sarvam's Latest TTS Model: Raw C vs. Normalized D)",
        "| ID | Category | Raw C | Norm D | Delta | Strict C→D | Raw Heard (`Saaras v4`) | Normalized Heard (`Saaras v4`) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |",
    ]
    for r in sorted(per_case_rows, key=lambda x: x["exp_delta_pp"], reverse=True):
        md_lines.append(
            f"| `{r['id']}` | {r['category']} | {r['C_exp_raw']:.0%} | {r['D_exp_norm']:.0%} | {r['exp_delta_pp']:+.1f} pp | "
            f"{r['C_exp_raw_strict']:.0%}→{r['D_exp_norm_strict']:.0%} | "
            f"{r['exp_raw_heard'][:75]} | {r['exp_norm_heard'][:75]} |"
        )

    Path("storage/eval_reports/v01_beta_tts_benchmark.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_benchmark()
    cs = res["conditions"]
    print("\n=== V01 30-CASE x 4-CONDITION BENCHMARK COMPLETE ===")
    print(
        f"Standard TTS (Standardized) : A(raw)={cs['A_std_raw']['avg_accuracy']:.1%} -> "
        f"B(norm)={cs['B_std_norm']['avg_accuracy']:.1%} "
        f"({(cs['B_std_norm']['avg_accuracy']-cs['A_std_raw']['avg_accuracy'])*100:+.1f} pp) | "
        f"Strict: {cs['A_std_raw']['avg_strict_token_accuracy']:.1%} -> {cs['B_std_norm']['avg_strict_token_accuracy']:.1%}"
    )
    print(
        f"Latest TTS   (Standardized) : C(raw)={cs['C_exp_raw']['avg_accuracy']:.1%} -> "
        f"D(norm)={cs['D_exp_norm']['avg_accuracy']:.1%} "
        f"({(cs['D_exp_norm']['avg_accuracy']-cs['C_exp_raw']['avg_accuracy'])*100:+.1f} pp) | "
        f"Strict: {cs['C_exp_raw']['avg_strict_token_accuracy']:.1%} -> {cs['D_exp_norm']['avg_strict_token_accuracy']:.1%}"
    )
    print("Outcomes (C->D, Standardized):", res["exp_case_outcomes"])
    print("Outcomes (C->D, Strict):      ", res["exp_strict_case_outcomes"])
    for cat in res["categories"]:
        print(
            f"  {cat['category']:26s} | Std: {cat['A_std_raw']:.1%}->{cat['B_std_norm']:.1%} ({cat['std_delta_pp']:+.1f}pp) | "
            f"Latest: {cat['C_exp_raw']:.1%}->{cat['D_exp_norm']:.1%} ({cat['exp_delta_pp']:+.1f}pp)"
        )
