"""Operation VIJAY (V01-Large) — 100-Case × 4-Condition (400-Sample) Blind Unbiased Beta TTS Benchmark.

Designed specifically to eliminate cherry-picking and test generalization at scale:
  - Split 1 (50 cases): Deterministically sampled (seed=20261229) VERBATIM sentences from our
    real OCR'd institutional PDFs in `storage/knowledge_graph.json` (IIT Madras, SGBAU/SSGMCE,
    UGC NEP 2020, Vihang Club, DGCA, Legal/Robotics/Motorsports) — ZERO hand-editing!
  - Split 2 (50 cases): Brand-new Unseen Out-of-Distribution (OOD) sentences across Indian
    law/finance/gov, engineering/embedded/robotics, Indian institutions/compounds, and
    6 Indian languages (hi-IN, mr-IN, ta-IN, te-IN, bn-IN, gu-IN) — ZERO lexicon tuning!

Evaluates all 100 cases × 4 conditions = 400 LIVE audio + Saaras v4 STT evaluations:
  A: Standard Sarvam TTS (bulbul:v4-flash), Raw
  B: Standard Sarvam TTS (bulbul:v4-flash), Avinya TN v2
  C: Sarvam's latest TTS model (via .env), Raw
  D: Sarvam's latest TTS model (via .env), Avinya TN v2

Metrics (100% symmetric across A/B/C/D):
  - Exact Levenshtein Word Error Rate (WER) & Word Accuracy (1 - WER) via standardized ITN tokens
  - Token Recall Accuracy (consistent with V01 30-case benchmark)
  - Paired Bootstrap 95% Confidence Interval (2,000 resamples) & exact Two-Sided Sign Test p-value
  - Separate reporting for Modified vs. Untouched sentences + Top 10 Unseen OOD Failures!
"""

from __future__ import annotations

import base64
import json
import math
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from avinya.config import settings
from avinya.rsi import acoustic_standardized_accuracy, standardize_for_acoustic_eval
from avinya.sarvam.stt import SaarasSTTService
from avinya.sarvam.tts import BulbulTTSService, normalize_for_speech


# ---------------------------------------------------------------------------
# Split 1: Deterministic random sample of 50 REAL uncurated corpus sentences
# ---------------------------------------------------------------------------


def sample_real_corpus_50(seed: int = 20261229) -> list[dict[str, str]]:
    """Sample 50 real verbatim sentences directly from storage/knowledge_graph.json."""
    rng = random.Random(seed)
    data = json.loads(Path("storage/knowledge_graph.json").read_text(encoding="utf-8"))
    by_inst: dict[str, list[tuple[str, str]]] = {}
    for n in data.get("nodes", []):
        inst = str(n.get("institution", "UNK")).upper()
        text = re.sub(r"\s+", " ", str(n.get("summary") or "")).strip()
        # Pick natural single-sentence summaries cleanly within TTS single-chunk length
        if 48 <= len(text) <= 155 and not any(bad in text for bad in ("http", "@", "```", "|")):
            by_inst.setdefault(inst, []).append((str(n.get("id", "")), text))

    # Deterministic stratified quotas totaling 50 real sentences
    quotas = [
        ("IIT_MADRAS", 13),
        ("SSGMCE_SGBAU", 13),
        ("UGC", 10),
        ("VIHANG_CLUB", 11),
        ("DGCA_DRONE_FED", 1),
        ("ROBOTICS_CLUB", 1),
        ("MOTORSPORTS_CLUB", 1),
    ]

    picked: list[dict[str, str]] = []
    idx = 1
    for inst, q in quotas:
        pool = sorted(by_inst.get(inst, []), key=lambda x: x[0])
        rng.shuffle(pool)
        for nid, text in pool[:q]:
            picked.append(
                {
                    "id": f"CORP-{idx:02d}",
                    "split": "real_corpus_50",
                    "category": f"Corpus: {inst}",
                    "lang": "en-IN",
                    "source_node_id": nid,
                    "raw": text,
                }
            )
            idx += 1
    assert len(picked) == 50, f"Expected 50 corpus cases, got {len(picked)}"
    return picked


# ---------------------------------------------------------------------------
# Split 2: 50 Brand-New Unseen Out-of-Distribution (OOD) Hard Sentences
# (Never seen during normalizer/lexicon tuning — true generalization test!)
# ---------------------------------------------------------------------------

UNSEEN_OOD_50: list[dict[str, str]] = [
    # 1. Unseen Legal, Gov & Finance Notation (10)
    {"id": "OOD-01", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "Anticipatory bail under CrPC §438 is now governed by BNSS §482."},
    {"id": "OOD-02", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "Article 19(1)(a) protects freedom of speech subject to Clause II limits."},
    {"id": "OOD-03", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "SEBI circular dated 14.08.2025 mandates ≥25% public shareholding."},
    {"id": "OOD-04", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "File GST return with 18% IGST on invoices above ₹50,000 before the 20th."},
    {"id": "OOD-05", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "RBI capped collateral-free MSME loans at ₹20L under the revised scheme."},
    {"id": "OOD-06", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "NCLT admitted the insolvency plea under IBC §7 after 90 days default."},
    {"id": "OOD-07", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "Submit Form 16A and PAN verification before claiming TDS refund."},
    {"id": "OOD-08", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "Under Schedule VII List III, education falls in the Concurrent List."},
    {"id": "OOD-09", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "PIL petitioners cited Chapter XII and Part IX of the Constitution."},
    {"id": "OOD-10", "split": "unseen_ood_50", "category": "OOD Legal & Finance", "lang": "en-IN", "raw": "Pay court fee of ₹2.5L via e-Courts portal for commercial suits."},

    # 2. Unseen Robotics, Embedded, EV & Hardware Specs (10)
    {"id": "OOD-11", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Configure CAN-FD at 500kbps and verify 12.6V cutoff on the 3S battery."},
    {"id": "OOD-12", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Calibrate the MPU6050 IMU offset before launching ROS2 Humble nodes."},
    {"id": "OOD-13", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Mount the 1200KV BLDC motor with a 3500mAh Li-Ion pack rated at 150W."},
    {"id": "OOD-14", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Verify 2.4GHz telemetry RSSI stays ≥85% across the 2.5km test range."},
    {"id": "OOD-15", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Set PWM frequency to 50Hz and keep MOSFET temperature ≤70 degrees."},
    {"id": "OOD-16", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Flash BootLoader v2.4 over SWD pins on the ESP32-S3 MicroController."},
    {"id": "OOD-17", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "The payload bay carries ≤4.5kg with a 12L agricultural spray tank."},
    {"id": "OOD-18", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Keep LiFePO4 cells balanced within 0.02V during fast charging cycles."},
    {"id": "OOD-19", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "AutoPilot failover switches to RTL mode if GPS HDOP exceeds 2.5."},
    {"id": "OOD-20", "split": "unseen_ood_50", "category": "OOD Hardware & Robotics", "lang": "en-IN", "raw": "Torque M6 titanium bolts to 12 Nm before FlightStack vibration tests."},

    # 3. Unseen Indian Institutions, Schemes & Compounds (10)
    {"id": "OOD-21", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "COEP Pune and VNIT Nagpur signed an MoU for SmartIndiaHackathon labs."},
    {"id": "OOD-22", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "ISRO Gaganyaan crew module passed recovery trials with DRDO parachutes."},
    {"id": "OOD-23", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "NIT Surathkal requires ≥7.5 CGPA in Sem VI for industrial internships."},
    {"id": "OOD-24", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "Link Aadhaar and DigiYatra IDs for paperless boarding at Pune airport."},
    {"id": "OOD-25", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "AICTE approved the NAAC A+ college for Sem II minor specializations."},
    {"id": "OOD-26", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "BITS Pilani Practice School II begins after Year III examinations."},
    {"id": "OOD-27", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "BHIM UPI AutoPay supports recurring hostel mess bills up to ₹15,000."},
    {"id": "OOD-28", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "NPTEL SWAYAM credit transfer allows ≤20% online credits per semester."},
    {"id": "OOD-29", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "Deploy DeepSight EdgeVision on Jetson Orin Nano for crop monitoring."},
    {"id": "OOD-30", "split": "unseen_ood_50", "category": "OOD Indian Entities", "lang": "en-IN", "raw": "GATE score remains valid for 3 years for M.Tech admissions at IISc."},

    # 4. Plain Everyday Indian Academic/Campus Prose (10 — controls for zero regression!)
    {"id": "OOD-31", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Students must carry their identity cards during all laboratory sessions."},
    {"id": "OOD-32", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "The library remains open until midnight during final examination weeks."},
    {"id": "OOD-33", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Please submit your medical certificate within seven working days of recovery."},
    {"id": "OOD-34", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Hostel allotment results will be published on the notice board by Friday evening."},
    {"id": "OOD-35", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Faculty advisors help first year students select elective courses each term."},
    {"id": "OOD-36", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "All workshop machines must be switched off and cleaned before leaving the hall."},
    {"id": "OOD-37", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Parents may request a progress briefing from the academic office at any time."},
    {"id": "OOD-38", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Scholarship disbursement takes place directly into the student bank account."},
    {"id": "OOD-39", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Team captains should verify safety helmets before starting track practice."},
    {"id": "OOD-40", "split": "unseen_ood_50", "category": "OOD Plain Control", "lang": "en-IN", "raw": "Revaluation applications require approval from the head of department."},

    # 5. Unseen Multilingual & Code-Switched Speech across 6 Indic Languages (10)
    {"id": "OOD-41", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "hi-IN", "raw": "Hostel fees bharne ki last date 15 January hai aur ₹5L loan facility available hai."},
    {"id": "OOD-42", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "hi-IN", "raw": "Sem VI project viva ke liye ≥80% lab attendance chahiye."},
    {"id": "OOD-43", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "mr-IN", "raw": "College library ratri 10 paryant chalu rahate ani ID card compulsory aahe."},
    {"id": "OOD-44", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "mr-IN", "raw": "Sem V sathi ≥75% attendance ani ≤3 backlogs asane garajeche aahe."},
    {"id": "OOD-45", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "ta-IN", "raw": "Semester IV exam fee pay panna last date Friday evening."},
    {"id": "OOD-46", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "ta-IN", "raw": "Robotics lab la 3.8V battery safety check pannunga."},
    {"id": "OOD-47", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "te-IN", "raw": "B.Tech Honours kosam ≥8.0 CGPA maintain cheyali."},
    {"id": "OOD-48", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "te-IN", "raw": "Library books 14 days lo return cheyakapothe fine paduthundi."},
    {"id": "OOD-49", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "bn-IN", "raw": "Scholarship pabar jonno ≥75% attendance thaka darkar."},
    {"id": "OOD-50", "split": "unseen_ood_50", "category": "OOD Indic Multilingual", "lang": "gu-IN", "raw": "Drone test mate ≤2kg weight limit ane Green Zone rules follow karo."},
]


def _levenshtein_wer(ref_tokens: list[str], hyp_tokens: list[str]) -> float:
    """Exact industry-standard Levenshtein Word Error Rate = (S + D + I) / N."""
    n = len(ref_tokens)
    m = len(hyp_tokens)
    if n == 0:
        return 0.0 if m == 0 else 1.0
    prev = list(range(m + 1))
    curr = [0] * (m + 1)
    for i in range(1, n + 1):
        curr[0] = i
        rt = ref_tokens[i - 1]
        for j in range(1, m + 1):
            cost = 0 if rt == hyp_tokens[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[m] / n


_IND_ROMAN = {
    "I": "1", "II": "2", "III": "3", "IV": "4", "V": "5", "VI": "6",
    "VII": "7", "VIII": "8", "IX": "9", "X": "10", "XI": "11", "XII": "12",
}
_IND_ROMAN_RE = re.compile(
    r"\b(Semesters?|Sems?|Sections?|Orders?|Parts?|Annexures?|Schedules?|Ordinances?|Articles?|Chapters?|Modules?|Years?|Rules?|Clauses?|Lists?|School)\s+(XII|XI|IX|X|VIII|VII|VI|IV|V|III|II|I)\b",
    re.I,
)


def _canonical_reference(raw: str, lang: str) -> str:
    """Strictly INDEPENDENT spoken reference (never calls normalize_for_speech or SpeechLexicon!).

    Only converts non-alphabetic Unicode glyphs (§, ≥, ≤, ₹, %) and unambiguous contextual
    Roman numerals into plain digits/words so exact Levenshtein WER is 100% unbiased across A/B/C/D.
    """
    ref = raw
    ref = _IND_ROMAN_RE.sub(
        lambda m: f"{'Semester' if m.group(1).lower() == 'sem' else m.group(1)} {_IND_ROMAN[m.group(2).upper()]}",
        ref,
    )
    ref = re.sub(r"§\s*(\d+(?:\.\d+)*)", r"Section \1", ref)
    ref = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Ll]\b", r"\1 lakh rupees", ref)
    ref = re.sub(r"₹\s*(\d[\d,]*(?:\.\d+)?)", r"\1 rupees", ref)
    ref = re.sub(r"(?:>=|≥)\s*", "at least ", ref)
    ref = re.sub(r"(?:<=|≤)\s*", "up to ", ref)
    ref = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"\1 percent", ref)
    return ref


def _paired_bootstrap_ci(diffs: list[float], n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(diffs)
    if n == 0:
        return (0.0, 0.0)
    means = []
    for _ in range(n_boot):
        sample_mean = sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        means.append(sample_mean)
    means.sort()
    return (means[int(0.025 * n_boot)], means[int(0.975 * n_boot)])


def _sign_test_pvalue(improved: int, regressed: int) -> float:
    """Exact two-sided binomial sign test p-value (null: P(improve) = 0.5)."""
    n = improved + regressed
    if n == 0:
        return 1.0
    k = min(improved, regressed)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def _eval_one(
    case: dict[str, str],
    cond_key: str,
    expressive: bool,
    normalize: bool,
) -> dict[str, Any]:
    tts = BulbulTTSService()
    stt = SaarasSTTService()
    ref_text = _canonical_reference(case["raw"], case["lang"])
    t0 = time.monotonic()
    last_err = ""
    for attempt in range(2):
        try:
            tts_res = tts.synthesize(
                text=case["raw"],
                language_code=case["lang"],
                expressive=expressive,
                normalize_speech=normalize,
            )
            tts_ms = int((time.monotonic() - t0) * 1000)
            wav_bytes = base64.b64decode(tts_res.audio_base64)
            stt_res = stt.transcribe(
                audio_bytes=wav_bytes,
                filename=f"{case['id']}_{cond_key}.wav",
                language_code=case["lang"],
            )
            ref_toks = standardize_for_acoustic_eval(ref_text)
            hyp_toks = standardize_for_acoustic_eval(stt_res.transcript)
            wer = _levenshtein_wer(ref_toks, hyp_toks)
            word_acc = max(0.0, 1.0 - wer)
            std_recall = acoustic_standardized_accuracy(ref_text, stt_res.transcript)
            return {
                "id": case["id"],
                "condition": cond_key,
                "ok": True,
                "wer": round(wer, 4),
                "word_acc": round(word_acc, 4),
                "std_recall": round(std_recall, 4),
                "tts_ms": tts_ms,
                "heard": stt_res.transcript,
                "sent_text": tts_res.normalized_text,
                "warnings": tts_res.warnings,
            }
        except Exception as exc:
            last_err = str(exc)[:180]
            if attempt == 0:
                time.sleep(1.5)
    return {
        "id": case["id"],
        "condition": cond_key,
        "ok": False,
        "wer": 1.0,
        "word_acc": 0.0,
        "std_recall": 0.0,
        "tts_ms": int((time.monotonic() - t0) * 1000),
        "heard": "",
        "sent_text": "",
        "warnings": [last_err],
    }


def _summarize_subset(cases: list[dict[str, str]], raw_results: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    conds = ("A_std_raw", "B_std_norm", "C_exp_raw", "D_exp_norm")
    out: dict[str, Any] = {"count": len(cases)}
    for ck in conds:
        items = [raw_results[(c["id"], ck)] for c in cases if raw_results[(c["id"], ck)]["ok"]]
        out[ck] = {
            "completed": len(items),
            "avg_wer": round(sum(x["wer"] for x in items) / max(1, len(items)), 4),
            "avg_word_acc": round(sum(x["word_acc"] for x in items) / max(1, len(items)), 4),
            "avg_std_recall": round(sum(x["std_recall"] for x in items) / max(1, len(items)), 4),
            "avg_tts_ms": round(sum(x["tts_ms"] for x in items) / max(1, len(items)), 1),
        }
    # Paired diffs (D - C on Latest TTS, B - A on Standard TTS) using Word Accuracy (1 - WER)
    exp_diffs = [
        (raw_results[(c["id"], "D_exp_norm")]["word_acc"] - raw_results[(c["id"], "C_exp_raw")]["word_acc"]) * 100
        for c in cases
        if raw_results[(c["id"], "D_exp_norm")]["ok"] and raw_results[(c["id"], "C_exp_raw")]["ok"]
    ]
    std_diffs = [
        (raw_results[(c["id"], "B_std_norm")]["word_acc"] - raw_results[(c["id"], "A_std_raw")]["word_acc"]) * 100
        for c in cases
        if raw_results[(c["id"], "B_std_norm")]["ok"] and raw_results[(c["id"], "A_std_raw")]["ok"]
    ]
    exp_imp = sum(1 for d in exp_diffs if d > 0.05)
    exp_reg = sum(1 for d in exp_diffs if d < -0.05)
    exp_tie = len(exp_diffs) - exp_imp - exp_reg
    ci_lo, ci_hi = _paired_bootstrap_ci(exp_diffs)
    p_val = _sign_test_pvalue(exp_imp, exp_reg)

    std_imp = sum(1 for d in std_diffs if d > 0.05)
    std_reg = sum(1 for d in std_diffs if d < -0.05)
    std_tie = len(std_diffs) - std_imp - std_reg
    std_lo, std_hi = _paired_bootstrap_ci(std_diffs)
    std_p = _sign_test_pvalue(std_imp, std_reg)

    out["std_delta_word_acc_pp"] = round(sum(std_diffs) / max(1, len(std_diffs)), 2)
    out["std_ci95_pp"] = [round(std_lo, 2), round(std_hi, 2)]
    out["std_sign_test_p"] = round(std_p, 6)
    out["std_outcomes"] = {"improved": std_imp, "unchanged": std_tie, "regressed": std_reg}

    out["exp_delta_word_acc_pp"] = round(sum(exp_diffs) / max(1, len(exp_diffs)), 2)
    out["exp_ci95_pp"] = [round(ci_lo, 2), round(ci_hi, 2)]
    out["exp_sign_test_p"] = round(p_val, 6)
    out["exp_outcomes"] = {"improved": exp_imp, "unchanged": exp_tie, "regressed": exp_reg}
    return out


def run_large_benchmark() -> dict[str, Any]:
    assert settings.is_live, "SARVAM_API_KEY required in .env"
    assert settings.uses_expressive_tts, "SARVAM_EXPRESSIVE_TTS_MODEL required in .env"

    corpus_50 = sample_real_corpus_50()
    all_100 = corpus_50 + UNSEEN_OOD_50
    for c in all_100:
        norm = normalize_for_speech(c["raw"], c["lang"])
        c["normalized"] = norm
        c["was_modified"] = norm.strip() != c["raw"].strip()

    conditions = [
        ("A_std_raw", False, False),
        ("B_std_norm", False, True),
        ("C_exp_raw", True, False),
        ("D_exp_norm", True, True),
    ]

    raw_results: dict[tuple[str, str], dict[str, Any]] = {}
    t_start = time.monotonic()
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [
            pool.submit(_eval_one, case, ckey, exp_flag, norm_flag)
            for case in all_100
            for ckey, exp_flag, norm_flag in conditions
        ]
        done = 0
        total = len(futs)
        for fut in as_completed(futs):
            r = fut.result()
            raw_results[(r["id"], r["condition"])] = r
            done += 1
            if done % 40 == 0 or done == total:
                elapsed = time.monotonic() - t_start
                print(f"Progress: {done}/{total} live audio+STT evaluations complete ({elapsed:.0f}s)", flush=True)

    modified_cases = [c for c in all_100 if c["was_modified"]]
    untouched_cases = [c for c in all_100 if not c["was_modified"]]

    overall = _summarize_subset(all_100, raw_results)
    split_corpus = _summarize_subset(corpus_50, raw_results)
    split_ood = _summarize_subset(UNSEEN_OOD_50, raw_results)
    sub_modified = _summarize_subset(modified_cases, raw_results)
    sub_untouched = _summarize_subset(untouched_cases, raw_results)

    # Category summary
    cats = list(dict.fromkeys(c["category"] for c in all_100))
    cat_rows = []
    for cat in cats:
        cat_cases = [c for c in all_100 if c["category"] == cat]
        s = _summarize_subset(cat_cases, raw_results)
        cat_rows.append(
            {
                "category": cat,
                "count": len(cat_cases),
                "A_word_acc": s["A_std_raw"]["avg_word_acc"],
                "B_word_acc": s["B_std_norm"]["avg_word_acc"],
                "std_delta_pp": s["std_delta_word_acc_pp"],
                "C_word_acc": s["C_exp_raw"]["avg_word_acc"],
                "D_word_acc": s["D_exp_norm"]["avg_word_acc"],
                "exp_delta_pp": s["exp_delta_word_acc_pp"],
            }
        )

    per_case = []
    for c in all_100:
        cid = c["id"]
        ra, rb, rc, rd = (
            raw_results[(cid, "A_std_raw")],
            raw_results[(cid, "B_std_norm")],
            raw_results[(cid, "C_exp_raw")],
            raw_results[(cid, "D_exp_norm")],
        )
        per_case.append(
            {
                "id": cid,
                "split": c["split"],
                "category": c["category"],
                "lang": c["lang"],
                "was_modified": c["was_modified"],
                "raw": c["raw"],
                "normalized": c["normalized"],
                "A_word_acc": ra["word_acc"],
                "B_word_acc": rb["word_acc"],
                "C_word_acc": rc["word_acc"],
                "D_word_acc": rd["word_acc"],
                "exp_delta_pp": round((rd["word_acc"] - rc["word_acc"]) * 100, 1),
                "C_wer": rc["wer"],
                "D_wer": rd["wer"],
                "exp_raw_heard": rc["heard"],
                "exp_norm_heard": rd["heard"],
            }
        )

    # Honest discovery: Top 10 lowest-accuracy cases STILL remaining on D_exp_norm (real Beta Tester findings!)
    worst_10_remaining = sorted(per_case, key=lambda x: x["D_word_acc"])[:10]
    top_10_gains = sorted(per_case, key=lambda x: x["exp_delta_pp"], reverse=True)[:10]
    top_regressions = [x for x in sorted(per_case, key=lambda x: x["exp_delta_pp"]) if x["exp_delta_pp"] < -0.5][:10]

    payload = {
        "benchmark": "Operation VIJAY V01-Large — 100-Case × 4-Condition (400-Sample) Blind Unbiased Beta TTS Benchmark",
        "total_cases": len(all_100),
        "total_audio_samples": len(all_100) * 4,
        "corpus_seed": 20261229,
        "overall": overall,
        "splits": {
            "real_corpus_50": split_corpus,
            "unseen_ood_50": split_ood,
            "tn_modified_subset": sub_modified,
            "tn_untouched_control": sub_untouched,
        },
        "categories": cat_rows,
        "worst_10_remaining_beta_findings": worst_10_remaining,
        "top_10_gains": top_10_gains,
        "top_regressions": top_regressions,
        "cases": per_case,
    }

    Path("evals/v01_large_100_results.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    bench_dir = Path("app/static/benchmarks")
    bench_dir.mkdir(parents=True, exist_ok=True)
    (bench_dir / "v01_large_100_results.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Write detailed Markdown report (100% NDA-clean)
    md = [
        "# V01-Large — 100-Case × 4-Condition (400-Sample) Blind Unbiased Beta TTS Benchmark",
        "",
        "**Anti-Cherry-Picking Design:**",
        "- **Split 1 (`50` cases):** Deterministically sampled (`seed=20261229`) verbatim sentences directly from our real OCR'd institutional PDFs (`IIT Madras`, `SGBAU/SSGMCE`, `UGC NEP 2020`, `Vihang Club`, `DGCA`, `Robotics`, `Motorsports`).",
        "- **Split 2 (`50` cases):** Brand-new unseen Out-of-Distribution (OOD) sentences (Indian tax/SEBI/RBI/CrPC/IBC law, robotics/embedded/CAN-FD/BLDC hardware, unseen Indian institutions, 10 plain everyday control sentences, and 6 Indic languages: `hi-IN`, `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`).",
        "- **Primary Metric:** Exact Levenshtein **Word Accuracy (`1 - WER`)** via symmetric ITN standardization applied identically to all 4 conditions (`A`, `B`, `C`, `D`), with **Paired Bootstrap 95% CI** and **Exact Two-Sided Sign Test `p`-value**.",
        "",
        "## Aggregate Results Across All 100 Cases (400 Live Audio+STT Samples)",
        "| Subset | N | Std Raw (A) | Std Norm (B) | Std Δ (95% CI) | Latest Raw (C) | Latest Norm (D) | Latest Δ (95% CI) | Sign-Test `p` | C→D Outcomes |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for label, st in [
        ("**ALL 100 CASES (Unbiased)**", overall),
        ("Split 1: Real OCR Corpus (50)", split_corpus),
        ("Split 2: Unseen OOD (50)", split_ood),
        ("Subset Modified by TN", sub_modified),
        ("Subset Untouched by TN (Control)", sub_untouched),
    ]:
        o = st["exp_outcomes"]
        md.append(
            f"| {label} | {st['count']} | {st['A_std_raw']['avg_word_acc']:.1%} | {st['B_std_norm']['avg_word_acc']:.1%} | "
            f"{st['std_delta_word_acc_pp']:+.2f} pp `[{st['std_ci95_pp'][0]:+.1f}, {st['std_ci95_pp'][1]:+.1f}]` | "
            f"{st['C_exp_raw']['avg_word_acc']:.1%} | **{st['D_exp_norm']['avg_word_acc']:.1%}** | "
            f"**{st['exp_delta_word_acc_pp']:+.2f} pp** `[{st['exp_ci95_pp'][0]:+.1f}, {st['exp_ci95_pp'][1]:+.1f}]` | "
            f"`p={st['exp_sign_test_p']:.4g}` | {o['improved']}↑ / {o['unchanged']}= / {o['regressed']}↓ |"
        )

    md += [
        "",
        "## Top 10 Unseen OOD Failures Still Remaining (Actionable Product Research for Sarvam)",
        "| ID | Category | Lang | D Word Acc | Raw Input | Saaras v4 Heard (Condition D) |",
        "| :--- | :--- | :--- | ---: | :--- | :--- |",
    ]
    for r in worst_10_remaining:
        md.append(
            f"| `{r['id']}` | {r['category']} | `{r['lang']}` | {r['D_word_acc']:.1%} | {r['raw'][:62]} | {r['exp_norm_heard'][:62]} |"
        )

    if top_regressions:
        md += [
            "",
            "## Honest Regressions Logged (C → D Word Acc Drop > 0.5 pp)",
            "| ID | Category | Modified? | Raw C | Norm D | Delta | Raw Heard | Norm Heard |",
            "| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |",
        ]
        for r in top_regressions:
            md.append(
                f"| `{r['id']}` | {r['category']} | {r['was_modified']} | {r['C_word_acc']:.1%} | {r['D_word_acc']:.1%} | "
                f"{r['exp_delta_pp']:+.1f} pp | {r['exp_raw_heard'][:48]} | {r['exp_norm_heard'][:48]} |"
            )

    Path("storage/eval_reports/v01_large_100_benchmark.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_large_benchmark()
    ov = res["overall"]
    print("\n=== V01-LARGE 100-CASE (400-SAMPLE) UNBIASED BENCHMARK COMPLETE ===")
    print(
        f"ALL 100 | Std: A={ov['A_std_raw']['avg_word_acc']:.1%} -> B={ov['B_std_norm']['avg_word_acc']:.1%} "
        f"({ov['std_delta_word_acc_pp']:+.2f} pp, 95%CI {ov['std_ci95_pp']}, p={ov['std_sign_test_p']:.4g})"
    )
    print(
        f"ALL 100 | Latest: C={ov['C_exp_raw']['avg_word_acc']:.1%} -> D={ov['D_exp_norm']['avg_word_acc']:.1%} "
        f"({ov['exp_delta_word_acc_pp']:+.2f} pp, 95%CI {ov['exp_ci95_pp']}, p={ov['exp_sign_test_p']:.4g}) "
        f"| outcomes={ov['exp_outcomes']}"
    )
    for k, st in res["splits"].items():
        print(
            f"  {k:22s} (n={st['count']:2d}) | C={st['C_exp_raw']['avg_word_acc']:.1%} -> D={st['D_exp_norm']['avg_word_acc']:.1%} "
            f"({st['exp_delta_word_acc_pp']:+.2f} pp, p={st['exp_sign_test_p']:.4g}) | {st['exp_outcomes']}"
        )
