"""Credit-frugal 7-in-1 Live Sarvam AI Smoke Test.

Verifies every integrated Sarvam product using your SARVAM_API_KEY in .env
while spending minimal credits (~5-10 credits total):
  1. Sarvam 105B (/v2/chat/completions)
  2. Token Factory EmbeddingGemma 2 (/v2/embeddings)
  3. Sarvam Prism Decisions API (/v2/systemone)
  4. Mayura Translate (/translate — English -> Marathi)
  5. Bulbul v4 Flash + env-configured Expressive TTS (/text-to-speech)
  6. Saaras v4 STT round-trip on the generated WAV (/speech-to-text)
  7. Document AI Parse (/doc-ai/v1) — optional via --with-ocr <pdf_path>

Usage:
    PYTHONPATH=. .venv/bin/python scripts/verify_sarvam_live.py
    PYTHONPATH=. .venv/bin/python scripts/verify_sarvam_live.py --with-ocr path/to/sample.pdf
"""

from __future__ import annotations

import argparse
import base64
import time
from pathlib import Path

from avinya.config import settings
from avinya.sarvam import (
    BulbulTTSService,
    DocumentAIService,
    EmbeddingsService,
    PrismDecisionService,
    SaarasSTTService,
    SarvamLLMService,
    SarvamTranslateService,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify all 7 live Sarvam AI APIs.")
    parser.add_argument("--with-ocr", type=str, default=None, help="Optional PDF/image path to test Document AI Parse")
    args = parser.parse_args()

    if not settings.is_live:
        print("[BLOCKED] SARVAM_API_KEY is not set in /home/pratu/Downloads/avinya-saathi/.env")
        print("Add SARVAM_API_KEY=<your-key> to .env and re-run this script.")
        raise SystemExit(1)

    print("=== AVINYA 7-API LIVE SARVAM SMOKE TEST ===")
    out_dir = settings.storage_dir / "audio_cache"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Sarvam 105B
    t0 = time.monotonic()
    llm = SarvamLLMService()
    extracted = llm.extract_knowledge_graph(
        "Exam Circular #19 amends Ordinance 6.4 and allows up to 4 ATKT backlogs for Sem 5 promotion.",
        doc_title="Smoke Test Circular",
    )
    print(f"[1/7] Sarvam 105B OK ({int((time.monotonic()-t0)*1000)}ms) -> {len(extracted.get('entities', []))} entities")

    # 2. Token Factory EmbeddingGemma 2
    t0 = time.monotonic()
    emb = EmbeddingsService()
    doc_vecs = emb.embed_documents(["Ordinance 6.4 allows 4 ATKT backlogs."], titles=["ATKT"])
    q_vec = emb.embed_query("How many ATKT backlogs are allowed?")
    sim = float(doc_vecs[0] @ q_vec)
    print(f"[2/7] Token Factory EmbeddingGemma 2 OK ({int((time.monotonic()-t0)*1000)}ms) -> dim={len(q_vec)}, sim={sim:.3f}")

    # 3. Sarvam Prism
    t0 = time.monotonic()
    prism = PrismDecisionService()
    verdict = prism.evaluate_policy_verdict(
        question="I have 2 backlogs and 71% attendance with medical leave. Am I promoted?",
        evidence="Circular #19 allows up to 4 backlogs. Reg 3.1 allows 65-74% with medical condonation.",
        draft_answer="Conditionally eligible subject to HOD medical condonation under Reg 3.1.",
    )
    print(
        f"[3/7] Sarvam Prism OK ({int((time.monotonic()-t0)*1000)}ms) -> "
        f"verdict={verdict.verdict} (conf={verdict.confidence:.2f}, grounded={verdict.grounding_score:.2f})"
    )

    # 4. Mayura Translate (EN -> Marathi)
    t0 = time.monotonic()
    tr = SarvamTranslateService()
    mr_text = tr.translate(
        "You are conditionally eligible for Semester 5 promotion.",
        target_language_code="mr-IN",
        source_language_code="en-IN",
    )
    print(f"[4/7] Mayura Translate (en->mr) OK ({int((time.monotonic()-t0)*1000)}ms) -> {mr_text}")

    # 5. Bulbul v4 Flash + Expressive TTS (if configured in .env)
    t0 = time.monotonic()
    tts = BulbulTTSService()
    flash_res = tts.synthesize(
        text="You are conditionally eligible for Semester 5 under Circular 19.",
        language_code="en-IN",
        expressive=False,
    )
    wav_path = out_dir / "smoke_flash.wav"
    wav_bytes = base64.b64decode(flash_res.audio_base64)
    wav_path.write_bytes(wav_bytes)
    print(f"[5a/7] Bulbul v4 Flash OK ({int((time.monotonic()-t0)*1000)}ms) -> {len(wav_bytes)} bytes saved to {wav_path.name}")

    if settings.uses_expressive_tts:
        t0 = time.monotonic()
        exp_res = tts.synthesize(
            text="<happy>Good news! You qualify for Semester 5 promotion, just submit your HOD medical form within 7 days.",
            language_code="en-IN",
            expressive=True,
        )
        exp_path = out_dir / "smoke_expressive.wav"
        exp_bytes = base64.b64decode(exp_res.audio_base64)
        exp_path.write_bytes(exp_bytes)
        print(
            f"[5b/7] Sarvam Latest Expressive TTS OK ({int((time.monotonic()-t0)*1000)}ms) -> "
            f"{len(exp_bytes)} bytes, warnings={exp_res.warnings}"
        )
    else:
        print("[5b/7] Expressive TTS skipped (set SARVAM_EXPRESSIVE_TTS_MODEL in local .env to test Beta access)")

    # 6. Saaras v4 STT round-trip on the generated WAV
    t0 = time.monotonic()
    stt = SaarasSTTService()
    tr_res = stt.transcribe(audio_bytes=wav_bytes, filename="smoke_flash.wav", language_code="en-IN", mode="transcribe")
    print(f"[6/7] Saaras v4 STT round-trip OK ({int((time.monotonic()-t0)*1000)}ms) -> '{tr_res.transcript}'")

    # 7. Document AI OCR (optional real PDF)
    if args.with_ocr:
        pdf_path = Path(args.with_ocr)
        t0 = time.monotonic()
        doc_ai = DocumentAIService()
        parsed = doc_ai.parse_file(pdf_path.read_bytes(), filename=pdf_path.name, content_type="application/pdf")
        print(
            f"[7/7] Document AI Parse OK ({int((time.monotonic()-t0)*1000)}ms) -> "
            f"job={parsed.job_id}, {len(parsed.markdown)} chars extracted"
        )
    else:
        print("[7/7] Document AI ready — pass --with-ocr <sample.pdf> to test live OCR on a real university PDF.")

    print("=== ALL CHECKED SARVAM APIS PASSED ===")


if __name__ == "__main__":
    main()
