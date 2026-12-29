"""Bounded Recursive Self-Improvement (RSI) Engine for Avinya.

Implements three safe, monotonically verified self-improvement loops:
1. Inference-Time Prism Reflexion: expands retrieval & repairs borderline answers via Sarvam 105B
   only when Sarvam Prism faithfulness strictly improves.
2. Closed-Loop Acoustic Pronunciation RSI (TTS -> Saaras v4 STT): verifies what listeners actually
   hear from Sarvam TTS and promotes verified lexicon fixes into storage/speech_lexicon.json.
3. Workspace Knowledge-Gap Self-Healing Queue: logs unanswered (NEEDS_OFFICIAL_CHECK) questions per
   isolated workspace and automatically re-verifies & heals them once admins feed missing circulars.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from avinya.config import settings


DEFAULT_SPEECH_LEXICON: dict[str, str] = {
    "SGBAU": "S G B A U",
    "SSGMCE": "S S G M C E",
    "AISI": "A I S I",
    "BNSS": "B N S S",
    "BNS": "B N S",
    "BSA": "B S A",
    "CPC": "C P C",
    "DGCA": "D G C A",
    "AIS-156": "A I S 156",
    "e-FIR": "e F I R",
    "FIR": "F I R",
    "quadcopter": "quad copter",
    "Quadcopter": "quad copter",
    "quadcopters": "quad copters",
    "hexacopter": "hexa copter",
    "Hexacopter": "hexa copter",
    "hexacopters": "hexa copters",
    "DigitalSky": "Digital Sky",
    "SpeedyBee": "Speedy Bee",
    "IndiaCode": "India Code",
    "AeroVision": "Aero Vision",
}


class SpeechLexicon:
    """Persistent, monotonically verified pronunciation lexicon used by normalize_for_speech()."""

    def __init__(self, storage_path: Path | None = None):
        self.storage_path = storage_path or (settings.storage_dir / "speech_lexicon.json")
        self.rules: dict[str, str] = dict(DEFAULT_SPEECH_LEXICON)
        self.history: list[dict[str, Any]] = []
        self.load()

    def _runtime_path(self) -> Path:
        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def load(self) -> None:
        rt = self._runtime_path()
        src = rt if rt.exists() else self.storage_path
        if src.exists():
            try:
                raw = json.loads(src.read_text(encoding="utf-8"))
                self.rules = {**DEFAULT_SPEECH_LEXICON, **raw.get("rules", {})}
                self.history = list(raw.get("history", []))
                return
            except Exception:
                pass
        self.save()

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "rules": self.rules,
                "history": self.history[-50:],
            }
            target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def apply(self, text: str) -> str:
        out = text
        # Apply longer tokens first so BNSS is matched before BNS
        for src_tok in sorted(self.rules.keys(), key=len, reverse=True):
            spoken = self.rules[src_tok]
            out = re.sub(rf"\b{re.escape(src_tok)}\b", spoken, out)
        return out

    def promote_rule(
        self,
        source_token: str,
        spoken_form: str,
        before_score: float,
        after_score: float,
        note: str = "",
    ) -> bool:
        """Monotonic ratchet: accept rule ONLY if acoustic round-trip score strictly improves."""
        if after_score <= before_score:
            return False
        self.rules[source_token] = spoken_form
        self.history.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source_token": source_token,
                "spoken_form": spoken_form,
                "before_score": round(before_score, 4),
                "after_score": round(after_score, 4),
                "delta": round(after_score - before_score, 4),
                "note": note,
            }
        )
        self.save()
        return True


class KnowledgeGapTracker:
    """Tracks unanswered student/advocate questions per workspace so admins can self-heal blind spots."""

    def __init__(self, storage_path: Path | None = None):
        self.storage_path = storage_path or (settings.storage_dir / "knowledge_gaps.json")
        self.gaps: list[dict[str, Any]] = []
        self.load()

    def _runtime_path(self) -> Path:
        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def load(self) -> None:
        rt = self._runtime_path()
        src = rt if rt.exists() else self.storage_path
        if src.exists():
            try:
                raw = json.loads(src.read_text(encoding="utf-8"))
                self.gaps = list(raw.get("gaps", []))
                return
            except Exception:
                pass
        self.gaps = []

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps({"gaps": self.gaps[-100:]}, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def record_gap(self, workspace_id: str, question: str, language_code: str = "en-IN") -> dict[str, Any]:
        clean_q = question.strip()
        norm_q = re.sub(r"\s+", " ", clean_q.lower())
        for g in self.gaps:
            if g["workspace_id"] == workspace_id and re.sub(r"\s+", " ", g["question"].lower()) == norm_q:
                g["hits"] = int(g.get("hits", 1)) + 1
                g["last_seen"] = datetime.now(timezone.utc).isoformat()
                if g.get("status") == "SELF_HEALED":
                    g["status"] = "OPEN"
                self.save()
                return g
        entry = {
            "id": f"gap_{len(self.gaps) + 1:03d}",
            "workspace_id": workspace_id,
            "question": clean_q,
            "language_code": language_code,
            "status": "OPEN",
            "hits": 1,
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "healed_at": None,
        }
        self.gaps.append(entry)
        self.save()
        return entry

    def list_gaps(self, workspace_id: str | None = None) -> list[dict[str, Any]]:
        if not workspace_id:
            return list(reversed(self.gaps))
        return [g for g in reversed(self.gaps) if g["workspace_id"] == workspace_id]

    def mark_healed(self, gap_id: str, verdict: str, confidence: float) -> None:
        for g in self.gaps:
            if g["id"] == gap_id:
                g["status"] = "SELF_HEALED"
                g["healed_verdict"] = verdict
                g["healed_confidence"] = round(confidence, 4)
                g["healed_at"] = datetime.now(timezone.utc).isoformat()
                break
        self.save()


def acoustic_token_accuracy(expected_text: str, heard_text: str) -> float:
    """Compute normalized token overlap between intended spoken words and Saaras v4 heard transcript."""
    norm = lambda s: [t for t in re.findall(r"[a-z0-9]+", s.lower()) if len(t) >= 1]
    exp = norm(expected_text)
    hrd = set(norm(heard_text))
    if not exp:
        return 1.0
    hits = sum(1 for tok in exp if tok in hrd)
    return round(hits / len(exp), 4)


# ---------------------------------------------------------------------------
# Whisper / NeMo-ITN / Indic-NLP-inspired Symmetric Acoustic Standardization
# ---------------------------------------------------------------------------

_NUMBER_UNITS: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}

_NUMBER_TENS: dict[str, int] = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

_ORDINAL_UNITS: dict[str, int] = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "eleventh": 11,
    "twelfth": 12,
    "thirteenth": 13,
    "fourteenth": 14,
    "fifteenth": 15,
    "sixteenth": 16,
    "seventeenth": 17,
    "eighteenth": 18,
    "nineteenth": 19,
}

_ORDINAL_TENS: dict[str, int] = {
    "twentieth": 20,
    "thirtieth": 30,
    "fortieth": 40,
    "fiftieth": 50,
    "sixtieth": 60,
    "seventieth": 70,
    "eightieth": 80,
    "ninetieth": 90,
}

_NUMBER_SCALES: dict[str, int] = {
    "hundred": 100,
    "thousand": 1000,
    "million": 1_000_000,
}

# Common Devanagari / Tamil / Telugu code-switched words -> canonical Romanized form
# (Applied identically to BOTH expected and heard so native-script ASR is scored fairly.)
_INDIC_ROMAN_LEXICON: dict[str, str] = {
    # Hindi (Devanagari, nukta-stripped)
    "के": "ke",
    "बाद": "baad",
    "जरूरी": "zaroori",
    "है": "hai",
    "वरना": "warna",
    "रोक": "rok",
    "देगा": "dega",
    "लगाने": "lagane",
    "से": "se",
    "पहले": "pehle",
    "करो": "karo",
    "जल": "jal",
    "सकता": "sakta",
    "और": "aur",
    "नहीं": "nahi",
    "का": "ka",
    "की": "ki",
    "को": "ko",
    "में": "mein",
    "पर": "par",
    "लिए": "liye",
    # Marathi (Devanagari)
    "मध्ये": "madhe",
    "साठी": "sathi",
    "चालतात": "chaltat",
    "आणि": "ani",
    "लागते": "lagte",
    "आहे": "aahe",
    # Tamil
    "க்கு": "kku",
    "வேணும்": "venum",
    "வேண்டும்": "venum",
    # Telugu
    "లో": "lo",
    "తో": "tho",
    "వస్తుంది": "vasthundi",
}

# Lightweight fallback Unicode-to-Latin transliteration for unseen Indic tokens
_INDIC_CHAR_MAP: dict[str, str] = {
    # Devanagari vowels & matras
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ँ": "n", "्": "",
    # Devanagari consonants
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y",
    "र": "r", "ल": "l", "ळ": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}

_INDIC_SCRIPT_RE = re.compile(r"[\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]+")

# Symmetric compound canonicalization (applied identically to expected and heard)
_COMPOUND_CANON_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bquad\s+copters\b"), "quadcopters"),
    (re.compile(r"\bquad\s+copter\b"), "quadcopter"),
    (re.compile(r"\bhexa\s+copters\b"), "hexacopters"),
    (re.compile(r"\bhexa\s+copter\b"), "hexacopter"),
    (re.compile(r"\bdigital\s+sky\b"), "digitalsky"),
    (re.compile(r"\bspeedy\s+(?:bee|b)\b"), "speedybee"),
    (re.compile(r"\baero\s+vision\b"), "aerovision"),
    (re.compile(r"\bindia\s+code\b"), "indiacode"),
    (re.compile(r"\be\s+fir\b"), "efir"),
    (re.compile(r"\bb\s+tech\b"), "btech"),
    (re.compile(r"\bm\s+tech\b"), "mtech"),
    (re.compile(r"\be\s+stop\b"), "estop"),
    (re.compile(r"\bli\s+ion\b"), "liion"),
]


def _normalize_indic_digits_and_script(text: str) -> str:
    """Normalize Unicode NFC, strip Devanagari nukta, map Indic digits to ASCII, and fold common Indic words."""
    nfc = unicodedata.normalize("NFC", text)
    # Strip combining nukta (U+093C) after decomposing so ज़ == ज consistently
    decomposed = unicodedata.normalize("NFD", nfc).replace("\u093c", "")
    clean = unicodedata.normalize("NFC", decomposed)

    # Convert any non-ASCII decimal digits (Devanagari/Tamil/Telugu) to ASCII digits
    out_chars: list[str] = []
    for ch in clean:
        if ch.isdigit() and ord(ch) > 127:
            try:
                out_chars.append(str(unicodedata.digit(ch)))
                continue
            except ValueError:
                pass
        out_chars.append(ch)
    clean = "".join(out_chars)

    def _fold_indic(match: re.Match[str]) -> str:
        tok = match.group(0)
        if tok in _INDIC_ROMAN_LEXICON:
            return f" {_INDIC_ROMAN_LEXICON[tok]} "
        mapped = "".join(_INDIC_CHAR_MAP.get(c, c) for c in tok)
        return f" {mapped} "

    return _INDIC_SCRIPT_RE.sub(_fold_indic, clean)


def _fold_english_numbers(tokens: list[str]) -> list[str]:
    """Pure-Python Whisper-style EnglishNumberNormalizer over a token stream.

    Converts spoken cardinals, compound numbers, ordinals, and spoken decimals into digits:
    - 'three hundred and eighteen' -> '318'
    - 'sixty three' -> '63'
    - 'twenty one' -> '21'
    - 'seventh' / '7th' -> '7'
    - 'one point eight' -> '1.8'
    Preserves separate adjacent single digits ('one six' -> '1', '6') and conjunctions between
    independent ordinals ('third and fourth' -> '3', 'and', '4').
    """
    out: list[str] = []
    i = 0
    n = len(tokens)

    while i < n:
        tok = tokens[i]

        # Ordinal digit suffix: 1st, 2nd, 3rd, 4th, 7th -> 1, 2, 3, 4, 7
        ord_m = re.fullmatch(r"(\d+)(?:st|nd|rd|th)", tok)
        if ord_m:
            out.append(ord_m.group(1))
            i += 1
            continue

        # Standalone ordinal word (e.g. 'seventh', 'fourth', 'twentieth')
        if tok in _ORDINAL_UNITS:
            out.append(str(_ORDINAL_UNITS[tok]))
            i += 1
            continue
        if tok in _ORDINAL_TENS:
            out.append(str(_ORDINAL_TENS[tok]))
            i += 1
            continue

        # Start of a spoken cardinal sequence
        if tok in _NUMBER_UNITS or tok in _NUMBER_TENS or tok in _NUMBER_SCALES:
            total = 0
            current = 0
            last_kind = ""  # "unit", "ten", "scale"
            j = i
            ended_on_ordinal = False

            while j < n:
                w = tokens[j]
                if w in _NUMBER_UNITS:
                    val = _NUMBER_UNITS[w]
                    # Do not merge two consecutive small units (e.g. 'one six' stays '1', '6')
                    if last_kind == "unit":
                        break
                    # Do not merge a teen after a ten (e.g. 'twenty twelve')
                    if last_kind == "ten" and val >= 10:
                        break
                    current += val
                    last_kind = "unit"
                    j += 1
                elif w in _NUMBER_TENS:
                    if last_kind in ("unit", "ten"):
                        break
                    current += _NUMBER_TENS[w]
                    last_kind = "ten"
                    j += 1
                elif w in _ORDINAL_UNITS:
                    # e.g. 'twenty first' -> 21, 'one hundred and first' -> 101
                    val = _ORDINAL_UNITS[w]
                    if last_kind == "unit" or (last_kind == "ten" and val >= 10):
                        break
                    current += val
                    j += 1
                    ended_on_ordinal = True
                    break
                elif w in _ORDINAL_TENS:
                    if last_kind in ("unit", "ten"):
                        break
                    current += _ORDINAL_TENS[w]
                    j += 1
                    ended_on_ordinal = True
                    break
                elif w in _NUMBER_SCALES:
                    scale = _NUMBER_SCALES[w]
                    if current == 0:
                        current = 1
                    if scale == 100:
                        current *= 100
                    else:
                        total += current * scale
                        current = 0
                    last_kind = "scale"
                    j += 1
                elif w == "and":
                    # Only consume 'and' after a scale ('three hundred and eighteen'),
                    # never between independent numbers ('third and fourth' or 'one and two').
                    if last_kind == "scale" and (j + 1) < n and (
                        tokens[j + 1] in _NUMBER_UNITS
                        or tokens[j + 1] in _NUMBER_TENS
                        or tokens[j + 1] in _ORDINAL_UNITS
                        or tokens[j + 1] in _ORDINAL_TENS
                    ):
                        j += 1
                        continue
                    break
                else:
                    break

            out.append(str(total + current))
            i = j
            if ended_on_ordinal:
                continue
            continue

        out.append(tok)
        i += 1

    # Collapse spoken decimals: ['1', 'point', '8'] -> ['1.8']
    merged: list[str] = []
    k = 0
    while k < len(out):
        if (
            k + 2 < len(out)
            and out[k].isdigit()
            and out[k + 1] == "point"
            and out[k + 2].isdigit()
        ):
            frac_parts = [out[k + 2]]
            m = k + 3
            while m < len(out) and len(out[m]) == 1 and out[m].isdigit():
                frac_parts.append(out[m])
                m += 1
            merged.append(f"{out[k]}.{''.join(frac_parts)}")
            k = m
            continue
        merged.append(out[k])
        k += 1

    return merged


_UNICODE_TOKEN_RE = re.compile(r"\d+\.\d+|[a-z0-9]+|[\u0900-\u0D7F]+")


def standardize_for_acoustic_eval(text: str) -> list[str]:
    """Unicode-aware, polarity/comparator/currency-preserving acoustic standardization (EVAL-01).

    Applied symmetrically to expected & heard across all conditions (A/B/C/D):
    - Preserves ALL Indian scripts (Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu,
      Kannada, Malayalam) so non-Latin tokens NEVER collapse into empty arrays.
    - Preserves polarity ('-12 volts' -> 'minus 12 volt' != '12 volt').
    - Preserves comparators ('>=' -> 'gte', '<=' -> 'lte', '>' -> 'gt', '<' -> 'lt', '!=' -> 'neq').
    - Preserves currency ('₹500' -> 'rupees 500' != '500', '$50' -> 'dollars 50').
    - Folds spoken English cardinals/ordinals/decimals <-> digits, '%' <-> 'percent',
      spaced acronyms <-> collapsed, and standard SI/Indian measure units.
    """
    s = _normalize_indic_digits_and_script(text)

    # 1. Preserve comparators & negative polarity BEFORE stripping punctuation!
    s = re.sub(r"(?:>=|≥)", " gte ", s)
    s = re.sub(r"(?:<=|≤)", " lte ", s)
    s = re.sub(r"(?:!=|≠)", " neq ", s)
    s = s.replace(">", " gt ").replace("<", " lt ")
    # Negative sign on numbers (ASCII '-' or Unicode minus '−' U+2212) when not preceded by alphanumeric
    s = re.sub(r"(?<![A-Za-z0-9])[-−]\s*(\d+(?:\.\d+)?)", r" minus \1", s)

    # 2. Preserve currency markers explicitly so '₹500' != '500'
    s = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Ll]\b", r"\1 lakh rupees", s)
    s = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Cc][Rr]\b", r"\1 crore rupees", s)
    s = re.sub(r"₹\s*(\d[\d,]*(?:\.\d+)?)", lambda m: f" rupees {m.group(1).replace(',', '')} ", s)
    s = re.sub(r"\b(?:rs\.?|inr)\s*(\d[\d,]*(?:\.\d+)?)", lambda m: f" rupees {m.group(1).replace(',', '')} ", s, flags=re.I)
    s = re.sub(r"\$\s*(\d[\d,]*(?:\.\d+)?)", lambda m: f" dollars {m.group(1).replace(',', '')} ", s)
    s = s.replace("₹", " rupees ")
    # Normalize commas inside numbers ('50,000' -> '50000')
    s = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", s)

    # 3. Collapse spaced uppercase acronyms BEFORE lowercasing so 'a B S A' -> 'a BSA'
    s = re.sub(r"\be\s+F\s+I\s+R\b", "EFIR", s)
    s = re.sub(
        r"(?<![A-Za-z0-9])([A-Z](?:\s+[A-Z]){1,6})(?![A-Za-z0-9])",
        lambda m: m.group(1).replace(" ", ""),
        s,
    )

    # 4. Expand '%' and '§' symmetrically
    s = re.sub(r"§\s*(\d+(?:\.\d+)*)", r" section \1 ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"\1 percent", s)
    s = s.replace("%", " percent ")

    # 5. Lowercase and normalize remaining hyphens
    s = s.lower()
    s = re.sub(r"\bnegative\s+(\d+(?:\.\d+)?)", r"minus \1", s)
    s = re.sub(r"\bgreater\s+than\s+or\s+equal\s+to\b", "gte", s)
    s = re.sub(r"\bless\s+than\s+or\s+equal\s+to\b", "lte", s)
    s = re.sub(r"\bat\s+least\b", "gte", s)
    s = re.sub(r"\bup\s+to\b", "lte", s)
    s = re.sub(r"\bgreater\s+than\b", "gt", s)
    s = re.sub(r"\bless\s+than\b", "lt", s)
    s = re.sub(r"(?<=[a-z])-(?=\d)", "", s)
    s = s.replace("-", " ").replace("−", " ")

    # 6. Collapse remaining all-lowercase spaced acronyms (excluding leading 'a'/'i')
    s = re.sub(
        r"(?<![a-z0-9])([b-hj-z](?:\s+[a-z]){1,6})(?![a-z0-9])",
        lambda m: m.group(1).replace(" ", ""),
        s,
    )

    # 7. Unicode-aware tokenization (keeps ALL Indic scripts + decimals + Latin/digits)
    raw_tokens = _UNICODE_TOKEN_RE.findall(s)

    # 8. Whisper-style spoken number -> digit conversion
    num_tokens = _fold_english_numbers(raw_tokens)

    # 9. Canonicalize measures/units & known split compounds
    joined = " ".join(num_tokens)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:kilograms?|kgs?)\b", r"\1 kg", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:milligrams?|mgs?)\b", r"\1 mg", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:grams?|gms?|g)\b", r"\1 g", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:litres?|liters?|l)\b", r"\1 litre", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:volts?|v)\b", r"\1 volt", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:kilometres?|kilometers?|km)\b", r"\1 km", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:feet|foot|ft)\b", r"\1 feet", joined)
    joined = re.sub(r"\b([1-9]\d?)\s+s\b", r"\1s", joined)
    # Normalize currency order: '500 rupees' == 'rupees 500' -> 'rupees 500'
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s+rupees\b", r"rupees \1", joined)
    joined = re.sub(r"\b(\d+(?:\.\d+)?)\s+dollars\b", r"dollars \1", joined)

    for pat, repl in _COMPOUND_CANON_PATTERNS:
        joined = pat.sub(repl, joined)

    return _UNICODE_TOKEN_RE.findall(joined)


def _edit_distance(seq_a: list[str] | str, seq_b: list[str] | str) -> int:
    n, m = len(seq_a), len(seq_b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    curr = [0] * (m + 1)
    for i in range(1, n + 1):
        curr[0] = i
        a_i = seq_a[i - 1]
        for j in range(1, m + 1):
            cost = 0 if a_i == seq_b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[m]


def unicode_wer(reference: str, hypothesis: str) -> float:
    """Exact Unicode-aware Levenshtein Word Error Rate over standardized tokens."""
    ref_t = standardize_for_acoustic_eval(reference)
    hyp_t = standardize_for_acoustic_eval(hypothesis)
    if not ref_t:
        return 0.0 if not hyp_t else 1.0
    return round(_edit_distance(ref_t, hyp_t) / len(ref_t), 4)


def unicode_cer(reference: str, hypothesis: str) -> float:
    """Exact Unicode-aware Levenshtein Character Error Rate (whitespace-normalized)."""
    ref_c = " ".join(standardize_for_acoustic_eval(reference))
    hyp_c = " ".join(standardize_for_acoustic_eval(hypothesis))
    if not ref_c:
        return 0.0 if not hyp_c else 1.0
    return round(_edit_distance(ref_c, hyp_c) / len(ref_c), 4)


def critical_fact_preservation(reference: str, hypothesis: str) -> dict[str, float | None]:
    """Regulatory safety sub-metrics: numbers+polarity, comparators, units/currency, legal sections."""
    ref_t = standardize_for_acoustic_eval(reference)
    hyp_t = standardize_for_acoustic_eval(hypothesis)
    ref_s = " ".join(ref_t)
    hyp_s = " ".join(hyp_t)

    def _recall(items_ref: list[str], items_hyp: list[str]) -> float | None:
        if not items_ref:
            return None
        hits = sum((Counter(items_ref) & Counter(items_hyp)).values())
        return round(hits / len(items_ref), 4)

    # 1. Signed numbers (keeps 'minus 12' distinct from '12')
    num_pat = re.compile(r"(?:minus\s+)?\d+(?:\.\d+)?")
    nums_ref = [m.group(0) for m in num_pat.finditer(ref_s)]
    nums_hyp = [m.group(0) for m in num_pat.finditer(hyp_s)]

    # 2. Comparators & polarity
    comp_set = {"gt", "lt", "gte", "lte", "neq", "minus"}
    comp_ref = [t for t in ref_t if t in comp_set]
    comp_hyp = [t for t in hyp_t if t in comp_set]

    # 3. Units & currency
    unit_set = {"rupees", "dollars", "lakh", "crore", "volt", "kg", "mg", "g", "litre", "percent", "km", "feet"}
    unit_ref = [t for t in ref_t if t in unit_set]
    unit_hyp = [t for t in hyp_t if t in unit_set]

    # 4. Regulatory sections/orders/rules/articles
    sec_pat = re.compile(r"\b(?:section|order|rule|article|clause|chapter|schedule|part|semester)\s+\d+(?:\.\d+)?")
    sec_ref = [m.group(0) for m in sec_pat.finditer(ref_s)]
    sec_hyp = [m.group(0) for m in sec_pat.finditer(hyp_s)]

    return {
        "numerical_accuracy": _recall(nums_ref, nums_hyp),
        "comparator_polarity_accuracy": _recall(comp_ref, comp_hyp),
        "unit_currency_accuracy": _recall(unit_ref, unit_hyp),
        "regulatory_section_accuracy": _recall(sec_ref, sec_hyp),
    }


def acoustic_standardized_accuracy(expected_text: str, heard_text: str) -> float:
    """Zero-bias Unicode-aware standardized acoustic accuracy (EVAL-01).

    Applies standardize_for_acoustic_eval() symmetrically to expected_text and heard_text
    and computes exact precision/recall-aware F1 (penalizing both missing required tokens
    AND hallucinated polarity/currency/comparator insertions like '-12' vs '12' or '₹500' vs '500').
    """
    exp = standardize_for_acoustic_eval(expected_text)
    hrd = standardize_for_acoustic_eval(heard_text)
    if not exp:
        return 1.0 if not hrd else 0.0
    if not hrd:
        return 0.0
    exp_counts = Counter(exp)
    hrd_counts = Counter(hrd)
    hits = sum((exp_counts & hrd_counts).values())
    # Exact check: if expected and heard differ ONLY on critical polarity/comparator/currency tags,
    # precision penalty guarantees score < 1.0 (e.g., '12 volts' vs '-12 volts' or '500' vs '₹500').
    crit = {"minus", "gt", "lt", "gte", "lte", "neq", "rupees", "dollars"}
    exp_crit = Counter(t for t in exp if t in crit)
    hrd_crit = Counter(t for t in hrd if t in crit)
    if exp_crit != hrd_crit:
        denom = max(len(exp), len(hrd))
        return round(min(hits / denom, 0.9), 4)
    return round(hits / len(exp), 4)


# Code-mix transliteration equivalences (Devanagari <-> Latin loanwords & numerals)
_CODEMIX_TOKEN_MAP: dict[str, str] = {
    "ड्रोन": "drone",
    "क्लब": "club",
    "क्लबमध्ये": "club मध्ये",
    "विहंग": "vihang",
    "अविन्या": "avinya",
    "टेसेरॅक्ट": "tesseract",
    "सॉफ्टवेअर": "software",
    "हार्डवेअर": "hardware",
    "आईपीसी": "ipc",
    "बीएनएस": "bns",
    "बीएनएसएस": "bnss",
    "बीएसए": "bsa",
    "सेक्शन": "section",
    "एफआईआर": "fir",
    "दोन": "2",
    "दो": "2",
    "एक": "1",
    "तीन": "3",
    "चार": "4",
    "पांच": "5",
    "पाच": "5",
}


def _normalize_codemix_for_wer(text: str) -> str:
    cleaned = (text or "").replace("-", " ").replace("–", " ")
    cleaned = re.sub(r"[।,.!?;:\"'()\[\]]+", " ", cleaned)
    tokens: list[str] = []
    for tok in cleaned.lower().split():
        mapped = _CODEMIX_TOKEN_MAP.get(tok, tok)
        tokens.extend(mapped.split())
    return " ".join(tokens)


def codemix_normalized_wer(reference: str, hypothesis: str) -> float:
    """Compute WER after normalizing common Indic-English code-mix loanwords, hyphens & digits."""
    return unicode_wer(_normalize_codemix_for_wer(reference), _normalize_codemix_for_wer(hypothesis))
