"""Sarvam Mayura / Translate API integration supporting all 10 Indian languages + English."""

from __future__ import annotations

from avinya.config import SUPPORTED_LANGUAGES, settings
from .client import get_sarvam_client


class SarvamTranslateService:
    """Translates answers, citations, and checklists across 10 Indian languages using Mayura v1."""

    def translate(
        self,
        text: str,
        target_language_code: str,
        source_language_code: str = "en-IN",
        mode: str = "modern-colloquial",
    ) -> str:
        if not text.strip() or target_language_code == source_language_code:
            return text
        if target_language_code not in SUPPORTED_LANGUAGES:
            return text
        if not settings.is_live:
            return text

        client = get_sarvam_client(timeout=45.0)
        response = client.text.translate(
            input=text[:1800],
            source_language_code=source_language_code,
            target_language_code=target_language_code,
            model=settings.translate_model,
            mode=mode,
        )
        translated = getattr(response, "translated_text", None)
        return translated.strip() if translated else text
