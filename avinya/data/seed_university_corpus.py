"""Realistic Indian University Academic Ordinances, NEP 2020 Amendments & Senior Handover seed corpus."""

from __future__ import annotations

from avinya.graph.knowledge_graph import InstitutionalKnowledgeGraph
from avinya.graph.schema import GraphEdge, GraphNode, SourceDocument


SEED_DOCUMENTS: list[SourceDocument] = [
    SourceDocument(
        id="doc_ord_2022_atkt",
        title="University Academic Ordinance 2022 (§6.4 ATKT Promotion)",
        category="ORDINANCE",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "Ordinance §6.4 (2022): A regular undergraduate B.E./B.Tech student moving from Second Year "
            "(Semester 4) to Third Year (Semester 5) may carry forward a maximum of 3 backlog heads "
            "(ATKT). Students with 4 or more uncleared heads shall be detained for the academic year. "
            "All Term Work and Practical heads must be cleared before final year entry."
        ),
    ),
    SourceDocument(
        id="doc_circ_19_nep",
        title="Exam Circular #19 (2025 NEP 2020 Amendment)",
        category="CIRCULAR",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "Exam Circular #19 (Effective Academic Year 2025-26): In alignment with the NEP 2020 "
            "Multidisciplinary Credit Framework, Ordinance §6.4 is hereby AMENDED. Students transitioning "
            "from Semester 4 to Semester 5 may carry forward up to 4 ATKT backlogs (raised from 3), "
            "provided they have earned at least 50% of total credits from Semesters 3 and 4. "
            "Additionally, for Attendance Condonation under §3.1, HOD medical condonation forms must be "
            "submitted within 7 working days of resuming classes."
        ),
    ),
    SourceDocument(
        id="doc_ord_3_1_attendance",
        title="Attendance & Medical Condonation Regulation (§3.1)",
        category="ORDINANCE",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "Regulation §3.1 (Attendance Requirement): Minimum 75% attendance in lectures and labs is "
            "mandatory to appear in End-Semester Examinations. Students between 65% and 74% attendance "
            "are eligible for Conditional Medical Condonation upon submitting a Registered Medical "
            "Practitioner / Civil Surgeon certificate and HOD Condonation Form. Students strictly below "
            "65% attendance are NOT ELIGIBLE for condonation and shall be detained regardless of reason."
        ),
    ),
    SourceDocument(
        id="doc_nep_abc_8_2",
        title="NEP 2020 Academic Bank of Credits & SWAYAM Credit Transfer (§8.2)",
        category="ORDINANCE",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "NEP Guideline §8.2: Every undergraduate student must register an Academic Bank of Credits "
            "(ABC ID) via DigiLocker before Semester 2 exam form submission. Up to 40% of elective credits "
            "in a semester may be transferred from UGC-approved SWAYAM / NPTEL courses, strictly subject "
            "to prior written approval from the Departmental Equivalence Committee before course start."
        ),
    ),
    SourceDocument(
        id="doc_reval_9_1",
        title="Examination Revaluation & Photocopy SOP (§9.1)",
        category="ORDINANCE",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "Exam SOP §9.1: Students seeking photocopy or revaluation of End-Semester answer scripts must "
            "apply online on the Exam Portal within 10 calendar days of official result declaration. "
            "Fees: ₹250 per subject for scanned photocopy, ₹500 per subject for revaluation. Revised "
            "marks become binding only if the change is 5% or higher of maximum paper marks."
        ),
    ),
    SourceDocument(
        id="doc_club_sop_14_3",
        title="Campus Robotics & Drone Club Lab Safety & Gear Policy (§14.3 + Circular #42)",
        category="LAB_SOP",
        language="en-IN",
        ingested_via="document_ai_ocr",
        content=(
            "Club Lab Policy §14.3 & Circular #42: High-value club hardware including the F405 Drone Kit "
            "and 4S/6S LiPo batteries may be checked out off-campus only with written Lab Lead sign-off, "
            "a signed LiPo Safety & Fireproof Bag Checklist, and a 3rd/4th-year Senior Buddy co-sign for "
            "1st/2nd-year members. Taking LiPo packs without a fireproof bag is strictly prohibited."
        ),
    ),
    SourceDocument(
        id="voice_handover_01",
        title="Senior Voice Handover #01 — Exam Cell Window Tip (Batch '25)",
        category="VOICE_HANDOVER",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (Rohan, Batch '25): For HOD Medical Condonation under Circular #19, do NOT "
            "queue at the main Admin desk — submit directly at Exam Cell Window #2 between 11 AM and 2 PM "
            "with two photocopies of your Civil Surgeon certificate and your HOD signature."
        ),
    ),
    SourceDocument(
        id="voice_handover_02",
        title="Senior Voice Handover #02 — Vihang Club (SSGMCE) F405 ESC Warning (Batch '25)",
        category="VOICE_HANDOVER",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (Club Lead, Batch '25): Before plugging a 4S LiPo into the SpeedyBee F405 "
            "drone stack, ALWAYS use the lab smoke stopper first. In 2024 we reversed an XT60 connector "
            "and burned two ESCs two nights before the national drone competition."
        ),
    ),
    SourceDocument(
        id="voice_handover_03",
        title="Senior Voice Handover #03 — MahaDBT Scholarship Renewal Tip (Batch '24)",
        category="VOICE_HANDOVER",
        language="mr-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (Sneha, Batch '24): For MahaDBT / Post-Matric Scholarship renewal, verify "
            "that your Aadhaar-NPCI bank seeding is active before October 31 and upload your previous "
            "year marksheet + Bonafide certificate from the Student Section, else tuition reverts to open category."
        ),
    ),
]


SEED_NODES: list[GraphNode] = [
    GraphNode(
        id="circular_19_nep",
        name="Circular #19 (NEP 2025)",
        type="CIRCULAR",
        summary="2025 NEP amendment raising Sem 4->5 ATKT limit from 3 to 4 backlogs (with >=50% credits) and setting a 7-working-day deadline for HOD medical condonation forms.",
        clause_ref="Exam Circular #19 (2025)",
        source_doc_id="doc_circ_19_nep",
        is_amendment=True,
    ),
    GraphNode(
        id="ordinance_6_4_atkt",
        name="ATKT Max 4 Cap (§6.4)",
        type="ORDINANCE",
        summary="Original 2022 ordinance capped Sem 4->5 carry-forward at 3 backlogs; amended by Circular #19 to allow up to 4 ATKT backlogs with 50% earned credits.",
        clause_ref="Ordinance §6.4 (Amended)",
        source_doc_id="doc_ord_2022_atkt",
    ),
    GraphNode(
        id="sem_5_promotion",
        name="Sem 5 Promotion",
        type="RULE",
        summary="Promotion from Second Year (Sem 4) to Third Year (Sem 5) requires <=4 ATKT backlogs, >=50% earned credits, and meeting >=75% attendance (or 65-74% approved medical condonation).",
        clause_ref="Ord §6.4 + Circular #19",
        source_doc_id="doc_circ_19_nep",
    ),
    GraphNode(
        id="attendance_3_1_medical",
        name="Attendance 65–74% Medical (§3.1)",
        type="CONDITION",
        summary="75% mandatory attendance; 65%–74% allowed conditionally with Civil Surgeon / Registered Medical Practitioner cert + HOD Condonation Form within 7 working days; <65% strictly detained.",
        clause_ref="Regulation §3.1",
        source_doc_id="doc_ord_3_1_attendance",
    ),
    GraphNode(
        id="senior_tip_exam_window",
        name="Senior HOD / Window #2 Tip",
        type="SENIOR_TIP",
        summary="Graduating senior tip: submit signed HOD medical condonation forms directly at Exam Cell Window #2 (11 AM – 2 PM) with 2 photocopies of the medical certificate.",
        clause_ref="Senior Handover #01",
        source_doc_id="voice_handover_01",
    ),
    GraphNode(
        id="nep_abc_credit_transfer",
        name="NEP ABC & SWAYAM Transfer (§8.2)",
        type="ORDINANCE",
        summary="Mandatory DigiLocker ABC ID before Sem 2; up to 40% elective credits transferable via SWAYAM/NPTEL with prior Departmental Equivalence Committee written approval.",
        clause_ref="NEP Guideline §8.2",
        source_doc_id="doc_nep_abc_8_2",
    ),
    GraphNode(
        id="exam_revaluation_9_1",
        name="Exam Revaluation SOP (§9.1)",
        type="RULE",
        summary="Apply online within 10 calendar days of result declaration (₹250 photocopy, ₹500 revaluation); marks change applies if variance >= 5%.",
        clause_ref="Exam SOP §9.1",
        source_doc_id="doc_reval_9_1",
    ),
    GraphNode(
        id="drone_kit_f405",
        name="F405 Drone Kit & Lab Policy",
        type="CLUB_PROJECT",
        summary="Off-campus checkout of F405 Drone Kit requires Lab Lead sign-off, LiPo Fireproof Bag checklist, and Senior Buddy co-sign for 1st/2nd-year members.",
        clause_ref="Lab Policy §14.3 + Circ #42",
        source_doc_id="doc_club_sop_14_3",
    ),
    GraphNode(
        id="senior_tip_f405_esc",
        name="2024 F405 ESC Burn Warning",
        type="SENIOR_TIP",
        summary="Always use the lab smoke stopper before connecting a 4S LiPo to the SpeedyBee F405 stack to avoid reverse-polarity ESC burn like the 2024 incident.",
        clause_ref="Senior Handover #02",
        source_doc_id="voice_handover_02",
    ),
    GraphNode(
        id="scholarship_mahadbt_tip",
        name="MahaDBT Renewal & NPCI Tip",
        type="SENIOR_TIP",
        summary="Ensure Aadhaar-NPCI bank seeding is active before Oct 31 and upload previous marksheet + Bonafide cert from Student Section for scholarship renewal.",
        clause_ref="Senior Handover #03",
        source_doc_id="voice_handover_03",
    ),
]


SEED_EDGES: list[GraphEdge] = [
    GraphEdge(
        source="circular_19_nep",
        target="ordinance_6_4_atkt",
        relation="AMENDS",
        evidence="Circular #19 amends Ordinance §6.4, raising ATKT limit from 3 to 4 backlogs.",
    ),
    GraphEdge(
        source="ordinance_6_4_atkt",
        target="sem_5_promotion",
        relation="GOVERNS",
        evidence="ATKT carry-forward cap governs Sem 4 to Sem 5 promotion eligibility.",
    ),
    GraphEdge(
        source="circular_19_nep",
        target="sem_5_promotion",
        relation="APPLIES_TO",
        evidence="2025 NEP Credit Framework rules apply to Sem 5 promotion.",
    ),
    GraphEdge(
        source="attendance_3_1_medical",
        target="sem_5_promotion",
        relation="REQUIRES",
        evidence="75% attendance required; 65-74% allowed conditionally with medical condonation; <65% detained.",
    ),
    GraphEdge(
        source="circular_19_nep",
        target="attendance_3_1_medical",
        relation="AMENDS",
        evidence="HOD medical condonation form must be filed within 7 working days of returning.",
    ),
    GraphEdge(
        source="senior_tip_exam_window",
        target="attendance_3_1_medical",
        relation="WARNS",
        evidence="Submit HOD medical condonation at Exam Cell Window #2 (11 AM-2 PM) with 2 xerox copies.",
    ),
    GraphEdge(
        source="nep_abc_credit_transfer",
        target="sem_5_promotion",
        relation="APPLIES_TO",
        evidence="NEP credit framework and ABC ID apply across undergraduate semester promotions.",
    ),
    GraphEdge(
        source="senior_tip_f405_esc",
        target="drone_kit_f405",
        relation="WARNS",
        evidence="Use smoke stopper before connecting 4S LiPo to F405 stack to avoid ESC burn.",
    ),
]


def seed_university_graph(kg: InstitutionalKnowledgeGraph) -> None:
    """Populate the Knowledge Graph with the Indian University seed corpus if empty."""
    if kg.graph.number_of_nodes() > 0:
        return
    for doc in SEED_DOCUMENTS:
        kg.add_document(doc)
    for node in SEED_NODES:
        kg.upsert_node(node)
    for edge in SEED_EDGES:
        kg.upsert_edge(edge)
    kg.published = True
    kg.save()
