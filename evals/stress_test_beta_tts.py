"""Beta Testers Expressive TTS Stress-Test Harness (NDA-safe).

Stress-tests Sarvam's latest expressive TTS model (configured via SARVAM_EXPRESSIVE_TTS_MODEL
in local .env) vs. Bulbul v4 Flash across 6 Indian languages, emotion/sound tags, and Indian
academic acronyms (ATKT, SGBAU, CGPA, NEP 2020, IITM), logging latency, audio size, and warnings.

Usage:
    PYTHONPATH=. .venv/bin/python evals/stress_test_beta_tts.py
"""

from __future__ import annotations

import base64
import json
import time
from typing import Any

from avinya.config import settings
from avinya.sarvam.tts import BulbulTTSService


STRESS_CASES = [
    {
        "id": "en_happy_acronyms",
        "lang": "en-IN",
        "tag_focus": "<happy> + [LAUGH] + acronyms (CGPA, ATKT, IITM, NEP 2020)",
        "text": "<happy>Great news! [LAUGH] With an 8.5 CGPA and zero U grades, you qualify for IITM B.Tech Honours under NEP 2020.",
    },
    {
        "id": "mr_whisper_senior_tip",
        "lang": "mr-IN",
        "tag_focus": "<whisper> Marathi code-mixed senior tip (SGBAU, HOD, ATKT)",
        "text": "<whisper>एक सीनियर टीप सांगतो — SGBAU ATKT आणि medical form दुपारी 2 च्या आधी HOD सहीसह Exam Section मध्ये द्या.",
    },
    {
        "id": "hi_warning_safety",
        "lang": "hi-IN",
        "tag_focus": "<shout> / <fear> Hindi lab safety warning (4S LiPo, F405, ESC)",
        "text": "<fear>रुकिए! 4S LiPo battery को SpeedyBee F405 stack में लगाने से पहले हमेशा smoke stopper लगाएं, वरना ESC जल सकता है!",
    },
    {
        "id": "ta_confused_abstention",
        "lang": "ta-IN",
        "tag_focus": "<confused> Tamil polite abstention",
        "text": "<confused>மன்னிக்கவும், இந்த விதிமுறை எங்கள் அதிகாரப்பூர்வ சுற்றறிக்கையில் இல்லை. தயவுசெய்து Registrar அலுவலகத்தை அணுகவும்.",
    },
    {
        "id": "te_happy_credits",
        "lang": "te-IN",
        "tag_focus": "<happy> Telugu NEP credits",
        "text": "<happy>శుభవార్త! UGC NEP 2020 ప్రకారం 40 క్రెడిట్లతో UG సర్టిఫికెట్ మరియు 160 క్రెడిట్లతో ఆనర్స్ డిగ్రీ లభిస్తుంది.",
    },
    {
        "id": "bn_calm_guidance",
        "lang": "bn-IN",
        "tag_focus": "<happy> Bengali guidance",
        "text": "<happy>চিন্তা করবেন না, মেডিকেল সার্টিফিকেট এবং HOD অনুমোদন সহ আপনি সেমিস্টার ৫-এ প্রমোশন পাবেন।",
    },
]


def main() -> None:
    if not settings.is_live or not settings.uses_expressive_tts:
        print("[ERROR] Set both SARVAM_API_KEY and SARVAM_EXPRESSIVE_TTS_MODEL in local .env.")
        raise SystemExit(1)

    tts = BulbulTTSService()
    out_dir = settings.storage_dir / "audio_cache" / "beta_tts_stress"
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    print("=== BETA TESTERS EXPRESSIVE TTS STRESS TEST (6 LANGUAGES) ===")
    for case in STRESS_CASES:
        t0 = time.monotonic()
        exp_res = tts.synthesize(case["text"], language_code=case["lang"], expressive=True)
        exp_ms = int((time.monotonic() - t0) * 1000)
        exp_bytes = base64.b64decode(exp_res.audio_base64)
        (out_dir / f"{case['id']}_expressive.wav").write_bytes(exp_bytes)

        t1 = time.monotonic()
        fl_res = tts.synthesize(case["text"], language_code=case["lang"], expressive=False)
        fl_ms = int((time.monotonic() - t1) * 1000)
        fl_bytes = base64.b64decode(fl_res.audio_base64)

        row = {
            "id": case["id"],
            "language": case["lang"],
            "tag_focus": case["tag_focus"],
            "expressive_ms": exp_ms,
            "flash_ms": fl_ms,
            "expressive_bytes": len(exp_bytes),
            "flash_bytes": len(fl_bytes),
            "warnings": exp_res.warnings,
        }
        results.append(row)
        print(
            f"[{case['lang']}] {case['id']:22s} | Expressive={exp_ms:4d}ms ({len(exp_bytes)//1024:3d}KB) "
            f"vs Flash={fl_ms:4d}ms ({len(fl_bytes)//1024:3d}KB) | warnings={exp_res.warnings}"
        )

    rep_dir = settings.storage_dir / "eval_reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    rep_path = rep_dir / "beta_tts_stress_report.json"
    rep_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    avg_exp = round(sum(r["expressive_ms"] for r in results) / len(results))
    avg_fl = round(sum(r["flash_ms"] for r in results) / len(results))
    print(f"\nAvg Latency: Expressive={avg_exp}ms vs Bulbul v4 Flash={avg_fl}ms | Saved: {rep_path}")


if __name__ == "__main__":
    main()
