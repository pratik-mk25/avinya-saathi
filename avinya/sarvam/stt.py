"""Sarvam Saaras v4 Speech-to-Text REST API integration with domain keyterm prompting."""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Optional

from avinya.config import UNIVERSITY_KEYTERMS, settings
from .client import SarvamServiceError, get_sarvam_client


@dataclass
class TranscriptResult:
    transcript: str
    language_code: str
    mode: str
    model: str


class SaarasSTTService:
    """Transcribes student voice queries and graduating senior handovers via saaras:v4."""

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str = "voice.webm",
        language_code: Optional[str] = None,
        mode: str = "codemix",
        keyterms: Optional[list[str]] = None,
    ) -> TranscriptResult:
        """Call Saaras v4 REST STT with keyterm prompting for campus & university jargon."""
        if not settings.is_live:
            raise SarvamServiceError(
                "SARVAM_API_KEY is required for live Saaras v4 speech-to-text.",
                status_code=403,
            )

        client = get_sarvam_client(timeout=60.0)
        audio_stream = io.BytesIO(audio_bytes)
        audio_stream.name = filename

        kwargs = {
            "file": audio_stream,
            "model": settings.stt_model,
            "mode": mode,
            "keyterms": (keyterms or UNIVERSITY_KEYTERMS)[:50],
        }
        if language_code and language_code != "unknown":
            kwargs["language_code"] = language_code

        response = client.speech_to_text.transcribe(**kwargs)
        transcript = getattr(response, "transcript", "") or ""
        detected_lang = getattr(response, "language_code", None) or language_code or "en-IN"

        return TranscriptResult(
            transcript=transcript.strip(),
            language_code=detected_lang,
            mode=mode,
            model=settings.stt_model,
        )
