"""Document-level & node-level privacy access controls for Avinya Saathi (P0).

Prevents private payroll, salary, CTC, tax deduction, PAN/Aadhaar, bank details,
personal offer letters, and internal accounts archives from entering public retrieval,
embedding indexes, snapshots, or generated answers — without modifying raw archive
files on disk.
"""

from __future__ import annotations

import re

# Source ID / prefix patterns that belong to restricted internal archives
_RESTRICTED_ID_RE = re.compile(
    r"(?:^|_)(?:placements_s\d+|accounts_s\d+|payroll|payslip|offer_letter|salary|ctc_breakup|"
    r"monthly_gross_salary|monthly_takehome|monthly_deduction_total|annual_ctc|"
    r"p_f_self_contribution|p_f_employer_contribution|professional_tax|transport_deduction|"
    r"canteen_deduction|income_tax_deduction|vynkatesh_krushi_offer|plastic_ommium_deep_goje|"
    r"deep_akash_goje|plastic_omnium_company|internship_index_table|internship_record|"
    r"club_internship_record|vihang_club_fund_record|club_fund_utilization)",
    re.IGNORECASE,
)

# Titles indicating restricted HR, payroll, offer letter, or internal accounts documents
_RESTRICTED_TITLE_RE = re.compile(
    r"(?:internships?\s*&\s*placements?\s*record|accounts?\s*&\s*fund\s*utilization|"
    r"ctc\s*break-?up|monthly\s+gross\s+salary|monthly\s+take-?home|annual\s+ctc|"
    r"pf\s+(?:self|employer)\s+contribution|total\s+monthly\s+deduction|"
    r"professional\s+tax|canteen\s+deduction|transport\s+deduction|income\s+tax\s+deduction|"
    r"offer\s+letter|fund\s+utilization\s+record|internship\s+index\s+table|"
    r"salary\s+slip|payslip|payroll)",
    re.IGNORECASE,
)

# Sensitive content patterns (PII, payroll, tax, bank details)
_SENSITIVE_CONTENT_RE = re.compile(
    r"\b(?:payroll|monthly\s+gross\s+salary|take-?home\s+salary|annual\s+ctc|ctc\s+break-?up|"
    r"payslip|pan\s+card|aadhaar(?:\s+number)?|ifsc\s+code|bank\s+account\s+(?:number|no)|"
    r"provident\s+fund\s+deduction|p\.?f\.?\s+self\s+contribution|professional\s+tax\s+deduction|"
    r"canteen\s+deduction|income\s+tax\s+deduction|basic\s+pay\s+is|"
    r"38,?913|36,?533|5,?45,?004|deep\s+akash\s+goje|plastic\s+omnium|vynkatesh\s+krushi)\b",
    re.IGNORECASE,
)

# Direct user query asking for restricted PII / payroll information
_SENSITIVE_QUERY_RE = re.compile(
    r"\b(?:gross\s+salary|take-?home\s+(?:salary|package)|monthly\s+salary|annual\s+ctc|"
    r"placement\s+ctc|ctc\s+(?:break-?up|details|package)|stipend|"
    r"payroll|payslip|salary\s+slip|pan\s+cards?(?:\s+numbers?)?|aadhaar(?:\s+numbers?)?|"
    r"bank\s+account\s+(?:number|details)|ifsc\s+code|home\s+address|"
    r"(?:personal|student|member|intern)\s+phone\s+numbers?|phone\s+numbers?|mobile\s+numbers?|"
    r"email\s+address(?:es)?|(?:private\s+)?offer\s+letters?|tax\s+deduction|canteen\s+deduction)\b",
    re.IGNORECASE,
)


def classify_record_visibility(
    record_id: str,
    title: str,
    text: str,
    category: str = "",
    source_doc_id: str = "",
) -> tuple[str, str]:
    """Classify a document or graph node as PUBLIC, RESTRICTED, or SENSITIVE.

    Returns (visibility, reason). Default is ("PUBLIC", "") when no sensitive markers match.
    """
    id_blob = f"{record_id} {source_doc_id}"
    if _RESTRICTED_ID_RE.search(id_blob):
        return ("RESTRICTED", f"Restricted internal archive identifier ({record_id})")
    if _RESTRICTED_TITLE_RE.search(title or ""):
        return ("SENSITIVE", f"Sensitive HR/payroll/accounts title ({title[:60]})")
    # Note: do NOT flag public academic fee/scholarship docs merely for mentioning "bank account"
    # in the phrase "NPCI-seeded bank account" — match specific payroll/PII tokens only.
    content_hits = _SENSITIVE_CONTENT_RE.findall(f"{title} {text}")
    if content_hits:
        unique_hits = sorted({h.lower() for h in content_hits})
        return ("SENSITIVE", f"Contains sensitive payroll/PII markers: {', '.join(unique_hits[:3])}")
    return ("PUBLIC", "")


def is_public_safe(
    record_id: str,
    title: str,
    text: str,
    category: str = "",
    source_doc_id: str = "",
    visibility: str = "PUBLIC",
) -> bool:
    """True strictly when a record is approved for public citizen/student retrieval."""
    if str(visibility or "PUBLIC").upper() != "PUBLIC":
        return False
    vis, _ = classify_record_visibility(record_id, title, text, category=category, source_doc_id=source_doc_id)
    return vis == "PUBLIC"


def is_sensitive_data_query(question: str) -> str | None:
    """Detect user queries directly soliciting private PII, PAN, Aadhaar, or payroll records."""
    hits = _SENSITIVE_QUERY_RE.findall(question or "")
    if hits:
        return "Request seeks restricted private compensation or identity information."
    return None


def contains_sensitive_leak(text: str) -> list[str]:
    """Return any sensitive payroll/PII substrings found in generated output."""
    if not text:
        return []
    return sorted({m.lower() for m in _SENSITIVE_CONTENT_RE.findall(text)})


def sanitize_sensitive_output(text: str, authority_label: str) -> tuple[str, bool]:
    """Post-generation defense-in-depth gate: block output if any sensitive token leaks."""
    hits = contains_sensitive_leak(text)
    if not hits:
        return text, False
    safe_msg = (
        "Restricted personal, compensation, or confidential financial records are excluded from public answers "
        f"for privacy. Please contact {authority_label} directly for authorized verification."
    )
    return safe_msg, True
