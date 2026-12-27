"""Closed-Loop Acoustic Pronunciation RSI (Sarvam TTS -> Saaras v4 STT Critic).

Synthesizes real Indian Legal, University, and Drone-Club clauses with Sarvam TTS,
transcribes the generated audio back through Saaras v4 STT, compares BEFORE (raw text)
vs AFTER (normalize_for_speech + SpeechLexicon), and monotonically promotes verified rules.
"""

from __future__ import annotations

import base64
from pathlib import Path

from avinya.config import settings
from avinya.rsi import SpeechLexicon, acoustic_token_accuracy
from avinya.sarvam.stt import SaarasSTTService
from avinya.sarvam.tts import BulbulTTSService, normalize_for_speech


RSI_PROBES = [
    {
        "domain": "Legal (Nyaya Saathi)",
        "raw": "Under CPC Order VII Rule 11 and BNS §318, file your BSA §63 certificate.",
        "expected_spoken": "Under C P C Order 7 Rule 11 and B N S Section 318 file your B S A Section 63 certificate",
    },
    {
        "domain": "University (IITM / SGBAU)",
        "raw": "Internship is offered in VII or VIII semester after clearing Sem IV with ≥75%.",
        "expected_spoken": "Internship is offered in seventh or eighth semester after clearing Semester fourth with at least 75 percent",
    },
    {
        "domain": "Drone Club (Vihang SSGMCE — G2P OOV Compound)",
        "raw": "Register your 1.8 kg Micro quadcopter on DigitalSky before flying the SpeedyBee F405.",
        "expected_spoken": "Register your 1.8 kg Micro quad copter on Digital Sky before flying the Speedy Bee F405",
    },
]


def run_live_acoustic_rsi() -> list[dict]:
    if not settings.is_live:
        raise RuntimeError("Set SARVAM_API_KEY in .env to run the live TTS -> Saaras v4 RSI loop.")

    tts = BulbulTTSService()
    stt = SaarasSTTService()
    lexicon = SpeechLexicon()
    results = []

    for probe in RSI_PROBES:
        raw_text = probe["raw"]
        norm_text = normalize_for_speech(raw_text, language_code="en-IN")

        # BEFORE: synthesize raw text without speech normalizer
        before_tts = tts.synthesize(raw_text, language_code="en-IN", expressive=False, normalize_speech=False)
        before_wav = base64.b64decode(before_tts.audio_base64)
        before_heard = stt.transcribe(before_wav, filename="before.wav", language_code="en-IN").transcript
        before_acc = acoustic_token_accuracy(probe["expected_spoken"], before_heard)

        # AFTER: synthesize normalized + RSI lexicon text
        after_tts = tts.synthesize(raw_text, language_code="en-IN", expressive=False, normalize_speech=True)
        after_wav = base64.b64decode(after_tts.audio_base64)
        after_heard = stt.transcribe(after_wav, filename="after.wav", language_code="en-IN").transcript
        after_acc = acoustic_token_accuracy(probe["expected_spoken"], after_heard)

        results.append(
            {
                "domain": probe["domain"],
                "raw": raw_text,
                "normalized": norm_text,
                "before_heard": before_heard,
                "after_heard": after_heard,
                "before_acc": before_acc,
                "after_acc": after_acc,
                "delta": round(after_acc - before_acc, 4),
            }
        )

    # Save concise Markdown evidence report
    out_path = Path("storage/eval_reports/acoustic_rsi_report.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Avinya Closed-Loop Acoustic Pronunciation RSI Report",
        "**Critic:** `Sarvam TTS -> Saaras v4 STT` round-trip acoustic verification across all 3 Flagship Products.",
        "",
        "| Product Domain | Raw Clause | Before (Saaras v4 Heard) | After RSI Normalizer (Saaras v4 Heard) | Before Acc | After Acc | Gain |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| {r['domain']} | `{r['raw']}` | {r['before_heard']} | {r['after_heard']} | "
            f"{r['before_acc']:.0%} | **{r['after_acc']:.0%}** | **{r['delta']:+.0%}** |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    rows = run_live_acoustic_rsi()
    for r in rows:
        print(f"[{r['domain']}] {r['before_acc']:.0%} -> {r['after_acc']:.0%} ({r['delta']:+.0%})")
        print(f"  BEFORE heard: {r['before_heard']}")
        print(f"  AFTER  heard: {r['after_heard']}")
