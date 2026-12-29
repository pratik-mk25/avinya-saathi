"""11-Language Tongue-Twister Phonetic-Rhythm Cleaner & Closed-Loop Acoustic RSI Engine.

Detects high phonetic-stress zones across Latin and all 9 Indic Unicode script blocks
(Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam):
  1. Dense alliteration runs (3+ tokens sharing the same initial consonant / Indic akshara base)
  2. High Indic retroflex, geminate, and medial conjunct cluster density in breathless clauses
  3. Zero-corruption guarantee for normal short prose, numbers, comparators, and ALL-CAPS acronyms

Provides closed-loop acoustic RSI verification (`run_single_tongue_twister_rsi`) comparing
raw vs. prosodically paced TTS synthesized via Sarvam's latest TTS model and transcribed back
through Saaras v4 STT (`mode="transcribe"`), scored with EVAL-01 `unicode_wer` & `unicode_cer`.
"""

from __future__ import annotations

import base64
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from avinya.config import settings
from avinya.rsi import unicode_cer, unicode_wer


# Performance tags used by expressive TTS — must never be altered or counted as phonetic words
_PERF_TAG_RE = re.compile(r"^(?:</?[a-z]+>|\[[A-Z_]+\])$")

# Clause-ending punctuation across Latin & Indic scripts
_CLAUSE_END_PUNCT_RE = re.compile(r"[,.;:!?।॥—–]+$")
_STRIP_PUNCT = ".,;:!?\"'()[]{}<>।॥—–-…/\\"

# Virama / halant / pulli / chandrakkala across all 9 Indic scripts + Gurmukhi addak geminator
_INDIC_VIRAMAS: frozenset[str] = frozenset(
    {
        "\u094D",  # Devanagari
        "\u09CD",  # Bengali
        "\u0A4D",  # Gurmukhi halant
        "\u0ACD",  # Gujarati
        "\u0B4D",  # Odia
        "\u0BCD",  # Tamil pulli
        "\u0C4D",  # Telugu
        "\u0CCD",  # Kannada
        "\u0D4D",  # Malayalam
    }
)
_GURMUKHI_ADDAK = "\u0A71"

# Nukta characters across Indic scripts (stripped when extracting akshara onset base)
_INDIC_NUKTAS: frozenset[str] = frozenset({"\u093C", "\u09BC", "\u0A3C", "\u0ABC", "\u0B3C"})

# Retroflex & hard-flap/trill consonants across all 9 Indic Unicode blocks
_INDIC_RETROFLEX_CHARS: frozenset[str] = frozenset(
    {
        # Devanagari (Hindi, Marathi): ट ठ ड ढ ण ष ळ ड़ ढ़
        "\u091F", "\u0920", "\u0921", "\u0922", "\u0923", "\u0937", "\u0933", "\u095C", "\u095D",
        # Bengali: ট ঠ ড ঢ ণ ষ ড় ঢ়
        "\u099F", "\u09A0", "\u09A1", "\u09A2", "\u09A3", "\u09B7", "\u09DC", "\u09DD",
        # Gurmukhi (Punjabi): ਟ ਠ ਡ ਢ ਣ ਲ਼ ੜ
        "\u0A1F", "\u0A20", "\u0A21", "\u0A22", "\u0A23", "\u0A33", "\u0A5C",
        # Gujarati: ટ ઠ ડ ઢ ણ ષ ળ
        "\u0A9F", "\u0AA0", "\u0AA1", "\u0AA2", "\u0AA3", "\u0AB7", "\u0AB3",
        # Odia: ଟ ଠ ଡ ଢ ଣ ଷ ଳ ଡ଼ ଢ଼
        "\u0B1F", "\u0B20", "\u0B21", "\u0B22", "\u0B23", "\u0B37", "\u0B33", "\u0B5C", "\u0B5D",
        # Tamil: ட ண ற ள ழ ஷ
        "\u0B9F", "\u0BA3", "\u0BB1", "\u0BB3", "\u0BB4", "\u0BB7",
        # Telugu: ట ఠ డ ఢ ణ ఱ ళ ష
        "\u0C1F", "\u0C20", "\u0C21", "\u0C22", "\u0C23", "\u0C31", "\u0C33", "\u0C37",
        # Kannada: ಟ ಠ ಡ ಢ ಣ ಱ ಳ ಷ
        "\u0C9F", "\u0CA0", "\u0CA1", "\u0CA2", "\u0CA3", "\u0CB1", "\u0CB3", "\u0CB7",
        # Malayalam: ട ഠ ഡ ഢ ണ റ ള ഴ ഷ
        "\u0D1F", "\u0D20", "\u0D21", "\u0D22", "\u0D23", "\u0D31", "\u0D33", "\u0D34", "\u0D37",
    }
)

# High-articulation tongue-twister retroflexes: ழ/ഴ approximants, ळ/ள/ళ/ಳ/ള/ଳ/ਲ਼ retroflex laterals, ड़/ढ़/ড়/ঢ়/ੜ/ଡ଼ flaps
_HARD_RETROFLEX_CHARS: frozenset[str] = frozenset(
    {
        "\u0933", "\u095C", "\u095D",  # Devanagari ळ, ड़, ढ़
        "\u09DC", "\u09DD",            # Bengali ড়, ঢ়
        "\u0A33", "\u0A5C",            # Gurmukhi ਲ਼, ੜ
        "\u0AB3",                      # Gujarati ળ
        "\u0B33", "\u0B5C", "\u0B5D",  # Odia ଳ, ଡ଼, ଢ଼
        "\u0BB3", "\u0BB4",            # Tamil ள, ழ
        "\u0C33",                      # Telugu ళ
        "\u0CB3",                      # Kannada ಳ
        "\u0D33", "\u0D34",            # Malayalam ള, ഴ
    }
)
_FLAP_BASES_BEFORE_NUKTA: frozenset[str] = frozenset(
    {"\u0921", "\u0922", "\u09A1", "\u09A2", "\u0B21", "\u0B22"}
)

# Common English consonant cluster patterns that raise articulation stress
_EN_CLUSTER_RE = re.compile(
    r"(?:sh|sl|str|spl|scr|shr|thr|sp|st|sk|sm|sn|sw|pr|pl|br|bl|tr|dr|cr|cl|gr|gl|fr|fl|ckl|sks|sts|tt|pp|bb|ss)",
    flags=re.I,
)

# Natural SOV postpositions (Hindi/Marathi/Punjabi/Gujarati/Bengali/Odia) where a breath comma AFTER sounds native
_POSTPOSITION_BREAK_AFTER: frozenset[str] = frozenset(
    {
        # Hindi / Marathi
        "ने", "को", "में", "से", "पर", "तक", "लिए", "कर", "करून", "पासून", "मध्ये", "वर", "साठी",
        # Punjabi (Gurmukhi)
        "ਨੇ", "ਨੂੰ", "ਵਿੱਚ", "ਨਾਲ", "ਤੋਂ", "ਉੱਤੇ", "ਲਈ",
        # Gujarati
        "ને", "માં", "થી", "પર", "માટે",
        # Bengali
        "কে", "তে", "থেকে", "দিয়ে", "কাছে", "খায়", "খেয়ে",
        # Odia
        "କୁ", "ରୁ", "ରେ", "ଉପରେ", "ତଳେ", "ବସି", "ଖାଇ",
    }
)

# English conjunctions / subordinators where a breath comma BEFORE sounds natural
_EN_BREAK_BEFORE: frozenset[str] = frozenset(
    {"while", "and", "but", "when", "where", "before", "after", "because", "until"}
)

# Short bridge words that may appear between two matching-onset words without breaking an alliterative span
_BRIDGE_WORDS: frozenset[str] = frozenset(
    {
        "a", "an", "of", "by", "in", "on", "to", "at", "the", "and", "or", "for", "with", "while",
        "के", "की", "को", "ने", "में", "से", "का", "पर", "है", "हैं",
        "दे", "दी", "ने", "नूं", "ਦੇ", "ਦੀ", "ਨੇ", "ਨੂੰ", "ਨਾਲ", "ਵਿੱਚ", "ਹੋ",
        "मी", "ते", "तो", "मा", "पर", "ને", "ના", "ની", "નુ", "પર",
        "का", "की", "के", "ও", "এ", "ର", "କୁ", "ଓ",
    }
)


def _is_indic_char(ch: str) -> bool:
    code = ord(ch)
    return 0x0900 <= code <= 0x0D7F


def _is_indic_letter(ch: str) -> bool:
    return _is_indic_char(ch) and unicodedata.category(ch) == "Lo"


def _strip_edge_punct(tok: str) -> str:
    return tok.strip(_STRIP_PUNCT)


def _is_protected_token(core: str) -> bool:
    """Return True for numbers, comparators, alphanumerics like 5V/F405, or ALL-CAPS acronyms."""
    if not core:
        return True
    if _PERF_TAG_RE.match(core):
        return True
    if any(ch.isdigit() for ch in core):
        return True
    if any(ch in "≥≤<>±₹$%§=" for ch in core):
        return True
    # Protect ALL-CAPS Latin acronyms (length >= 2, e.g., IITM, ATKT, SGBAU, BNS, CGPA)
    ascii_letters = [c for c in core if c.isascii() and c.isalpha()]
    if len(ascii_letters) >= 2 and all(c.isupper() for c in ascii_letters) and not any(_is_indic_char(c) for c in core):
        return True
    return False


def _extract_onset(token: str) -> str | None:
    """Extract canonical initial phonetic onset (Latin consonant/family or Indic akshara base)."""
    core = _strip_edge_punct(unicodedata.normalize("NFC", token))
    if _is_protected_token(core):
        return None

    # Indic script onset: first Indic base letter (category Lo), stripping nukta via NFD
    if any(_is_indic_char(ch) for ch in core):
        nfd = unicodedata.normalize("NFD", core)
        for ch in nfd:
            if ch in _INDIC_NUKTAS:
                continue
            if _is_indic_letter(ch):
                return f"ind:{ch}"
        return None

    # Latin script onset
    low = re.sub(r"[^a-z]", "", core.lower())
    if not low:
        return None
    if low.startswith("sh"):
        return "lat:s"  # Group sibilants sh/s together for sibilant-alternation detection
    if low.startswith("ch"):
        return "lat:ch"
    if low.startswith("th"):
        return "lat:th"
    if low.startswith("ph"):
        return "lat:f"
    if low.startswith("kn"):
        return "lat:n"
    if low.startswith("wr"):
        return "lat:r"
    if low.startswith("qu"):
        return "lat:k"
    if low.startswith("c") and len(low) > 1 and low[1] in "eiy":
        return "lat:s"
    if low.startswith("c"):
        return "lat:k"
    return f"lat:{low[0]}"


def _analyze_indic_token(core: str) -> dict[str, int]:
    """Count retroflex consonants, hard retroflexes, medial conjunct viramas, and geminates."""
    nfc = unicodedata.normalize("NFC", core)
    chars = list(nfc)
    retroflex = 0
    hard_retroflex = 0
    medial_virama = 0
    geminate = 0

    for i, ch in enumerate(chars):
        if ch in _INDIC_RETROFLEX_CHARS:
            retroflex += 1
            if ch in _HARD_RETROFLEX_CHARS:
                hard_retroflex += 1
            elif ch in _FLAP_BASES_BEFORE_NUKTA and i + 1 < len(chars) and chars[i + 1] in _INDIC_NUKTAS:
                hard_retroflex += 1
        elif ch == _GURMUKHI_ADDAK:
            geminate += 1
            medial_virama += 1
        elif ch in _INDIC_VIRAMAS:
            # Exclude word-final virama/pulli (very common in ordinary Tamil/Malayalam words)
            has_following_letter = any(_is_indic_letter(c) for c in chars[i + 1 : i + 3])
            if has_following_letter:
                medial_virama += 1
                # Geminate check: preceding base consonant equals following base consonant
                prev_base = chars[i - 1] if i > 0 and _is_indic_letter(chars[i - 1]) else None
                next_base = next((c for c in chars[i + 1 : i + 3] if _is_indic_letter(c)), None)
                if prev_base and next_base and prev_base == next_base:
                    geminate += 1
    return {
        "retroflex": retroflex,
        "hard_retroflex": hard_retroflex,
        "medial_virama": medial_virama,
        "geminate": geminate,
    }


def _split_clauses(tokens: list[str]) -> list[tuple[int, int]]:
    """Return inclusive-exclusive (start, end) index spans for punctuation-delimited clauses."""
    clauses: list[tuple[int, int]] = []
    start = 0
    for idx, tok in enumerate(tokens):
        if _CLAUSE_END_PUNCT_RE.search(tok):
            clauses.append((start, idx + 1))
            start = idx + 1
    if start < len(tokens):
        clauses.append((start, len(tokens)))
    return clauses


def _is_short_bridge(token: str) -> bool:
    core = _strip_edge_punct(unicodedata.normalize("NFC", token)).lower()
    if core in _BRIDGE_WORDS:
        return True
    # Also allow 1-2 char Indic postpositions as single-token bridges
    if any(_is_indic_char(c) for c in core):
        letters = [c for c in core if _is_indic_letter(c)]
        if len(letters) <= 1 and len(core) <= 3:
            return True
    return False


def _longest_alliteration_run(tokens: list[str], onsets: list[str | None]) -> tuple[int, str | None]:
    """Find longest alliteration run (allowing 1 short bridge word bounded by the same onset)."""
    best_count = 0
    best_onset: str | None = None
    n = len(onsets)
    i = 0
    while i < n:
        onset = onsets[i]
        if onset is None:
            i += 1
            continue
        count = 1
        j = i + 1
        while j < n:
            if onsets[j] == onset:
                count += 1
                j += 1
            elif (
                j + 1 < n
                and onsets[j + 1] == onset
                and _is_short_bridge(tokens[j])
            ):
                count += 1
                j += 2
            else:
                break
        if count > best_count:
            best_count = count
            best_onset = onset
        i = max(i + 1, j)
    return best_count, best_onset


def _insert_clause_pauses(
    clause_tokens: list[str],
    clause_onsets: list[str | None],
    is_indic: bool,
    alliterative: bool,
) -> tuple[list[str], int]:
    """Insert gentle prosodic breath commas (', ') inside a single breathless high-stress clause."""
    n = len(clause_tokens)
    if n < 6:
        return clause_tokens, 0

    out = list(clause_tokens)
    inserted = 0

    # For moderately short breathless clauses (6-7 words), insert a single clean mid-clause pause
    if n <= 7:
        break_idx = n // 2 - 1  # comma after index break_idx (leaves >=3 words before and >=3 after)
        # Prefer breaking right after a postposition or right before an English conjunction near midpoint
        for cand in (break_idx, break_idx + 1, break_idx - 1):
            if 1 <= cand <= n - 3:
                core = _strip_edge_punct(out[cand])
                next_core = _strip_edge_punct(out[cand + 1]).lower()
                if core in _POSTPOSITION_BREAK_AFTER or next_core in _EN_BREAK_BEFORE:
                    break_idx = cand
                    break
        if not _CLAUSE_END_PUNCT_RE.search(out[break_idx]) and not _PERF_TAG_RE.match(out[break_idx]):
            out[break_idx] = out[break_idx] + ","
            inserted = 1
        return out, inserted

    # Longer clauses (>= 8 words): insert gentle pauses every 3-4 words (or 4 for pure cluster pacing)
    target_step = 3 if alliterative else 4
    since_break = 0
    idx = 0
    while idx < n - 2:  # Never leave a 1-word orphan tail after a comma
        tok = out[idx]
        core = _strip_edge_punct(tok)
        if not _PERF_TAG_RE.match(tok):
            since_break += 1

        remaining = n - 1 - idx
        if remaining < 2:
            break

        next_core = _strip_edge_punct(out[idx + 1]).lower()
        should_break = False

        # Natural syntactic/prosodic pause BEFORE English conjunction after >= 3 words
        if not is_indic and since_break >= 3 and next_core in _EN_BREAK_BEFORE and remaining >= 3:
            should_break = True
        # Lookahead: in English, if a conjunction is 1 word ahead and we are at 3-4 words, wait for it
        elif (
            not is_indic
            and since_break in (3, 4)
            and idx + 2 < n
            and _strip_edge_punct(out[idx + 2]).lower() in _EN_BREAK_BEFORE
            and (n - 1 - (idx + 1)) >= 3
        ):
            should_break = False
        # Natural SOV pause AFTER postposition when 3-5 words have elapsed
        elif is_indic and since_break >= 3 and core in _POSTPOSITION_BREAK_AFTER and remaining >= 2:
            should_break = True
        # Lookahead: if we are at 3-4 words and the NEXT token is a postposition, wait 1 word!
        elif (
            is_indic
            and since_break in (3, 4)
            and idx + 2 < n
            and _strip_edge_punct(out[idx + 1]) in _POSTPOSITION_BREAK_AFTER
            and (n - 1 - (idx + 1)) >= 2
        ):
            should_break = False
        # Standard rhythmic breath every 4 words (or 3 for very dense alliteration if >= 3 remain)
        elif since_break >= 4 and remaining >= 2:
            should_break = True
        elif alliterative and since_break >= 3 and remaining >= 3 and not is_indic:
            # In English alliteration, prefer breaking when 3+ consecutive same-onset tokens just passed
            window = clause_onsets[max(0, idx - 2) : idx + 1]
            if window[0] is not None and all(w == window[0] for w in window):
                should_break = True

        if should_break and not _CLAUSE_END_PUNCT_RE.search(out[idx]) and not _PERF_TAG_RE.match(out[idx]):
            out[idx] = out[idx] + ","
            inserted += 1
            since_break = 0
        idx += 1

    return out, inserted


def clean_phonetic_rhythm(text: str, language_code: str = "en-IN") -> dict[str, Any]:
    """Analyze phonetic stress and insert gentle prosodic breath pauses for all 11 Sarvam languages.

    Returns:
        {
            "cleaned_text": str,
            "interventions": list[str],
            "stress_score": float,            # 0.0 .. 1.0
            "recommended_pace": float,        # 0.88 .. 0.96
            "recommended_temperature": float, # 0.35 .. 0.45
        }
    """
    raw = text or ""
    tokens = raw.split()
    lexical_tokens = [t for t in tokens if _strip_edge_punct(t) and not _PERF_TAG_RE.match(t)]

    # Fast zero-corruption guard for short text (< 5 lexical words)
    if len(lexical_tokens) < 5:
        return {
            "cleaned_text": raw,
            "interventions": [],
            "stress_score": 0.0,
            "recommended_pace": 0.96,
            "recommended_temperature": 0.45,
        }

    onsets = [_extract_onset(t) for t in tokens]
    clauses = _split_clauses(tokens)

    # Track clause-level phonetic stress signals
    max_allit_score = 0.0
    max_cluster_score = 0.0
    max_breathless_words = 0
    has_allit_trigger = False
    has_indic_cluster_trigger = False
    has_en_sibilant_trigger = False
    any_indic = any(any(_is_indic_char(c) for c in t) for t in lexical_tokens)

    clause_meta: list[dict[str, Any]] = []
    for start, end in clauses:
        c_tokens = tokens[start:end]
        c_onsets = onsets[start:end]
        c_lex_indices = [i for i, t in enumerate(c_tokens) if _strip_edge_punct(t) and not _PERF_TAG_RE.match(t)]
        c_len = len(c_lex_indices)
        max_breathless_words = max(max_breathless_words, c_len)

        # 1. Alliteration run + dominant onset concentration
        run_len, _ = _longest_alliteration_run(c_tokens, c_onsets)
        valid_onsets = [o for o in c_onsets if o is not None]
        dom_count = Counter(valid_onsets).most_common(1)[0][1] if valid_onsets else 0
        dom_ratio = dom_count / max(1, c_len)

        run_score = 0.0
        if run_len >= 6:
            run_score = 0.95
        elif run_len == 5:
            run_score = 0.84
        elif run_len == 4:
            run_score = 0.72
        elif run_len == 3:
            run_score = 0.60 if dom_ratio >= 0.50 else 0.44

        dom_score = 0.0
        if c_len >= 6 and dom_count >= 4 and dom_ratio >= 0.48:
            dom_score = min(1.0, 0.42 + (dom_ratio - 0.35) * 1.45)

        c_allit = max(run_score, dom_score)
        if run_score >= 0.60 and dom_score >= 0.50:
            c_allit = min(1.0, c_allit + 0.08)

        # 2. Indic retroflex / geminate / medial conjunct cluster density
        c_indic_words = 0
        retro_words = 0
        gem_words = 0
        conj_words = 0
        total_retro = 0
        total_hard_retro = 0
        total_gem = 0
        total_conj = 0

        # English sibilant / cluster counters
        c_en_words = 0
        en_cluster_words = 0
        en_sibilant_words = 0
        en_sh_words = 0

        for idx in c_lex_indices:
            core = _strip_edge_punct(c_tokens[idx])
            if _is_protected_token(core):
                continue
            if any(_is_indic_char(c) for c in core):
                c_indic_words += 1
                stats = _analyze_indic_token(core)
                if stats["retroflex"] > 0:
                    retro_words += 1
                    total_retro += stats["retroflex"]
                total_hard_retro += stats["hard_retroflex"]
                if stats["geminate"] > 0:
                    gem_words += 1
                    total_gem += stats["geminate"]
                if stats["medial_virama"] > 0:
                    conj_words += 1
                    total_conj += stats["medial_virama"]
            elif any(c.isascii() and c.isalpha() for c in core):
                c_en_words += 1
                low = core.lower()
                if _EN_CLUSTER_RE.search(low):
                    en_cluster_words += 1
                if "sh" in low:
                    en_sh_words += 1
                    en_sibilant_words += 1
                elif low.startswith("s") or "ss" in low:
                    en_sibilant_words += 1

        c_cluster = 0.0
        c_indic_heavy = False
        c_en_sib_heavy = False
        if c_indic_words >= 5 and c_len >= 6:
            retro_ratio = retro_words / c_indic_words
            hard_retro_per_word = total_hard_retro / c_indic_words
            gem_ratio = gem_words / c_indic_words
            conj_ratio = conj_words / c_indic_words
            conj_per_word = total_conj / c_indic_words

            # Calibrated so ordinary Dravidian morphology (case suffixes -க்கு / -ங்கள் / normal geminates)
            # stays well below 0.35 while true tongue-twister retroflex/geminate overload triggers cleanly.
            indic_density = (
                0.45 * min(1.0, hard_retro_per_word * 1.45)
                + 0.40 * max(0.0, min(1.0, (gem_ratio - 0.35) * 2.2))
                + 0.15 * max(0.0, min(1.0, (conj_per_word - 0.65) * 0.9))
            )
            if (
                (hard_retro_per_word >= 0.45 and total_hard_retro >= 4)
                or (gem_ratio >= 0.65 and total_gem >= 5)
                or (c_allit >= 0.70 and (hard_retro_per_word >= 0.25 or gem_ratio >= 0.30))
            ):
                indic_density = max(indic_density, 0.74)
                c_indic_heavy = True
            elif indic_density >= 0.62:
                c_indic_heavy = True
            c_cluster = max(c_cluster, min(1.0, indic_density))

        if c_en_words >= 6 and c_len >= 6:
            sib_ratio = en_sibilant_words / c_en_words
            cl_ratio = en_cluster_words / c_en_words
            if en_sh_words >= 2 and sib_ratio >= 0.45:
                c_cluster = max(c_cluster, min(1.0, 0.55 + sib_ratio * 0.4))
                c_en_sib_heavy = True
            elif cl_ratio >= 0.55 and c_allit >= 0.50:
                c_cluster = max(c_cluster, min(1.0, cl_ratio * 0.85))

        max_allit_score = max(max_allit_score, c_allit)
        max_cluster_score = max(max_cluster_score, c_cluster)
        if c_allit >= 0.56 and c_len >= 6:
            has_allit_trigger = True
        if c_indic_heavy:
            has_indic_cluster_trigger = True
        if c_en_sib_heavy:
            has_en_sibilant_trigger = True

        clause_meta.append(
            {
                "start": start,
                "end": end,
                "len": c_len,
                "allit": c_allit,
                "cluster": c_cluster,
                "indic_heavy": c_indic_heavy,
                "is_indic": c_indic_words >= c_en_words,
            }
        )

    # Combine alliteration + cluster stress cleanly
    if max_breathless_words < 6:
        # Short or already-punctuated clauses stay low stress (guarantees idempotency!)
        stress_score = round(min(0.42, 0.35 * max_allit_score + 0.25 * max_cluster_score), 4)
    elif max_allit_score < 0.30 and max_cluster_score < 0.50:
        # Normal prose without tongue-twister patterns stays well below 0.30
        stress_score = round(min(0.28, 0.45 * max_allit_score + 0.35 * max_cluster_score), 4)
    else:
        blended = 0.58 * max_allit_score + 0.42 * max_cluster_score
        peak = max(max_allit_score, max_cluster_score)
        stress_score = round(min(1.0, max(blended, 0.82 * peak)), 4)

    # Apply surgical prosodic breath pauses ONLY when stress_score >= 0.55
    if stress_score < 0.55:
        return {
            "cleaned_text": raw,
            "interventions": [],
            "stress_score": stress_score,
            "recommended_pace": 0.96,
            "recommended_temperature": 0.45,
        }

    rebuilt_tokens: list[str] = []
    total_pauses = 0
    for cm in clause_meta:
        c_tokens = tokens[cm["start"] : cm["end"]]
        c_onsets = onsets[cm["start"] : cm["end"]]
        needs_pause = cm["len"] >= 6 and (cm["allit"] >= 0.55 or cm["cluster"] >= 0.55 or cm["indic_heavy"])
        if needs_pause:
            mod_tokens, n_pauses = _insert_clause_pauses(
                c_tokens,
                c_onsets,
                is_indic=cm["is_indic"],
                alliterative=cm["allit"] >= 0.55,
            )
            rebuilt_tokens.extend(mod_tokens)
            total_pauses += n_pauses
        else:
            rebuilt_tokens.extend(c_tokens)

    cleaned_text = " ".join(rebuilt_tokens)
    cleaned_text = re.sub(r"\s+,", ",", cleaned_text)
    cleaned_text = re.sub(r",{2,}", ",", cleaned_text)
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()

    # Smooth pace & temperature recommendation calibrated to phonetic stress
    if has_indic_cluster_trigger or stress_score >= 0.78:
        recommended_pace = 0.88
        recommended_temperature = 0.35
    elif stress_score >= 0.65:
        recommended_pace = 0.90
        recommended_temperature = 0.36
    else:
        recommended_pace = 0.92
        recommended_temperature = 0.38

    interventions: list[str] = []
    if has_allit_trigger:
        interventions.append("alliteration_breath_pauses")
    if has_indic_cluster_trigger:
        interventions.append("indic_retroflex_conjunct_pacing")
    if has_en_sibilant_trigger:
        interventions.append("sibilant_cluster_articulation")
    if total_pauses > 0:
        interventions.append(f"inserted_{total_pauses}_prosodic_commas")
    interventions.append(f"pace_{recommended_pace:.2f}x_temp_{recommended_temperature:.2f}")

    # Guarantee non-empty cleaned delta note if Indic/Latin pace-only adjustment occurred
    if not interventions and any_indic:
        interventions.append("indic_prosodic_stabilization")

    return {
        "cleaned_text": cleaned_text,
        "interventions": interventions,
        "stress_score": stress_score,
        "recommended_pace": recommended_pace,
        "recommended_temperature": recommended_temperature,
    }


def load_tongue_twisters(path: Path | None = None) -> list[dict[str, Any]]:
    """Load the 11-language (22-entry) tongue-twister benchmark dataset from storage."""
    candidates: list[Path] = []
    if path is not None:
        candidates.append(path)
    candidates.append(settings.storage_dir / "tongue_twisters_11lang.json")
    candidates.append(Path(__file__).resolve().parent.parent / "storage" / "tongue_twisters_11lang.json")

    for candidate in candidates:
        if candidate.exists():
            data = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    raise FileNotFoundError(
        "Could not locate storage/tongue_twisters_11lang.json in configured storage directory."
    )


def run_single_tongue_twister_rsi(
    text: str,
    language_code: str = "en-IN",
    expressive: bool = True,
) -> dict[str, Any]:
    """Run live closed-loop Acoustic RSI on a single tongue twister across Raw vs. Cleaned TTS.

    Condition 1 (Raw):   normalize_speech=False, pace=1.0, temperature=0.6
    Condition 2 (Clean): clean_phonetic_rhythm() + normalize_speech=True + recommended_pace/temp

    Both audio clips are transcribed back with Saaras v4 STT (`mode="transcribe"`) and scored
    against `text` using EVAL-01 `unicode_wer` & `unicode_cer`.
    Sign conventions:
      - `delta_word_acc_pp = (clean_word_acc - raw_word_acc) * 100` (positive = gain)
      - `delta_cer_pp      = (clean_cer - raw_cer) * 100`           (negative = CER reduction / gain)
      - `accepted          = (clean_cer <= raw_cer) or (clean_word_acc >= raw_word_acc)`
    """
    from avinya.sarvam.stt import SaarasSTTService
    from avinya.sarvam.tts import BulbulTTSService

    rhythm = clean_phonetic_rhythm(text, language_code=language_code)
    cleaned_text = rhythm["cleaned_text"]

    tts = BulbulTTSService()
    stt = SaarasSTTService()
    lang_short = language_code.split("-")[0]

    # 1. Raw baseline synthesis + Saaras v4 transcription
    raw_tts = tts.synthesize(
        text=text,
        language_code=language_code,
        expressive=expressive,
        normalize_speech=False,
        pace=1.0,
        temperature=0.6,
    )
    raw_wav = base64.b64decode(raw_tts.audio_base64)
    raw_stt = stt.transcribe(
        audio_bytes=raw_wav,
        filename=f"tt_{lang_short}_raw.wav",
        language_code=language_code,
        mode="transcribe",
    )

    # 2. RSI-cleaned synthesis + Saaras v4 transcription
    clean_tts = tts.synthesize(
        text=cleaned_text,
        language_code=language_code,
        expressive=expressive,
        normalize_speech=True,
        pace=rhythm["recommended_pace"],
        temperature=rhythm["recommended_temperature"],
    )
    clean_wav = base64.b64decode(clean_tts.audio_base64)
    clean_stt = stt.transcribe(
        audio_bytes=clean_wav,
        filename=f"tt_{lang_short}_clean.wav",
        language_code=language_code,
        mode="transcribe",
    )

    # 3. EVAL-01 Unicode-aware WER & CER scoring against original raw reference
    raw_wer = unicode_wer(text, raw_stt.transcript)
    clean_wer = unicode_wer(text, clean_stt.transcript)
    raw_word_acc = round(max(0.0, 1.0 - raw_wer), 4)
    clean_word_acc = round(max(0.0, 1.0 - clean_wer), 4)
    delta_word_acc_pp = round((clean_word_acc - raw_word_acc) * 100.0, 2)

    raw_cer = unicode_cer(text, raw_stt.transcript)
    clean_cer = unicode_cer(text, clean_stt.transcript)
    delta_cer_pp = round((clean_cer - raw_cer) * 100.0, 2)

    accepted = bool(clean_cer <= raw_cer or clean_word_acc >= raw_word_acc)

    return {
        "language_code": language_code,
        "raw_text": text,
        "cleaned_text": cleaned_text,
        "interventions": rhythm["interventions"],
        "stress_score": rhythm["stress_score"],
        "recommended_pace": rhythm["recommended_pace"],
        "recommended_temperature": rhythm["recommended_temperature"],
        "raw_stt_heard": raw_stt.transcript,
        "clean_stt_heard": clean_stt.transcript,
        "raw_word_acc": raw_word_acc,
        "clean_word_acc": clean_word_acc,
        "delta_word_acc_pp": delta_word_acc_pp,
        "raw_cer": raw_cer,
        "clean_cer": clean_cer,
        "delta_cer_pp": delta_cer_pp,
        "accepted": accepted,
        "raw_audio_base64": raw_tts.audio_base64,
        "clean_audio_base64": clean_tts.audio_base64,
        "mime_type": "audio/wav",
        "tts_label": "Sarvam's latest TTS model",
    }
