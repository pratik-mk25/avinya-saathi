"""Composable, Strictly-Isolated Institutional & Club Workspace Registry.

Each institute or student technical club runs as an independent tenant workspace with:
- Its own private namespace (NEVER bleeds into other institutes or clubs), AND
- Optional shared external regulatory/society parent namespaces (e.g. UGC for universities,
  DGCA + Drone Federation for Drone Club, IEEE RAS for Robotics Club, SAE India + MoRTH for Motorsports).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class SharedRegulator(BaseModel):
    id: str  # Namespace key stored on GraphNode.institution
    name: str
    category: str  # ACADEMIC_REGULATOR | AVIATION | ROBOTICS | MOTORSPORTS | CUSTOM
    description: str
    portal_urls: list[str] = Field(default_factory=list)


class WorkspaceProfile(BaseModel):
    id: str
    name: str
    kind: str = "INSTITUTE"  # INSTITUTE | CLUB | COMPANY
    tagline: str = ""
    own_namespace: str
    shared_parents: list[str] = Field(default_factory=list)
    portal_urls: list[str] = Field(default_factory=list)
    sample_questions: list[dict[str, str]] = Field(default_factory=list)

    @property
    def allowed_namespaces(self) -> set[str]:
        return {self.own_namespace.upper()} | {p.upper() for p in self.shared_parents}


DEFAULT_SHARED_REGULATORS: list[SharedRegulator] = [
    SharedRegulator(
        id="UGC",
        name="UGC (NEP 2020 National Framework)",
        category="ACADEMIC_REGULATOR",
        description="Shared national higher-education framework: CCFUP credit slabs, ABC ID, scholarships, and anti-ragging regulations.",
        portal_urls=[
            "https://www.ugc.gov.in/regulations",
            "https://www.ugc.gov.in/Home/student_Corner",
        ],
    ),
    SharedRegulator(
        id="DGCA_DRONE_FED",
        name="DGCA (DigitalSky) & Drone Federation of India",
        category="AVIATION",
        description="Drone Rules 2021/2022, UIN registration, weight categories (Nano/Micro/Small), Green/Yellow/Red airspace zones, RPC license, and Drone Federation standards.",
        portal_urls=[
            "https://digitalsky.dgca.gov.in/",
            "https://dronefederation.in/",
        ],
    ),
    SharedRegulator(
        id="IEEE_ROBOTICS",
        name="IEEE RAS / International Robotics Societies & Safety",
        category="ROBOTICS",
        description="IEEE Robotics & Automation Society competition rules, ISO 10218 / cobot lab safety standards, ROS/hardware compliance, and international robotics society guidelines.",
        portal_urls=[
            "https://www.ieee-ras.org/",
        ],
    ),
    SharedRegulator(
        id="BNS_BNSS_LAW",
        name="Indian Criminal & Civil Codes (BNS / BNSS / BSA 2023 & CPC)",
        category="LEGAL",
        description="Bharatiya Nyaya Sanhita (BNS 2023 replacing IPC 1860), Bharatiya Nagarik Suraksha Sanhita (BNSS 2023 replacing CrPC 1973), Bharatiya Sakshya Adhiniyam (BSA 2023), CPC Order VII, and Limitation Act.",
        portal_urls=[
            "https://www.indiacode.nic.in/",
            "https://ecourts.gov.in/",
        ],
    ),
    SharedRegulator(
        id="SAE_MORTH",
        name="SAE India (BAJA / SUPRA) & MoRTH Road Ministry",
        category="MOTORSPORTS",
        description="SAE India BAJA/Formula technical inspection rules (roll cage, kill switch, EV accumulator/TSAL, brake test) and MoRTH AIS/CMVR road safety norms.",
        portal_urls=[
            "https://saeindia.org/",
            "https://morth.nic.in/",
        ],
    ),
]


DEFAULT_WORKSPACES: list[WorkspaceProfile] = [
    WorkspaceProfile(
        id="ssgmce_shegaon",
        name="SSGMCE Shegaon (SGBAU)",
        kind="INSTITUTE",
        tagline="Shri Sant Gajanan Maharaj College of Engineering · SGBAU Ordinances + Shared UGC NEP 2020",
        own_namespace="SSGMCE_SGBAU",
        shared_parents=["UGC"],
        portal_urls=[
            "https://www.ssgmce.ac.in/academics/rules",
            "https://www.sgbau.ac.in/",
        ],
        sample_questions=[
            {
                "label": "SGBAU IKS & Internship Credits",
                "question": "Under SSGMCE Shegaon / SGBAU NEP 2020 B.E. rules, what are the credits and prerequisite for Subject-Specific IKS, VEC, and Major Internship?",
            },
            {
                "label": "ATKT & Medical Form Senior Tip",
                "question": "What do SSGMCE Shegaon seniors advise when submitting SGBAU ATKT or medical attendance condonation forms?",
            },
            {
                "label": "UGC NEP Multiple Exit Credits",
                "question": "Under UGC NEP 2020 CCFUP, what credits are needed for UG Certificate, UG Diploma, 3-year degree, and 4-year Honours with Research?",
            },
            {
                "label": "Vihang Lab LiPo Safety Handover",
                "question": "At SSGMCE Vihang Club lab, what safety rules and past incident warnings apply before connecting a 4S LiPo to the F405 drone stack?",
            },
        ],
    ),
    WorkspaceProfile(
        id="iit_madras",
        name="IIT Madras (B.Tech 2024)",
        kind="INSTITUTE",
        tagline="IIT Madras 319th Senate Ordinances, Fees, Scholarships & Hostels + Shared UGC NEP 2020",
        own_namespace="IIT_MADRAS",
        shared_parents=["UGC"],
        portal_urls=[
            "https://www.iitm.ac.in/academics/academic-services/ordinances",
            "https://www.iitm.ac.in/academics/academic-services/scholarships-and-financial-assistance",
        ],
        sample_questions=[
            {
                "label": "Attendance & Medical Rules",
                "question": "Under IIT Madras B.Tech 2024 Ordinance, what happens if my attendance is below 85% due to hospitalization, and what do seniors warn about medical leave certificates?",
            },
            {
                "label": "B.Tech (Honours) Eligibility",
                "question": "What CGPA, extra credits, and grade rules are required for B.Tech (Honours) at IIT Madras under the 2024 Ordinance?",
            },
            {
                "label": "Total & Max Sem Credits",
                "question": "How many total credits are required for IIT Madras B.Tech vs B.Tech (Honours), and what is the normal max credits per semester?",
            },
            {
                "label": "IITM Scholarships & Hostel",
                "question": "What scholarships, financial assistance, and hostel rules apply to IIT Madras undergraduate students?",
            },
        ],
    ),
    WorkspaceProfile(
        id="vihang_club",
        name="Vihang Club (SSGMCE Shegaon)",
        kind="CLUB",
        tagline="SSGMCE Drone & Aero-Modeling R&D Club (Avinya Software · Tesseract Hardware) + Linked DGCA & Drone Federation",
        own_namespace="VIHANG_CLUB",
        shared_parents=["DGCA_DRONE_FED"],
        portal_urls=[
            "https://www.ssgmce.ac.in/vihang/#/",
            "https://digitalsky.dgca.gov.in/",
            "https://dronefederation.in/",
        ],
        sample_questions=[
            {
                "label": "Vihang Divisions, Projects & Patents",
                "question": "What are Vihang Club's Software (Avinya) and Hardware (Tesseract) divisions, major UAV and AI projects, and published patents at SSGMCE Shegaon?",
            },
            {
                "label": "DGCA Drone Categories & UIN",
                "question": "Under DGCA Drone Rules 2021, when does Vihang Club need a DigitalSky UIN and Remote Pilot Certificate for a 1.8 kg Micro quadcopter?",
            },
            {
                "label": "Green / Yellow / Red Zones",
                "question": "Can Vihang Club fly up to 400 feet in a Green Zone without ATC permission, and what distance from an airport is a Yellow Zone?",
            },
            {
                "label": "Paperweight ESD & LiPo Safety Tip",
                "question": "What hardware failure lessons (Paperweight STM32 ESD) and 4S LiPo smoke-stopper rules did Vihang Club seniors document?",
            },
        ],
    ),
    WorkspaceProfile(
        id="legal_advocate",
        name="Nyaya Saathi — Legal & Advocates Portal",
        kind="LEGAL",
        tagline="Chambers Precedents, Filing Checklists & Senior Advocate Notes + Shared BNS / BNSS / BSA 2023 & CPC",
        own_namespace="LEGAL_CHAMBERS",
        shared_parents=["BNS_BNSS_LAW"],
        portal_urls=[
            "https://www.indiacode.nic.in/",
            "https://ecourts.gov.in/",
        ],
        sample_questions=[
            {
                "label": "BNS 2023 Replacing IPC 420 / 302",
                "question": "Under BNS 2023, which new sections replace IPC Section 420 (cheating) and IPC Section 302 (murder), and what do senior advocates warn when drafting FIR quashing petitions?",
            },
            {
                "label": "BNSS Zero FIR & 60/90-Day Bail",
                "question": "Under BNSS 2023, what are the Zero FIR, e-FIR signature deadline, and statutory default bail rules under Section 187?",
            },
            {
                "label": "CPC Order VII Rule 11 & Roman Clauses",
                "question": "When can a civil plaint be rejected under CPC Order VII Rule 11, and what limitation & court-fee traps do chambers seniors warn about?",
            },
            {
                "label": "BSA 2023 Electronic Evidence §63",
                "question": "Under BSA 2023 Section 63 (replacing IEA Section 65B), what hash-value certificate is mandatory to admit WhatsApp or server logs in court?",
            },
        ],
    ),
    WorkspaceProfile(
        id="robotics_club",
        name="Campus Robotics Club",
        kind="CLUB",
        tagline="Autonomous Robotics Lab SOPs + Linked IEEE RAS & International Robotics Societies",
        own_namespace="ROBOTICS_CLUB",
        shared_parents=["IEEE_ROBOTICS"],
        portal_urls=[
            "https://www.ieee-ras.org/",
        ],
        sample_questions=[
            {
                "label": "IEEE RAS Competition & Safety",
                "question": "What emergency-stop and autonomous arena safety standards from IEEE RAS and ISO 10218 apply to our campus mobile robots?",
            },
            {
                "label": "ROS2 & Hardware Handover",
                "question": "What hardware bring-up and Li-Ion battery storage rules did robotics club seniors document for lab bots?",
            },
        ],
    ),
    WorkspaceProfile(
        id="motorsports_club",
        name="Campus Motorsports Club (SAE)",
        kind="CLUB",
        tagline="BAJA / Formula Student Workshop Rules + Linked SAE India & MoRTH Road Ministry",
        own_namespace="MOTORSPORTS_CLUB",
        shared_parents=["SAE_MORTH"],
        portal_urls=[
            "https://saeindia.org/",
            "https://morth.nic.in/",
        ],
        sample_questions=[
            {
                "label": "SAE BAJA Technical Inspection",
                "question": "What roll-cage tubing, kill switch, and four-wheel brake lock rules must our buggy pass for SAE India BAJA technical inspection?",
            },
            {
                "label": "EV Accumulator & MoRTH AIS-156",
                "question": "What battery safety, TSAL indicator, and MoRTH AIS-156 thermal runaway norms apply to our Formula Student electric vehicle?",
            },
        ],
    ),
]


class WorkspaceRegistry:
    """Manages independent workspaces and shared external regulatory parent layers."""

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.workspaces: dict[str, WorkspaceProfile] = {}
        self.regulators: dict[str, SharedRegulator] = {}
        self.load()

    def _runtime_path(self) -> Path:
        from avinya.config import settings

        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def load(self) -> None:
        runtime_path = self._runtime_path()
        source = runtime_path if runtime_path.exists() else self.storage_path
        if source.exists():
            raw = json.loads(source.read_text(encoding="utf-8"))
            self.regulators = {r["id"]: SharedRegulator(**r) for r in raw.get("regulators", [])}
            self.workspaces = {w["id"]: WorkspaceProfile(**w) for w in raw.get("workspaces", [])}
            if self.workspaces and self.regulators:
                return
        self.regulators = {r.id: r for r in DEFAULT_SHARED_REGULATORS}
        self.workspaces = {w.id: w for w in DEFAULT_WORKSPACES}
        self.save()

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "regulators": [r.model_dump() for r in self.regulators.values()],
                "workspaces": [w.model_dump() for w in self.workspaces.values()],
            }
            target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def get_workspace(self, workspace_id: str) -> WorkspaceProfile:
        if workspace_id in self.workspaces:
            return self.workspaces[workspace_id]
        # Fallback match by own_namespace for backward compatibility
        upper = (workspace_id or "").upper()
        for ws in self.workspaces.values():
            if ws.own_namespace.upper() == upper:
                return ws
        return next(iter(self.workspaces.values()))

    def resolve_allowed_namespaces(self, workspace_id: str, include_shared_parents: bool = True) -> set[str]:
        """Return ONLY the namespaces authorized for this independent workspace (strict isolation)."""
        ws = self.get_workspace(workspace_id)
        if include_shared_parents:
            return ws.allowed_namespaces
        return {ws.own_namespace.upper()}

    def create_workspace(
        self,
        name: str,
        kind: str = "CLUB",
        tagline: str = "",
        shared_parents: list[str] | None = None,
        portal_urls: list[str] | None = None,
    ) -> WorkspaceProfile:
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:36] or "custom_org"
        namespace = slug.upper()
        ws = WorkspaceProfile(
            id=slug,
            name=name.strip(),
            kind=kind.upper(),
            tagline=tagline.strip() or f"Independent {kind.title()} Workspace",
            own_namespace=namespace,
            shared_parents=[p.upper() for p in (shared_parents or [])],
            portal_urls=portal_urls or [],
            sample_questions=[
                {"label": f"Ask {name} Rules", "question": f"What are the main safety and eligibility rules for {name}?"}
            ],
        )
        self.workspaces[ws.id] = ws
        self.save()
        return ws

    def spawn_from_blueprint(
        self,
        blueprint_id: str,
        name: str,
        tagline: str = "",
        extra_parents: list[str] | None = None,
    ) -> WorkspaceProfile:
        """Spawn a complete domain-ready isolated workspace from a reusable DomainBlueprint."""
        from avinya.blueprints import DOMAIN_BLUEPRINTS

        bp = DOMAIN_BLUEPRINTS.get(blueprint_id) or DOMAIN_BLUEPRINTS["tech_club"]
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:36] or f"{bp.id}_org"
        namespace = slug.upper()
        parents = list(dict.fromkeys([*bp.default_shared_parents, *(extra_parents or [])]))
        ws = WorkspaceProfile(
            id=slug,
            name=name.strip(),
            kind=bp.kind,
            tagline=tagline.strip() or f"{bp.name} · Spawned from Avinya Blueprint ({bp.id})",
            own_namespace=namespace,
            shared_parents=[p.upper() for p in parents],
            portal_urls=[],
            sample_questions=list(bp.starter_questions),
        )
        self.workspaces[ws.id] = ws
        self.save()
        return ws

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspaces": [w.model_dump() for w in self.workspaces.values()],
            "regulators": [r.model_dump() for r in self.regulators.values()],
        }
