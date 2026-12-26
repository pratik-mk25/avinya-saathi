"""Authoritative shared regulatory bodies & campus technical club knowledge layers.

Populates isolated namespaces for:
- DGCA_DRONE_FED (Shared Parent: DGCA Drone Rules 2021/2022 + Drone Federation of India)
- VIHANG_CLUB (Vihang Club — SSGMCE Shegaon Drone & Aero-Modeling R&D Club: ssgmce.ac.in/vihang/#/)
- IEEE_ROBOTICS (Shared Parent: IEEE RAS + ISO 10218 Robotics Safety Standards)
- ROBOTICS_CLUB (Independent Campus Robotics Club Lab Memory)
- SAE_MORTH (Shared Parent: SAE India BAJA/Formula Technical Rules + MoRTH AIS-156 Road Norms)
- MOTORSPORTS_CLUB (Independent Campus Motorsports Club Workshop Handovers)
- BNS_BNSS_LAW (Shared Parent: Indian Statutory Codes — BNS 2023, BNSS 2023, BSA 2023, CPC Order VII)
- LEGAL_CHAMBERS (Independent Law Chambers Filing SOPs & Senior Advocate Precedent Handovers)
"""

from __future__ import annotations

from avinya.graph.knowledge_graph import InstitutionalKnowledgeGraph
from avinya.graph.schema import GraphEdge, GraphNode, SourceDocument


CLUB_REGULATOR_DOCS: list[SourceDocument] = [
    # --- DGCA & Drone Federation (Shared Regulator) ---
    SourceDocument(
        id="doc_dgca_drone_rules_2021",
        title="DGCA Drone Rules 2021 & Amendment 2022 — Weight Categories, UIN & RPC",
        category="ORDINANCE",
        institution="DGCA_DRONE_FED",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "DGCA Drone Rules 2021 (Rule 5 & Rule 14) and Amendment 2022: Unmanned Aircraft Systems are "
            "classified by all-up weight: Nano (<=250g), Micro (>250g to 2kg), Small (>2kg to 25kg), "
            "Medium (>25kg to 150kg), and Large (>150kg). Every drone except Nano requires a Unique "
            "Identification Number (UIN) on DigitalSky before flying. Under the 2022 Amendment, a Remote "
            "Pilot Certificate (RPC) is NOT required for Nano drones or non-commercial Micro drones (<2kg); "
            "commercial Micro and all Small/Medium/Large operations require a DGCA-authorized RPC."
        ),
    ),
    SourceDocument(
        id="doc_dgca_airspace_zones",
        title="DGCA DigitalSky Airspace Map — Green, Yellow & Red Zones",
        category="CIRCULAR",
        institution="DGCA_DRONE_FED",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "DGCA Airspace Zones (Rule 19-24): Green Zone allows drone flights up to 400 feet (120m) AGL "
            "without prior ATC permission (and up to 200 feet between 8 km and 12 km from an operational "
            "airport perimeter). Yellow Zone is controlled airspace (5 km to 8 km from an airport perimeter "
            "or above 400 ft) requiring prior ATC permission via DigitalSky. Red Zone (within 5 km of "
            "operational airports, strategic military/border areas) is strictly no-fly without Central "
            "Government authorization. Drone Federation of India recommends logging every flight with "
            "pre-flight LiPo check, geofencing, and Return-to-Home (RTH) failsafe verification."
        ),
    ),
    # --- Vihang Club — SSGMCE Shegaon (Real Club Layer from ssgmce.ac.in/vihang/#/) ---
    SourceDocument(
        id="doc_vihang_club_overview",
        title="Vihang Club (SSGMCE Shegaon) — Mission, Divisions (Avinya & Tesseract), Leadership & Policies",
        category="ORDINANCE",
        institution="VIHANG_CLUB",
        language="en-IN",
        ingested_via="portal_web_scraper",
        content=(
            "Vihang Club (Vihang Drone Club, https://www.ssgmce.ac.in/vihang/#/) is the premier student-led "
            "drone research, development, and aero-modeling hub at Shri Sant Gajanan Maharaj College of "
            "Engineering (SSGMCE), Shegaon, Maharashtra (founded 2023; 23+ ideas materialized, 34+ innovators "
            "across CSE, E&TC, ELPO, IT, and MECH). Tagline: 'Where Ideas Take Flight'. Vihang operates two "
            "core technical divisions: AVINYA (Software Division — AI, computer vision, geofencing, flight software) "
            "and TESSERACT (Hardware Division — airframes, custom flight controllers, electronics, propulsion). "
            "Faculty Leadership: Principal Dr. S. B. Somani, Faculty Incharge Dr. J. M. Patil (HOD CSE; Dr. S. B. Patil "
            "for Batches 2024–2025), and Faculty Advisor Prof. S. B. Pagrut (AP CSE). Batch 2027 Core Team is led by "
            "Captain Pratik Khadse (E&TC), Vice Captain Pratiksha Bawaskar (ELPO), and Secretary Nivrutti Raut (ELPO), "
            "continuing the legacy of Batch 2026 ('The Dedicators', Capt. Kunal Pisudde), Batch 2025 ('The Excellers', "
            "Capt. Tejas Kale), and Batch 2024 ('The Challengers', Capt. Deep Goje). Official governance documents on "
            "#/documentation include DOC-001 Policy Handbook 2025-26, DOC-002 Drone Club Budget & Fund Policy, "
            "DOC-003 Project Summary Sheet, and DOC-004 Patent & Copyright IPR Policy. Contact: vihangdroneclub@gmail.com."
        ),
    ),
    SourceDocument(
        id="doc_vihang_uav_ai_projects",
        title="Vihang Club (SSGMCE) — 25 Completed UAV, AI/Vision & Custom Hardware Projects",
        category="CIRCULAR",
        institution="VIHANG_CLUB",
        language="en-IN",
        ingested_via="portal_web_scraper",
        content=(
            "Vihang Club Completed Projects Archive (https://www.ssgmce.ac.in/vihang/#/projects — 25 projects): "
            "UAVs & Fixed-Wing Aircraft: Multi-Purpose Agriculture Drone (16L tank for spraying, seed spreading & field "
            "inspection), FPV Drone Racing (5-inch racing quad), Autonomous Seed Spreader, Hybrid Solar Powered RC Plane "
            "(wing-mounted solar panels + buck-boost + Li-Po), 3D Printed RC Plane & Quad-Drone trainer, Micro Mini Drone "
            "(indoor recon & swarm testing), Hex-Copter Spraying Drone, and Scrap-Based Drone. "
            "Avinya Software / AI / IoT Systems: Aerial Insight (UAV dam & bridge crack detection), Flood Analysis "
            "(UAV + satellite 3D early flood-warning pipeline), AeroVision (real-time AI disaster human/object detection), "
            "Smart Guardian (IoT YOLO human + fire surveillance), Virtual Fencing & Navigation (autonomous rover geofencing), "
            "and S.O.S System (GSMA7670C + GPS NEO 6M rescue wearable). "
            "Tesseract Custom Hardware: Toroidal Propeller (low-noise aerodynamics), Custom ESP32 Flight & Telemetry "
            "Controller, Handshake (in-house NRF24L01 + STM32 Tx-Rx), Autonomous Drone Charging Station, Robotics Control "
            "Unit (STM32G070 + DRV8837), Paperweight (custom STM32 FC prototype), Stationary Gimbal calibration stand, "
            "Li-Po Battery Recycling, and Composite/Metallic Modular RC Car Chassis."
        ),
    ),
    SourceDocument(
        id="doc_vihang_achievements_patents",
        title="Vihang Club (SSGMCE) — National Competitions, Patents, Research Papers & Placements",
        category="CIRCULAR",
        institution="VIHANG_CLUB",
        language="en-IN",
        ingested_via="portal_web_scraper",
        content=(
            "Vihang Club Achievements & IPR Record (Jul 2023 – Feb 2026, ssgmce.ac.in/vihang/#/achievements): "
            "Major Competition Wins: Second Runner-Up at Techkriti IIT Kanpur (Mar 2024); 1st Prize Robo Wing at Vidyotan "
            "National Techfest, Sipna COE&T Amravati (Feb 2026); 1st Prize (Rs 51,000) at MKD Institute of Technology "
            "Nandurbar National Project Competition (Apr 2025); 1st Prize National Level Drone Racing at GCOE Jalgaon "
            "(Mar 2025); 2nd Prize MIT ADT Pune National Expo (Apr 2025); SGBAU University, State, and District Avishkar "
            "awards (2024–2025); Title Prize SVKM Dhule Hackathon (Dec 2023). "
            "Patents & Publications (governed by DOC-004 IPR Policy): 4 Published Patents — AeroVision (Nov 2025), "
            "Flood Analysis (Sep 2025), RC Plane (Apr 2025), and Data Analysis Configuration for UAV System (Sep 2024); "
            "1 Filed Patent — Seed Spreader using UAV (Apr 2024); Research Paper Published — Project Aerial Insight (Feb 2025). "
            "Career Outcomes (#/internships): 15+ internships, 15+ placements, 15+ alumni, 100% offer conversion at "
            "ideaForge, ABB India, Peppermint Robotics, IIT Kharagpur, Infosys, Torrent Power, Flash Electronics, and more."
        ),
    ),
    SourceDocument(
        id="doc_vihang_hardware_lipo_sop",
        title="Vihang Club (SSGMCE) Lab SOP & Senior Handover — Paperweight ESD Lesson, F405 & Li-Po Safety",
        category="VOICE_HANDOVER",
        institution="VIHANG_CLUB",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Vihang Club Tesseract Hardware SOP & Senior Handover (SSGMCE Shegaon): "
            "1) Smoke Stopper Mandatory: Before plugging any 4S or 6S LiPo battery into a SpeedyBee F405 or custom STM32 "
            "flight controller stack, ALWAYS connect the lab smoke stopper first — a reversed XT60 lead previously burned "
            "two ESCs before national trials. "
            "2) Paperweight Custom STM32 FC Failure Lesson: Never bench-power custom flight controller PCBs without ESD "
            "protection, clean ground planes, and continuity checks before hooking up Li-Po power. "
            "3) Li-Po Storage & Off-Campus Checkout: Follow Vihang's Li-Po Battery Recycling & Storage SOP (fireproof LiPo "
            "safe bag, storage voltage check) and DOC-001 Policy Handbook 2025-26 — off-campus drone checkout requires "
            "Captain/Operations Head sign-off and a Senior Buddy co-sign for 1st/2nd-year members."
        ),
    ),
    # --- IEEE RAS & Robotics Safety (Shared Regulator) ---
    SourceDocument(
        id="doc_ieee_ras_iso_10218",
        title="IEEE RAS Competition Safety & ISO 10218 / ISO 13482 Robot Safety Guidelines",
        category="ORDINANCE",
        institution="IEEE_ROBOTICS",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "IEEE Robotics & Automation Society (IEEE RAS) & ISO 10218 Industrial/Mobile Robot Safety: "
            "Every autonomous ground robot exceeding 5 kg or 1 m/s must include a physical red mushroom "
            "Emergency Stop (E-Stop) switch mounted on top with unobstructed access, plus a wireless "
            "dead-man kill switch that cuts actuator power within 500 ms on RF loss. Collaborative arms "
            "must enforce ISO/TS 15066 speed-and-force limiting inside human workspaces."
        ),
    ),
    SourceDocument(
        id="doc_robotics_club_handover",
        title="Campus Robotics Club Senior Handover — ROS2 Bring-Up & Li-Ion Battery Storage",
        category="VOICE_HANDOVER",
        institution="ROBOTICS_CLUB",
        language="en-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Robotics Club Senior Handover: Always verify Li-Ion / LiFePO4 packs are discharged to storage "
            "voltage (3.8V/cell) inside fire-rated ammo boxes before locking the lab. On ROS2 Humble "
            "rovers, keep RMW_IMPLEMENTATION consistent across Jetson and laptop nodes and verify hardware "
            "E-Stop cuts motor driver power while keeping compute online for log capture."
        ),
    ),
    # --- SAE India & MoRTH Road Ministry (Shared Regulator) ---
    SourceDocument(
        id="doc_sae_baja_tech_rules",
        title="SAE India BAJA / Formula Student Technical Inspection & Safety Rules",
        category="ORDINANCE",
        institution="SAE_MORTH",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "SAE India BAJA & Formula Bharat Technical Inspection Rules: Primary roll-cage members must "
            "use seamless AISI 4130 chromoly or 1018 steel tubing meeting bending stiffness and strength "
            "requirements with continuous TIG/MIG welds. Every vehicle requires two red rotary/push-pull "
            "Kill Switches (cockpit + exterior right side), a 5-point SFI/FIA harness, fire extinguisher "
            "(ABC dry chemical), and must lock all four wheels simultaneously in the dynamic Brake Test."
        ),
    ),
    SourceDocument(
        id="doc_morth_ais156_ev",
        title="MoRTH AIS-156 EV Battery Safety & Formula EV Accumulator TSAL Rules",
        category="CIRCULAR",
        institution="SAE_MORTH",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "MoRTH AIS-156 Amendment 3 & SAE EV Accumulator Rules: Electric student vehicles above 60V DC "
            "must include an Insulation Monitoring Device (IMD), Accumulator Management System (AMS) with "
            "cell-level temperature and voltage cutoffs, Tractive System Active Light (TSAL — flashing red "
            "when >60V DC active, steady green when safe), and thermal runaway propagation barriers with "
            "mandatory audio-visual warning per MoRTH AIS-156 norms."
        ),
    ),
    SourceDocument(
        id="doc_motorsports_club_handover",
        title="Campus Motorsports Club Senior Handover — BAJA Brake Bleed & Tech Scrutiny Checklist",
        category="VOICE_HANDOVER",
        institution="MOTORSPORTS_CLUB",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Motorsports Club Senior Handover (BAJA Captain): Before Technical Inspection at Pithampur, "
            "bleed both independent hydraulic brake circuits with fresh DOT 4 fluid and verify brake light "
            "triggers before pedal lock. Carry original AISI 4130 mill test certificates and weld test "
            "coupons in the TI binder or scrutineers will hold your sticker."
        ),
    ),
    # --- Indian Legal Codes (BNS / BNSS / BSA 2023 & CPC — Shared Legal Regulator) ---
    SourceDocument(
        id="doc_bns_2023_supersedes_ipc",
        title="Bharatiya Nyaya Sanhita (BNS) 2023 — Key Section Remapping Superseding IPC 1860",
        category="ORDINANCE",
        institution="BNS_BNSS_LAW",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "Bharatiya Nyaya Sanhita (BNS) 2023 (effective July 1, 2024) supersedes the Indian Penal Code (IPC) 1860 "
            "for all offences committed on or after July 1, 2024. Critical remappings every advocate must cite accurately: "
            "Murder moved from IPC Section 302 to BNS Section 103; Culpable Homicide not amounting to murder from IPC 304 "
            "to BNS Section 105; Cheating moved from IPC Section 420 to BNS Section 318 (318(4) for cheating and dishonestly "
            "inducing delivery of property); Criminal Breach of Trust moved from IPC 406 to BNS Section 316; Defamation from "
            "IPC 499/500 to BNS Section 356; Organized Crime is newly codified under BNS Section 111. Offences committed "
            "before July 1, 2024 continue under IPC 1860 per BNS Section 358 savings clause."
        ),
    ),
    SourceDocument(
        id="doc_bnss_2023_fir_bail",
        title="Bharatiya Nagarik Suraksha Sanhita (BNSS) 2023 — Zero FIR, e-FIR & Section 187 Default Bail",
        category="CIRCULAR",
        institution="BNS_BNSS_LAW",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "Bharatiya Nagarik Suraksha Sanhita (BNSS) 2023 supersedes CrPC 1973: Under BNSS Section 173, police MUST "
            "register a Zero FIR regardless of territorial jurisdiction and accept electronic FIR (e-FIR), provided the "
            "informant signs the e-FIR within 3 days for it to be taken on record. Under BNSS Section 187 (replacing CrPC "
            "Section 167), statutory default bail accrues if chargesheet is not filed within 90 days (offences punishable "
            "with death, life imprisonment, or >=10 years) or 60 days (other offences). Under BNSS Section 105, search and "
            "seizure proceedings require mandatory audio-video recording."
        ),
    ),
    SourceDocument(
        id="doc_bsa_cpc_order_vii",
        title="CPC Order VII Rule 11 (Plaint Rejection) & BSA 2023 Section 63 Electronic Evidence",
        category="ORDINANCE",
        institution="BNS_BNSS_LAW",
        language="en-IN",
        ingested_via="regulatory_corpus",
        content=(
            "Code of Civil Procedure (CPC) Order VII Rule 11: A civil plaint shall be rejected where (a) it does not "
            "disclose a cause of action, (b) relief claimed is undervalued and not corrected within court time, (c) plaint "
            "is insufficiently stamped, or (d) the suit appears from the statement in the plaint to be barred by any law "
            "(such as Limitation Act 1963 — 3 years for money recovery under Schedule Part I). Under Bharatiya Sakshya "
            "Adhiniyam (BSA) 2023 Section 63 (replacing Indian Evidence Act Section 65B), electronic records (WhatsApp chats, "
            "emails, server logs) are admissible ONLY with a mandatory Schedule Part A & Part B certificate signed by both "
            "the device owner and an expert, specifying the SHA-256 / cryptographic hash value."
        ),
    ),
    # --- Law Chambers Senior Advocate Handover (Independent Chambers Layer) ---
    SourceDocument(
        id="doc_legal_chambers_handover",
        title="Senior Advocate Chambers Handover — BNS/IPC Cutoff Date, Order VII & BSA §63 Filing Traps",
        category="VOICE_HANDOVER",
        institution="LEGAL_CHAMBERS",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Advocate Handover (Litigation Chambers): 1) Always check the FIR incident date before drafting — "
            "never cite BNS Section 318 for an offence dated before July 1, 2024 (use IPC 420 per BNS Section 358), "
            "or the High Court Registry will raise an immediate filing objection. 2) When opposing an Order VII Rule 11 "
            "application, remember courts look ONLY at plaint averments, not written-statement defences. 3) For BSA "
            "Section 63 electronic evidence, attach BOTH Part A (party) and Part B (forensic/IT expert) hash certificates "
            "at the filing stage so opposing counsel cannot get WhatsApp screenshots struck off during cross-examination."
        ),
    ),
]


CLUB_REGULATOR_NODES: list[GraphNode] = [
    GraphNode(
        id="dgca__weight_categories_uin",
        name="DGCA Weight Categories & UIN",
        type="ORDINANCE",
        institution="DGCA_DRONE_FED",
        summary="Nano <=250g, Micro >250g-2kg, Small >2-25kg. All non-Nano drones need DigitalSky UIN; 2022 Amendment exempts non-commercial Micro (<2kg) from RPC.",
        clause_ref="DGCA Drone Rules 2021/2022",
        source_doc_id="doc_dgca_drone_rules_2021",
    ),
    GraphNode(
        id="dgca__airspace_zones",
        name="DGCA Green / Yellow / Red Zones",
        type="CIRCULAR",
        institution="DGCA_DRONE_FED",
        summary="Green Zone: up to 400 ft AGL without ATC permission (200 ft at 8-12 km from airport). Yellow Zone (5-8 km): ATC approval needed. Red Zone (<5 km airport): no-fly.",
        clause_ref="DGCA Rules 19–24",
        source_doc_id="doc_dgca_airspace_zones",
        is_amendment=True,
    ),
    GraphNode(
        id="vihang__overview_divisions",
        name="Vihang Club — Avinya & Tesseract Divisions",
        type="ORDINANCE",
        institution="VIHANG_CLUB",
        summary="SSGMCE Shegaon drone R&D club (est. 2023, 23+ projects, 34+ innovators) with AVINYA (Software) & TESSERACT (Hardware) divisions, Faculty Incharge Dr. J. M. Patil, Advisor Prof. S. B. Pagrut, Capt. Pratik Khadse (Batch 2027), and DOC-001 to DOC-004 governance policies.",
        clause_ref="ssgmce.ac.in/vihang/#/ & DOC-001",
        source_doc_id="doc_vihang_club_overview",
    ),
    GraphNode(
        id="vihang__uav_ai_projects",
        name="Vihang 25 UAV, AI & Custom Hardware Projects",
        type="CIRCULAR",
        institution="VIHANG_CLUB",
        summary="16L Agriculture Drone, 5-inch FPV Racing Quad, Hybrid Solar RC Plane, Aerial Insight, Flood Analysis, AeroVision, Toroidal Propeller, ESP32 FC, Handshake NRF24L01+STM32, Autonomous Charging Station, and Li-Po Recycling.",
        clause_ref="Vihang Projects Archive (25)",
        source_doc_id="doc_vihang_uav_ai_projects",
    ),
    GraphNode(
        id="vihang__achievements_patents",
        name="Vihang Patents, Techkriti & ideaForge Alumni",
        type="CIRCULAR",
        institution="VIHANG_CLUB",
        summary="Techkriti IIT Kanpur 2nd Runner-Up, Vidyotan 1st Prize, MKD ₹51K 1st Prize, SGBAU Avishkar wins; 4 published patents (AeroVision, Flood Analysis, RC Plane, UAV Data Config) + Seed Spreader patent filed; alumni at ideaForge, ABB, Peppermint Robotics & IIT Kharagpur.",
        clause_ref="Vihang Achievements & DOC-004 IPR",
        source_doc_id="doc_vihang_achievements_patents",
    ),
    GraphNode(
        id="vihang__hardware_lipo_sop",
        name="Vihang Paperweight ESD & F405 Smoke-Stopper SOP",
        type="SENIOR_TIP",
        institution="VIHANG_CLUB",
        summary="Always connect lab smoke stopper before plugging 4S/6S LiPo into F405 or custom STM32 boards; apply Paperweight FC ESD/ground-plane lessons, Li-Po safe bags, and DOC-001 Captain/Ops checkout sign-off.",
        clause_ref="Vihang Tesseract SOP & Senior Log",
        source_doc_id="doc_vihang_hardware_lipo_sop",
    ),
    GraphNode(
        id="ieee__estop_iso_10218",
        name="IEEE RAS & ISO 10218 E-Stop",
        type="ORDINANCE",
        institution="IEEE_ROBOTICS",
        summary="Autonomous bots >5 kg or >1 m/s require physical top red E-Stop + wireless kill cutting actuators within 500 ms; cobots must follow ISO/TS 15066 force limits.",
        clause_ref="IEEE RAS / ISO 10218",
        source_doc_id="doc_ieee_ras_iso_10218",
    ),
    GraphNode(
        id="robotics_club__ros_battery_tip",
        name="ROS2 & 3.8V Battery Storage Tip",
        type="SENIOR_TIP",
        institution="ROBOTICS_CLUB",
        summary="Store Li-Ion packs at 3.8V/cell in fire-rated ammo boxes; wire hardware E-Stop to cut motor power while keeping Jetson compute online for ROS2 logs.",
        clause_ref="Robotics Senior Handover",
        source_doc_id="doc_robotics_club_handover",
    ),
    GraphNode(
        id="sae__baja_tech_inspection",
        name="SAE India BAJA Tech Inspection",
        type="ORDINANCE",
        institution="SAE_MORTH",
        summary="AISI 4130/1018 seamless roll cage, 2 red Kill Switches (cockpit + exterior right), 5-point harness, ABC extinguisher, and 4-wheel simultaneous lock in Brake Test.",
        clause_ref="SAE India BAJA Rulebook",
        source_doc_id="doc_sae_baja_tech_rules",
    ),
    GraphNode(
        id="morth__ais156_ev_tsal",
        name="MoRTH AIS-156 & EV TSAL Norms",
        type="CIRCULAR",
        institution="SAE_MORTH",
        summary="EV >60V DC requires IMD, AMS thermal/voltage cutoffs, TSAL (flashing red >60V, steady green safe), and AIS-156 Amendment 3 thermal runaway barriers & alerts.",
        clause_ref="MoRTH AIS-156 / SAE EV",
        source_doc_id="doc_morth_ais156_ev",
        is_amendment=True,
    ),
    GraphNode(
        id="motorsports__ti_binder_tip",
        name="BAJA Pithampur TI & Brake Tip",
        type="SENIOR_TIP",
        institution="MOTORSPORTS_CLUB",
        summary="Bleed dual brake circuits with fresh DOT 4 fluid before TI and carry original AISI 4130 mill test certificates + weld coupons in TI binder.",
        clause_ref="Motorsports Captain Handover",
        source_doc_id="doc_motorsports_club_handover",
    ),
    GraphNode(
        id="bns__2023_replaces_ipc",
        name="BNS 2023 Superseding IPC 1860",
        type="CIRCULAR",
        institution="BNS_BNSS_LAW",
        summary="Effective July 1, 2024: IPC 302 (Murder)->BNS §103, IPC 420 (Cheating)->BNS §318, IPC 406->BNS §316, IPC 499/500->BNS §356, Organized Crime->BNS §111. Pre-July 1, 2024 offences stay under IPC per BNS §358.",
        clause_ref="BNS 2023 (§103, §318, §358)",
        source_doc_id="doc_bns_2023_supersedes_ipc",
        is_amendment=True,
    ),
    GraphNode(
        id="bnss__zero_fir_default_bail",
        name="BNSS §173 Zero/e-FIR & §187 Bail",
        type="CIRCULAR",
        institution="BNS_BNSS_LAW",
        summary="BNSS §173 mandates Zero FIR & e-FIR (must be signed within 3 days); BNSS §187 grants default bail after 90 days (>=10 yr offences) or 60 days (others); §105 mandates audio-video recording of searches.",
        clause_ref="BNSS 2023 (§105, §173, §187)",
        source_doc_id="doc_bnss_2023_fir_bail",
        is_amendment=True,
    ),
    GraphNode(
        id="cpc__order_vii_bsa_63",
        name="CPC Order VII Rule 11 & BSA §63",
        type="ORDINANCE",
        institution="BNS_BNSS_LAW",
        summary="CPC Order VII Rule 11 rejects plaints lacking cause of action, undervalued/understamped, or barred by Limitation Act (3 yrs). BSA §63 (replacing IEA §65B) mandates Part A+B hash certificate for electronic evidence.",
        clause_ref="CPC Order VII Rule 11 & BSA §63",
        source_doc_id="doc_bsa_cpc_order_vii",
    ),
    GraphNode(
        id="legal__chambers_senior_tip",
        name="Senior Advocate Filing & Registry Traps",
        type="SENIOR_TIP",
        institution="LEGAL_CHAMBERS",
        summary="Check FIR date before citing BNS vs IPC (July 1, 2024 cutoff per §358); Order VII Rule 11 looks only at plaint averments; file BSA §63 Part A & Part B hash certificates upfront.",
        clause_ref="Senior Advocate Chambers Handover",
        source_doc_id="doc_legal_chambers_handover",
    ),
]


CLUB_REGULATOR_EDGES: list[GraphEdge] = [
    GraphEdge(
        source="dgca__airspace_zones",
        target="dgca__weight_categories_uin",
        relation="GOVERNS",
        evidence="Airspace zone permissions apply alongside UIN & RPC categories.",
    ),
    GraphEdge(
        source="vihang__uav_ai_projects",
        target="dgca__weight_categories_uin",
        relation="REQUIRES",
        evidence="Vihang Club outdoor UAV flights (Agriculture Drone, FPV Quad, Solar RC Plane) follow DGCA UIN & airspace zone rules.",
    ),
    GraphEdge(
        source="vihang__hardware_lipo_sop",
        target="vihang__overview_divisions",
        relation="GOVERNS",
        evidence="Tesseract hardware ESD, smoke-stopper, and Li-Po safety rules govern Vihang Club lab operations under DOC-001.",
    ),
    GraphEdge(
        source="vihang__achievements_patents",
        target="vihang__overview_divisions",
        relation="SUPPORTS",
        evidence="Vihang Club patents, competition awards, and ideaForge/ABB placements validate club R&D and DOC-004 IPR policies.",
    ),
    GraphEdge(
        source="morth__ais156_ev_tsal",
        target="sae__baja_tech_inspection",
        relation="APPLIES_TO",
        evidence="MoRTH AIS-156 EV thermal runaway & TSAL rules apply to electric student race vehicles.",
    ),
    GraphEdge(
        source="legal__chambers_senior_tip",
        target="bns__2023_replaces_ipc",
        relation="WARNS",
        evidence="Senior advocates warn to verify the July 1, 2024 cutoff under BNS §358 before citing BNS vs IPC sections.",
    ),
    GraphEdge(
        source="legal__chambers_senior_tip",
        target="cpc__order_vii_bsa_63",
        relation="REQUIRES",
        evidence="Chambers filing SOP requires BSA §63 Part A + Part B hash certificates upfront and plaint-only scrutiny for Order VII Rule 11.",
    ),
    GraphEdge(
        source="bnss__zero_fir_default_bail",
        target="bns__2023_replaces_ipc",
        relation="GOVERNS",
        evidence="BNSS 2023 procedural timelines govern FIR registration, investigation, and default bail for BNS 2023 offences.",
    ),
]


def ensure_club_regulators_seeded(kg: InstitutionalKnowledgeGraph) -> int:
    """Idempotently add the isolated club & external regulatory layers to the KG."""
    added = 0
    for doc in CLUB_REGULATOR_DOCS:
        if doc.id not in kg.documents:
            kg.add_document(doc)
    for node in CLUB_REGULATOR_NODES:
        if node.id not in kg.graph:
            kg.upsert_node(node)
            added += 1
    for edge in CLUB_REGULATOR_EDGES:
        kg.upsert_edge(edge)
    if added > 0:
        kg.save()
    return added
