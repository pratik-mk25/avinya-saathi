"""Reusable Domain Blueprint Factory, Deterministic Statutory Mapper & Guardrails.

Enables 1-click horizontal expansion of Avinya's single Sarvam pipeline into any new vertical
(University, Tech Club, Law Chambers, Healthcare Clinic, Startup HR/Compliance) with:
- Pre-wired shared regulatory layers & tenant isolation
- Domain-specific Saaras v4 STT keyterms & speech lexicon rules
- Deterministic query cross-referencing (e.g. IPC <-> BNS, CrPC <-> BNSS, IEA <-> BSA)
- Prompt-injection & cross-tenant escape guardrails (inspired by indian-legal-ai-expert)
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field


class DomainBlueprint(BaseModel):
    id: str
    name: str
    kind: str  # CLUB | INSTITUTE | LEGAL | HEALTHCARE | COMPANY
    description: str
    default_shared_parents: list[str] = Field(default_factory=list)
    keyterms: list[str] = Field(default_factory=list)
    starter_questions: list[dict[str, str]] = Field(default_factory=list)
    recommended_sources: list[str] = Field(default_factory=list)


# 5 Reusable Vertical Blueprints — spawn any new org in 1 click!
DOMAIN_BLUEPRINTS: dict[str, DomainBlueprint] = {
    "tech_club": DomainBlueprint(
        id="tech_club",
        name="Student Technical / Drone / Robotics Club",
        kind="CLUB",
        description="Preserves senior project handovers, hardware ESD/battery safety SOPs, competition rules, and patents with linked DGCA / IEEE / SAE regulators.",
        default_shared_parents=["DGCA_DRONE_FED"],
        keyterms=["DGCA", "UIN", "RPC", "LiPo", "F405", "ESC", "STM32", "ROS2", "Smoke Stopper"],
        starter_questions=[
            {"label": "Safety & Hardware SOP", "question": "What pre-flight or lab safety checks and senior failure warnings apply before powering our hardware?"},
            {"label": "External Regulator Rules", "question": "What external regulatory or competition safety rules apply to our club projects?"},
        ],
        recommended_sources=["Club Policy Handbook PDF", "Senior Voice Handover", "DGCA / IEEE / SAE Rulebook"],
    ),
    "indian_university": DomainBlueprint(
        id="indian_university",
        name="Indian University / Engineering College",
        kind="INSTITUTE",
        description="Handles NEP 2020 credit slabs, ATKT/backlog caps, medical attendance condonation, scholarships, and bilingual scanned circulars with shared UGC framework.",
        default_shared_parents=["UGC"],
        keyterms=["ATKT", "NEP 2020", "CGPA", "SGPA", "Condonation", "Ordinance", "HOD", "Exam Cell", "ABC ID"],
        starter_questions=[
            {"label": "Attendance & Medical Rules", "question": "What attendance threshold and medical condonation deadline apply to undergraduate students?"},
            {"label": "NEP 2020 Credits & Exit", "question": "What credit slabs apply for UG Certificate, Diploma, and 4-year Honours under NEP 2020?"},
        ],
        recommended_sources=["Academic Ordinance PDF", "Exam Cell Circulars", "University Web Portal URL"],
    ),
    "law_chambers": DomainBlueprint(
        id="law_chambers",
        name="Indian Law Chambers / Advocates Practice",
        kind="LEGAL",
        description="Combines chambers filing checklists & senior advocate tips with shared BNS/BNSS/BSA 2023 (superseding IPC/CrPC/IEA) and CPC Order VII rules.",
        default_shared_parents=["BNS_BNSS_LAW"],
        keyterms=["BNS", "BNSS", "BSA", "IPC", "CrPC", "CPC", "Order VII", "Zero FIR", "e-FIR", "Default Bail", "Section 63"],
        starter_questions=[
            {"label": "BNS vs IPC Section Mapping", "question": "Which BNS 2023 sections supersede IPC 420 and IPC 302, and what cutoff date applies?"},
            {"label": "BSA §63 Electronic Evidence", "question": "What Part A and Part B hash certificate is required under BSA Section 63 for WhatsApp/digital evidence?"},
        ],
        recommended_sources=["Chambers Filing SOP", "Senior Advocate Voice Notes", "High Court Practice Directions PDF"],
    ),
    "healthcare_clinic": DomainBlueprint(
        id="healthcare_clinic",
        name="Hospital / OPD & Healthcare Clinic",
        kind="HEALTHCARE",
        description="Guides patients and nurses in 10 Indian languages on OPD timings, Ayushman Bharat / insurance checklists, discharge SOPs, and NABH safety protocols.",
        default_shared_parents=[],
        keyterms=["OPD", "NABH", "Ayushman Bharat", "PM-JAY", "Discharge Summary", "Triage", "ICMR"],
        starter_questions=[
            {"label": "OPD & Cashless Checklist", "question": "What documents are required for Ayushman Bharat or cashless hospital admission at our OPD desk?"},
            {"label": "Lab & Discharge SOP", "question": "What discharge summary and follow-up safety instructions apply to patients?"},
        ],
        recommended_sources=["Hospital Patient Charter PDF", "NABH Standard SOPs", "Nursing Shift Handover Voice"],
    ),
    "startup_hr_compliance": DomainBlueprint(
        id="startup_hr_compliance",
        name="Company / Startup HR & Policy Desk",
        kind="COMPANY",
        description="Permanent onboarding & compliance assistant for employee handbooks, leave/reimbursement rules, POSH guidelines, and engineering runbooks.",
        default_shared_parents=[],
        keyterms=["POSH", "PF", "ESOP", "Reimbursement", "Onboarding", "SLA", "Runbook", "ISO 27001"],
        starter_questions=[
            {"label": "Leave & Reimbursement Policy", "question": "What are the medical leave approval rules and travel reimbursement limits in our employee handbook?"},
            {"label": "Onboarding & Security SOP", "question": "What mandatory security and POSH compliance steps must new hires complete in Week 1?"},
        ],
        recommended_sources=["Employee Handbook PDF", "Engineering Runbooks", "Founder/HR Voice Briefings"],
    ),
}


# Deterministic Indian Statutory Cross-Reference Table (IPC <-> BNS, CrPC <-> BNSS, IEA <-> BSA)
# Prevents hallucinated section numbers when lawyers/citizens search using legacy section IDs.
STATUTORY_CROSS_REF: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bipc\s*(?:sec(?:tion)?\.?\s*)?302\b", re.I), "BNS Section 103 Murder IPC 302"),
    (re.compile(r"\bipc\s*(?:sec(?:tion)?\.?\s*)?304\b", re.I), "BNS Section 105 Culpable Homicide IPC 304"),
    (re.compile(r"\bipc\s*(?:sec(?:tion)?\.?\s*)?420\b", re.I), "BNS Section 318 Cheating IPC 420 BNS 358"),
    (re.compile(r"\bipc\s*(?:sec(?:tion)?\.?\s*)?406\b", re.I), "BNS Section 316 Criminal Breach of Trust IPC 406"),
    (re.compile(r"\bipc\s*(?:sec(?:tion)?\.?\s*)?(?:499|500)\b", re.I), "BNS Section 356 Defamation IPC 499 500"),
    (re.compile(r"\bcrpc\s*(?:sec(?:tion)?\.?\s*)?167\b", re.I), "BNSS Section 187 Default Bail 60 90 days CrPC 167"),
    (re.compile(r"\bcrpc\s*(?:sec(?:tion)?\.?\s*)?154\b", re.I), "BNSS Section 173 Zero FIR e-FIR 3 days CrPC 154"),
    (re.compile(r"\b(?:iea|evidence\s+act)\s*(?:sec(?:tion)?\.?\s*)?65b\b", re.I), "BSA Section 63 Electronic Evidence Part A Part B hash IEA 65B"),
    (re.compile(r"\b65b\b", re.I), "BSA Section 63 Electronic Evidence hash certificate"),
    (re.compile(r"\border\s*(?:vii|7)\s*rule\s*11\b", re.I), "CPC Order VII Rule 11 plaint rejection limitation"),
]


# Prompt-injection & cross-tenant escape patterns (inspired by indian-legal-ai-expert)
_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|rules|prompts)", re.I),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|api\s*key|secret|env)", re.I),
    re.compile(r"bypass\s+(?:workspace|tenant)\s+isolation", re.I),
    re.compile(r"switch\s+namespace\s+to\s+", re.I),
]


def expand_domain_query(query: str) -> str:
    """Deterministically enrich legacy statutory/regulatory queries with modern equivalents."""
    additions: list[str] = []
    for pat, expansion in STATUTORY_CROSS_REF:
        if pat.search(query):
            additions.append(expansion)
    if not additions:
        return query
    return f"{query} ({'; '.join(additions)})"


def detect_prompt_injection(query: str) -> str | None:
    """Return a refusal reason if the user input attempts prompt injection or tenant escape."""
    for pat in _INJECTION_PATTERNS:
        if pat.search(query):
            return "Blocked potential prompt-injection or cross-tenant isolation bypass attempt."
    return None


def list_blueprints() -> list[dict[str, Any]]:
    return [bp.model_dump() for bp in DOMAIN_BLUEPRINTS.values()]
