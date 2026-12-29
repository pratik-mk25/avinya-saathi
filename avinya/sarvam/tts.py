"""Sarvam Text-to-Speech integration with Indian Academic/Regulatory Speech Normalizer.

Supports Bulbul v4 Flash and Sarvam's latest expressive TTS model (configured via local .env).
Includes a context-aware pre-TTS normalizer that fixes Roman numeral spelling issues
(e.g. 'Sem IV', 'Semester V', 'VII or VIII semester', 'Section III', '§6.4') so TTS speaks
natural ordinals/numbers instead of spelling out letters like 'V-I-I'.
"""

from __future__ import annotations

import base64
import io
import re
import wave
from dataclasses import dataclass

from avinya.config import SUPPORTED_LANGUAGES, settings
from .client import SarvamServiceError, get_sarvam_client


PERFORMANCE_TAG_RE = re.compile(r"</?(?:happy|sad|angry|fear|confused|lust|whisper|shout)>|\[[A-Z_]+\]")
CLOSING_TAG_RE = re.compile(r"</(?:happy|sad|angry|fear|confused|lust|whisper|shout)>")
MAX_TTS_CHUNK_CHARS = 480  # Safe margin under 500-char per-request limit (tags included)
MAX_TTS_CHUNKS = 4         # Stitch up to ~1,920 chars losslessly so long answers are never truncated

ROMAN_TO_INT: dict[str, int] = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
    "XIII": 13,
    "XIV": 14,
    "XV": 15,
    "XVI": 16,
    "XVII": 17,
    "XVIII": 18,
    "XIX": 19,
    "XX": 20,
}

ORDINAL_WORDS: dict[int, str] = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
    11: "eleventh",
    12: "twelfth",
    13: "thirteenth",
    14: "fourteenth",
    15: "fifteenth",
    16: "sixteenth",
    17: "seventeenth",
    18: "eighteenth",
    19: "nineteenth",
    20: "twentieth",
}

ROMAN_TOKEN = r"(?:XX|XIX|XVIII|XVII|XVI|XV|XIV|XIII|XII|XI|IX|X|VIII|VII|VI|IV|V|III|II|I)"

# Matches: "Semester V", "Sem IV", "Semesters III and IV", "Section II", "Order VII", "Part IV", "Annex III", "Schedule VI"
PREFIXED_ROMAN_RE = re.compile(
    rf"\b(?P<label>Semesters?|Sems?|Sections?|Orders?|Parts?|Annexures?|Annex|Schedules?|Ordinances?|Articles?|Chapters?|Modules?|Units?|Levels?|Years?|Rules?|Clauses?)"
    rf"\s+(?P<r1>{ROMAN_TOKEN})(?:(?P<sep>\s*(?:,|/|and|or|to|-|–)\s*)(?P<r2>{ROMAN_TOKEN}))?\b",
    flags=re.I,
)

# Matches: "VII or VIII semester", "IV semester", "V and VI semesters", "III year"
SUFFIXED_ROMAN_RE = re.compile(
    rf"\b(?P<r1>{ROMAN_TOKEN})(?:(?P<sep>\s*(?:,|/|and|or|to|-|–)\s*)(?P<r2>{ROMAN_TOKEN}))?"
    rf"\s+(?P<label>semesters?|sems?|years?)\b",
    flags=re.I,
)

# Technical / brand CamelCase tokens that must NOT be split into separate words
CAMELCASE_ALLOWLIST: frozenset[str] = frozenset(
    {
        "LiPo",
        "Li-Ion",
        "DigiLocker",
        "Digilocker",
        "B.Tech",
        "M.Tech",
        "e-FIR",
        "iOS",
        "macOS",
        "iPhone",
        "iPad",
        "mAh",
        "kWh",
        "MHz",
        "GHz",
        "dBm",
        "pH",
        "WhatsApp",
        "YouTube",
        "GitHub",
        "PyTorch",
        "FastAPI",
        "OpenAI",
        "ChatGPT",
        "JavaScript",
        "TypeScript",
        "GraphRAG",
    }
)

_CAMELCASE_TOKEN_RE = re.compile(r"\b[A-Za-z]*[a-z][A-Z][A-Za-z]*\b")
_CAMELCASE_SPLIT_RE = re.compile(r"(?<=[a-z])(?=[A-Z])")
_ADJACENT_ACRONYM_RE = re.compile(r"(?<![A-Za-z])((?:[A-Z]\s+){2,}[A-Z])\s+([A-Z]{2,}\b)")


def _split_camelcase_oov(text: str) -> str:
    """Split CamelCase OOV compound names (e.g., IndiaCode -> India Code, AeroVision -> Aero Vision)."""

    def _repl(match: re.Match[str]) -> str:
        tok = match.group(0)
        if tok in CAMELCASE_ALLOWLIST:
            return tok
        return _CAMELCASE_SPLIT_RE.sub(" ", tok)

    return _CAMELCASE_TOKEN_RE.sub(_repl, text)


@dataclass
class TTSResult:
    audio_base64: str
    mime_type: str
    language_code: str
    speaker: str
    expressive_mode: bool
    warnings: list[str]
    normalized_text: str = ""


def strip_performance_tags(text: str) -> str:
    """Remove emotion/sound tags cleanly when synthesizing with standard fast TTS."""
    return re.sub(r"\s+", " ", PERFORMANCE_TAG_RE.sub("", text)).strip()


def sanitize_expressive_script(text: str) -> str:
    """Keep valid opening-only emotion/sound tags and strip invalid XML closing tags."""
    return re.sub(r"\s+", " ", CLOSING_TAG_RE.sub("", text)).strip()


def normalize_for_speech(text: str, language_code: str = "en-IN") -> str:
    """Convert regulatory Roman numerals & symbols into natural spoken form before TTS.

    Prevents TTS models from spelling out Roman numerals letter-by-letter ('I-V', 'V-I-I'):
    - 'Sem IV' / 'Semester V' -> 'Semester fourth' / 'Semester fifth' (English) or 'Semester 4' / 'Semester 5' (Indic)
    - 'VII or VIII semester' -> 'seventh or eighth semester' (English) or '7 or 8 semester' (Indic)
    - 'Section III' / 'Part II' / '§6.4' -> 'Section 3' / 'Part 2' / 'Section 6.4'
    - '≥75%' / '<=4' -> '75 percent or more' / 'up to 4'
    """
    use_english_ordinals = language_code == "en-IN"

    def _fmt_roman(token: str, as_ordinal: bool) -> str:
        num = ROMAN_TO_INT.get(token.upper())
        if num is None:
            return token
        if as_ordinal and use_english_ordinals:
            return ORDINAL_WORDS[num]
        return str(num)

    def _replace_prefixed(match: re.Match[str]) -> str:
        label = match.group("label")
        r1 = match.group("r1")
        sep = match.group("sep") or ""
        r2 = match.group("r2")
        is_sem_or_year = label.lower().startswith(("sem", "year"))
        expanded_label = "Semester" if label.lower() == "sem" else ("Semesters" if label.lower() == "sems" else label)
        v1 = _fmt_roman(r1, as_ordinal=is_sem_or_year)
        if r2:
            v2 = _fmt_roman(r2, as_ordinal=is_sem_or_year)
            return f"{expanded_label} {v1}{sep}{v2}"
        return f"{expanded_label} {v1}"

    def _replace_suffixed(match: re.Match[str]) -> str:
        r1 = match.group("r1")
        sep = match.group("sep") or ""
        r2 = match.group("r2")
        label = match.group("label")
        expanded_label = "semester" if label.lower() == "sem" else ("semesters" if label.lower() == "sems" else label)
        v1 = _fmt_roman(r1, as_ordinal=True)
        if r2:
            v2 = _fmt_roman(r2, as_ordinal=True)
            return f"{v1}{sep}{v2} {expanded_label}"
        return f"{v1} {expanded_label}"

    # 0. Conversational speech-rhythm cleanup (strip markdown & awkward written Latin abbreviations)
    out = re.sub(r"[*_`]+", "", text)
    out = re.sub(r"\be\.g\.,?\s*", "for example, ", out, flags=re.I)
    out = re.sub(r"\bi\.e\.,?\s*", "that is, ", out, flags=re.I)
    out = re.sub(r"\betc\.", "and so on", out, flags=re.I)
    out = re.sub(r"\bapprox\.?\s*", "about ", out, flags=re.I)
    out = re.sub(r"\bB\.E\.?\s*/\s*B\.Tech\.?", "B E or B Tech", out, flags=re.I)
    # Prevent TTS from spelling out ALL-CAPS proper names letter-by-letter
    out = re.sub(r"\bAVINYA\b", "Avinya", out)
    out = re.sub(r"\bTESSERACT\b", "Tesseract", out)
    out = re.sub(r"\bVIHANG\b", "Vihang", out)

    out = PREFIXED_ROMAN_RE.sub(_replace_prefixed, out)
    out = SUFFIXED_ROMAN_RE.sub(_replace_suffixed, out)

    # 1. Legal/regulatory section symbol & Indian currency (currency BEFORE unit 'L'!)
    out = re.sub(r"§\s*(\d+(?:\.\d+)*)", r"Section \1", out)
    out = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Ll]\b", r"\1 lakh rupees", out)
    out = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Cc][Rr]\b", r"\1 crore rupees", out)

    # 2. Comparators (>=, ≥, <=, ≤) with OR without '%' + standalone '%' (English & Indic code-switch safe)
    out = re.sub(r"(?:>=|≥)\s*(\d+(?:\.\d+)?)\s*%", r"at least \1 percent", out)
    out = re.sub(r"(?:<=|≤)\s*(\d+(?:\.\d+)?)\s*%", r"up to \1 percent", out)
    out = re.sub(r"(?:>=|≥)\s*(\d+(?:\.\d+)?)", r"at least \1", out)
    out = re.sub(r"(?:<=|≤)\s*(\d+(?:\.\d+)?)", r"up to \1", out)
    out = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"\1 percent", out)
    out = out.replace("≥", " at least ").replace("≤", " up to ").replace("§", " Section ")

    # 3. NeMo-style measure/unit expansion (decimal-only V preserves '5V' hardware shorthand)
    out = re.sub(r"(?<![₹$\d.\w])(\d+(?:\.\d+)?)\s*L\b", r"\1 litre", out)
    out = re.sub(r"(?<!\w)(\d+(?:\.\d+)?)\s*kg\b", r"\1 kilogram", out, flags=re.I)
    out = re.sub(r"(?<!\w)(\d+(?:\.\d+)?)\s*km\b", r"\1 kilometre", out, flags=re.I)
    out = re.sub(r"(?<!\w)(\d+(?:\.\d+)?)\s*mAh\b", r"\1 milliamp hour", out)
    out = re.sub(r"(?<!\w)(\d+(?:\.\d+)?)\s*MHz\b", r"\1 megahertz", out)
    out = re.sub(r"(?<!\w)(\d+(?:\.\d+)?)\s*GHz\b", r"\1 gigahertz", out)
    out = re.sub(r"(?<!\w)(\d+\.\d+)\s*V\b", r"\1 volt", out)

    # 4. General CamelCase OOV compound splitting (DigitalSky, SpeedyBee, IndiaCode, AeroVision)
    out = _split_camelcase_oov(out)

    # 5. Apply RSI-verified pronunciation lexicon (e.g., BNS, BNSS, CPC, SGBAU, SSGMCE, AISI, AIS-156)
    try:
        from avinya.rsi import SpeechLexicon

        out = SpeechLexicon().apply(out)
    except Exception:
        pass

    # 6. Insert a micro-pause comma between a spaced letter acronym and an adjacent uppercase acronym
    #    (e.g. 'S G B A U NEP' -> 'S G B A U, NEP') so TTS does not fuse them into 'SGBAUNEP'.
    out = _ADJACENT_ACRONYM_RE.sub(r"\1, \2", out)

    out = re.sub(r"\s+", " ", out).strip()

    # 7. Auto-insert gentle prosodic breath pauses ONLY for high phonetic-stress tongue-twisters
    #    (stress_score >= 0.55) across all 11 supported languages; normal queries stay 100% untouched.
    try:
        from avinya.tongue_twister_rsi import clean_phonetic_rhythm

        rhythm = clean_phonetic_rhythm(out, language_code=language_code)
        if rhythm["stress_score"] >= 0.55:
            out = rhythm["cleaned_text"]
    except Exception:
        pass

    return out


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
                if len(word) > max_chars:
                    if buf:
                        chunks.append(buf)
                        buf = ""
                    # Preserve every character of overlong tokens (zero truncation!)
                    for start in range(0, len(word), max_chars):
                        chunks.append(word[start : start + max_chars])
                    continue
                candidate = f"{buf} {word}".strip()
                if len(candidate) <= max_chars:
                    buf = candidate
                else:
                    if buf:
                        chunks.append(buf)
                    buf = word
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


def _concat_wav_bytes(wav_parts: list[bytes]) -> bytes:
    """Losslessly concatenate multiple PCM WAV audio chunks using Python stdlib `wave`."""
    if len(wav_parts) == 1:
        return wav_parts[0]
    frames: list[bytes] = []
    params = None
    for part in wav_parts:
        with wave.open(io.BytesIO(part), "rb") as wf:
            if params is None:
                params = wf.getparams()
            frames.append(wf.readframes(wf.getnframes()))
    if params is None:
        return wav_parts[0]
    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as out_wf:
        out_wf.setparams(params)
        for fr in frames:
            out_wf.writeframes(fr)
    return out_buf.getvalue()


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
        normalize_speech: bool = True,
        pace: float | None = None,
        temperature: float | None = None,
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
        prepared_text = sanitize_expressive_script(text) if use_expressive else strip_performance_tags(text)

        effective_pace = 0.96 if pace is None else pace
        effective_temp = 0.45 if temperature is None else temperature

        if normalize_speech:
            # Measure phonetic stress before breath commas are inserted so pace/temp auto-adjust smoothly
            if pace is None or temperature is None:
                try:
                    from avinya.tongue_twister_rsi import clean_phonetic_rhythm

                    rhythm = clean_phonetic_rhythm(prepared_text, language_code=lang_spec.code)
                    if rhythm["stress_score"] >= 0.55:
                        if pace is None:
                            effective_pace = rhythm["recommended_pace"]
                        if temperature is None:
                            effective_temp = rhythm["recommended_temperature"]
                except Exception:
                    pass
            prepared_text = normalize_for_speech(prepared_text, language_code=lang_spec.code)

        chunks = chunk_for_tts(prepared_text)[:MAX_TTS_CHUNKS]
        if not chunks:
            raise SarvamServiceError("Cannot synthesize empty text.")

        client = get_sarvam_client(timeout=90.0)
        warnings: list[str] = []
        wav_parts: list[bytes] = []

        for chunk in chunks:
            response = client.text_to_speech.convert(
                text=chunk,
                language_code=lang_spec.code,
                model=model_id,
                speaker=chosen_speaker,
                temperature=effective_temp,
                pace=effective_pace,
                enable_preprocessing=True,
            )
            audios = getattr(response, "audios", None) or []
            if not audios:
                raise SarvamServiceError("Sarvam TTS returned no audio payload.")
            resp_warnings = getattr(response, "warnings", None)
            if resp_warnings:
                warnings.extend(str(w) for w in resp_warnings)
            wav_parts.append(base64.b64decode(audios[0]))

        stitched_wav = _concat_wav_bytes(wav_parts)
        stitched_b64 = base64.b64encode(stitched_wav).decode("ascii")
        return TTSResult(
            audio_base64=stitched_b64,
            mime_type="audio/wav",
            language_code=lang_spec.code,
            speaker=chosen_speaker,
            expressive_mode=use_expressive,
            warnings=warnings,
            normalized_text=" ".join(chunks),
        )
