"""Unified Sarvam AI client factory and error normalization."""

from __future__ import annotations

from typing import Optional
import httpx
from openai import OpenAI
from sarvamai import SarvamAI

from avinya.config import settings


class SarvamServiceError(RuntimeError):
    """Normalized error for Sarvam API calls (handles 401/402/403 distinctly)."""

    def __init__(self, message: str, status_code: Optional[int] = None, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


def check_http_status(response: httpx.Response, service: str) -> None:
    """Validate Sarvam HTTP response status codes cleanly without blind retries on 402/401/403."""
    if response.status_code < 400:
        return
    code = response.status_code
    if code == 402:
        raise SarvamServiceError(
            f"[{service}] Sarvam credit balance exhausted (HTTP 402). Top up credits on Indus.",
            status_code=402,
            retryable=False,
        )
    if code in (401, 403):
        raise SarvamServiceError(
            f"[{service}] Invalid or unauthorized SARVAM_API_KEY (HTTP {code}).",
            status_code=code,
            retryable=False,
        )
    raise SarvamServiceError(
        f"[{service}] API call failed (HTTP {code}): {response.text[:300]}",
        status_code=code,
        retryable=code >= 500 or code == 429,
    )


def get_sarvam_client(timeout: float = 90.0) -> SarvamAI:
    """Return an official sarvamai SDK client authenticated via api-subscription-key."""
    if not settings.is_live:
        raise SarvamServiceError(
            "SARVAM_API_KEY is not configured. Set it in .env to call live Sarvam APIs.",
            status_code=403,
        )
    return SarvamAI(api_subscription_key=settings.sarvam_api_key, timeout=timeout)


def get_openai_v2_client(timeout: float = 60.0) -> OpenAI:
    """Return an OpenAI-compatible client pointed at Sarvam Token Factory /v2."""
    if not settings.is_live:
        raise SarvamServiceError(
            "SARVAM_API_KEY is not configured. Set it in .env to call Sarvam Token Factory /v2.",
            status_code=403,
        )
    return OpenAI(
        api_key=settings.sarvam_api_key,
        base_url=settings.sarvam_v2_base_url,
        default_headers={"api-subscription-key": settings.sarvam_api_key},
        timeout=timeout,
    )
