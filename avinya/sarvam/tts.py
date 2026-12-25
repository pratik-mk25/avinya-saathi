"""Sarvam Text-to-Speech integration (Bulbul v4 Flash + env-configured expressive TTS model)."""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass

from avinya.config import SUPPORTED_LANGUAGES, settings
from .client import SarvamServiceError, get_sarvam_client


PERFORMANCE_TAG_RE = re.compile(r"</?(?:happy|sad|angry|fear|confused|lust|whisper|shout)>|\[[A-Z_]+\]")
MAX_TTS_CHUNK_CHARS = 480  # Safe margin under 500-char per-request limit (tags included)


@dataclass
class TTSResult:
    audio_base64: str
    mime_type: str
    language_code: str
    speaker: str
    expressive_mode: bool
    warnings: list[str]


def strip_performance_tags(text: str) -> str:
    """Remove emotion/sound tags cleanly when synthesizing with standard fast TTS."""
    return re.sub(r"\s+", " ", PERFORMANCE_TAG_RE.sub("", text)).strip()


def chunk_for_tts(text: str, max_chars: int = MAX_TTS_CHUNK_CHARS) -> list[str]:
    """Split text cleanly on sentence boundaries so every chunk stays within <=500 chars."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?।])\s+", cleaned)
    chunks: list[str] = []
    current = ""
    for sent in sentences:
        if len(sent) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            words = sent.split()
            buf = ""
            for word in words:
                candidate = f"{buf} {word}".strip()
                if len(candidate) <= max_chars:
                    buf = candidate
                else:
                    if buf:
                        chunks.append(buf)
                    buf = word[:max_chars]
            if buf:
                chunks.append(buf)
        elif len(f"{current} {sent}".strip()) <= max_chars:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current.strip())
            current = sent
    if current:
        chunks.append(current.strip())
    return chunks


class BulbulTTSService:
    """Generates natural Indian-language speech using Bulbul v4 Flash or Sarvam's latest TTS model.

    Note: The expressive model ID is supplied exclusively via the SARVAM_EXPRESSIVE_TTS_MODEL
    environment variable and is never hardcoded in public source files.
    """

    def synthesize(
        self,
        text: str,
        language_code: str = "en-IN",
        expressive: bool = False,
        speaker: str | None = None,
    ) -> TTSResult:
        if not settings.is_live:
            raise SarvamServiceError(
                "SARVAM_API_KEY is required for live Sarvam Text-to-Speech.",
                status_code=403,
            )

        lang_spec = SUPPORTED_LANGUAGES.get(language_code, SUPPORTED_LANGUAGES["en-IN"])
        chosen_speaker = speaker or lang_spec.tts_speaker

        use_expressive = expressive and settings.uses_expressive_tts
        model_id = settings.expressive_tts_model if use_expressive else settings.tts_model
        prepared_text = text.strip() if use_expressive else strip_performance_tags(text)
        chunks = chunk_for_tts(prepared_text)
        if not chunks:
            raise SarvamServiceError("Cannot synthesize empty text.")

        client = get_sarvam_client(timeout=90.0)
        warnings: list[str] = []

        # Synthesize first chunk (up to 480 chars — ideal for concise spoken answers)
        response = client.text_to_speech.convert(
            text=chunks[0],
            language_code=lang_spec.code,
            model=model_id,
            speaker=chosen_speaker,
        )
        audios = getattr(response, "audios", None) or []
        if not audios:
            raise SarvamServiceError("Sarvam TTS returned no audio payload.")

        resp_warnings = getattr(response, "warnings", None)
        if resp_warnings:
            warnings.extend(str(w) for w in resp_warnings)

        # Validate base64 integrity before returning
        base64.b64decode(audios[0])
        return TTSResult(
            audio_base64=audios[0],
            mime_type="audio/wav",
            language_code=lang_spec.code,
            speaker=chosen_speaker,
            expressive_mode=use_expressive,
            warnings=warnings,
        )
