"""Sarvam AI SDK & REST client wrappers covering all 7 integrated Sarvam products."""

from .client import SarvamServiceError, get_openai_v2_client, get_sarvam_client
from .document_ai import DocumentAIService
from .embeddings import EmbeddingsService
from .llm import SarvamLLMService
from .prism import PrismDecisionService
from .stt import SaarasSTTService
from .translate import SarvamTranslateService
from .tts import BulbulTTSService

__all__ = [
    "SarvamServiceError",
    "get_sarvam_client",
    "get_openai_v2_client",
    "DocumentAIService",
    "SarvamLLMService",
    "EmbeddingsService",
    "PrismDecisionService",
    "SaarasSTTService",
    "BulbulTTSService",
    "SarvamTranslateService",
]
