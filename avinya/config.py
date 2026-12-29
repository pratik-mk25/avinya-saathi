"""Central configuration, 10-Indian-language catalog, and domain keyterms for Avinya."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class LanguageSpec:
    """Language configuration aligned with Sarvam AI BCP-47 codes."""

    code: str
    name: str
    native_name: str
    tts_speaker: str
    doc_ai_code: str


# 10 Indian languages + Indian English (11 languages total)
# Uses Sarvam's native conversational / companion speaker personas per language (never ads voices!)
# Note: Odia uses 'od-IN' for REST STT, TTS, Translation, and Document Digitization.
SUPPORTED_LANGUAGES: dict[str, LanguageSpec] = {
    "en-IN": LanguageSpec("en-IN", "English (India)", "English", "ishita_enhi_companion", "en-IN"),
    "hi-IN": LanguageSpec("hi-IN", "Hindi", "हिंदी", "roopa_hi_conversational", "hi-IN"),
    "mr-IN": LanguageSpec("mr-IN", "Marathi", "मराठी", "ishita_mr_conversational", "mr-IN"),
    "ta-IN": LanguageSpec("ta-IN", "Tamil", "தமிழ்", "gokul_ta_narration", "ta-IN"),
    "te-IN": LanguageSpec("te-IN", "Telugu", "తెలుగు", "kavitha_te_conversation", "te-IN"),
    "bn-IN": LanguageSpec("bn-IN", "Bengali", "বাংলা", "roopa_bn_conversational", "bn-IN"),
    "gu-IN": LanguageSpec("gu-IN", "Gujarati", "ગુજરાતી", "pooja_gu_conversational", "gu-IN"),
    "kn-IN": LanguageSpec("kn-IN", "Kannada", "ಕನ್ನಡ", "chaitra_kn_conversation", "kn-IN"),
    "ml-IN": LanguageSpec("ml-IN", "Malayalam", "മലയാളം", "aparna_en_companion", "ml-IN"),
    "pa-IN": LanguageSpec("pa-IN", "Punjabi", "ਪੰਜਾਬੀ", "anand_pa_conversation", "pa-IN"),
    "od-IN": LanguageSpec("od-IN", "Odia", "ଓଡ଼ିଆ", "aparna_en_companion", "od-IN"),
}

# Domain keyterms passed to Saaras v4 STT for crisp Indian university & campus jargon recognition
UNIVERSITY_KEYTERMS: list[str] = [
    "Avinya",
    "ATKT",
    "NEP 2020",
    "CGPA",
    "SGPA",
    "Condonation",
    "Ordinance",
    "HOD",
    "Registrar",
    "Exam Cell",
    "Backlog",
    "Revaluation",
    "UGC",
    "AICTE",
    "Hostel",
    "Scholarship",
    "F405",
    "LiPo",
    "ESC",
    "Credit Transfer",
    "ABC ID",
    "Semester",
]


@dataclass
class Settings:
    sarvam_api_key: str = field(default_factory=lambda: os.getenv("SARVAM_API_KEY", "").strip())
    llm_model: str = field(default_factory=lambda: os.getenv("SARVAM_LLM_MODEL", "sarvam-105b"))
    conversation_model: str = field(
        default_factory=lambda: os.getenv("SARVAM_CONVERSATION_MODEL", "sarvam-105b-conversations")
    )
    embedding_model: str = field(
        default_factory=lambda: os.getenv("SARVAM_EMBEDDING_MODEL", "embeddinggemma-2")
    )
    prism_model: str = field(default_factory=lambda: os.getenv("SARVAM_PRISM_MODEL", "sarvam-prism"))
    stt_model: str = field(default_factory=lambda: os.getenv("SARVAM_STT_MODEL", "saaras:v4"))
    tts_model: str = field(default_factory=lambda: os.getenv("SARVAM_TTS_MODEL", "bulbul:v4-flash"))
    expressive_tts_model: str = field(
        default_factory=lambda: os.getenv("SARVAM_EXPRESSIVE_TTS_MODEL", "bulbul:v4-flash")
    )
    translate_model: str = field(
        default_factory=lambda: os.getenv("SARVAM_TRANSLATE_MODEL", "mayura:v1")
    )
    storage_dir: Path = field(
        default_factory=lambda: Path(os.getenv("AVINYA_STORAGE_DIR", "./storage")).resolve()
    )
    rate_limit_per_min: int = field(
        default_factory=lambda: int(os.getenv("AVINYA_RATE_LIMIT_PER_MIN", "30"))
    )
    admin_passcode: str = field(
        default_factory=lambda: os.getenv("AVINYA_ADMIN_PASSCODE", "avinya-admin")
    )
    require_admin_auth: bool = field(
        default_factory=lambda: (
            os.getenv("AVINYA_REQUIRE_ADMIN_AUTH", "").strip().lower() in {"1", "true", "yes"}
            or bool(os.getenv("VERCEL"))
        )
    )
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_v2_base_url: str = "https://api.sarvam.ai/v2"

    @property
    def is_vercel(self) -> bool:
        return bool(os.getenv("VERCEL"))

    @property
    def writable_storage_dir(self) -> Path:
        if self.is_vercel:
            return Path("/tmp/avinya_storage")
        return self.storage_dir

    @property
    def is_live(self) -> bool:
        return bool(self.sarvam_api_key and self.sarvam_api_key != "your_sarvam_api_key_here")

    @property
    def uses_expressive_tts(self) -> bool:
        return bool(self.expressive_tts_model and self.expressive_tts_model != self.tts_model)


settings = Settings()
