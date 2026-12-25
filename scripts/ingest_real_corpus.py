"""Live 3-Tier University Corpus Ingestion Pipeline (UGC + IIT Madras + SSGMCE Shegaon / SGBAU).

Runs Sarvam Document AI Parse (/doc-ai/v1) with permanent SHA-256 disk caching, splits
large official regulations into clean regulatory sections, extracts Knowledge Graph entities
and edges with Sarvam 105B (reasoning_effort='none'), embeds with Token Factory
EmbeddingGemma 2 (cached on disk), and saves the unified 3-Tier Knowledge Graph.

Usage:
    PYTHONPATH=. .venv/bin/python scripts/ingest_real_corpus.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from avinya.config import settings
from avinya.graph import GraphEdge, GraphNode, InstitutionalKnowledgeGraph, SourceDocument
from avinya.sarvam import DocumentAIService, EmbeddingsService, SarvamLLMService


RAW_PDF_DIR = settings.storage_dir / "raw_pdfs"

CORPUS_MANIFEST = [
    {
        "file": "ugc_ccfup_nep2020.pdf",
        "title": "UGC NEP 2020 Curriculum & Credit Framework for UG Programmes (CCFUP)",
        "institution": "UGC",
        "category": "ORDINANCE",
        "language": "en-IN",
        "max_sections": 6,
    },
    {
        "file": "iitm_btech_ordinance_2024.pdf",
        "title": "IIT Madras B.Tech. Ordinance (2024 Batch onwards — 319th Senate)",
        "institution": "IIT_MADRAS",
        "category": "ORDINANCE",
        "language": "en-IN",
        "max_sections": 6,
    },
    {
        "file": "sgbau_ssgmce_nep_be_gazette.pdf",
        "title": "SSGMCE Shegaon / SGBAU B.E. NEP 2020 UG Direction (2024 Gazette)",
        "institution": "SSGMCE_SGBAU",
        "category": "CIRCULAR",
        "language": "en-IN",
        "max_sections": 6,
    },
    {
        "file": "sgbau_ssgmce_nep_atkt_guide.pdf",
        "title": "SSGMCE Shegaon / SGBAU NEP Credit Scheme & ATKT Progression Framework",
        "institution": "SSGMCE_SGBAU",
        "category": "ORDINANCE",
        "language": "en-IN",
        "max_sections": 6,
    },
]

# Authentic campus senior voice handovers preserved alongside the official 3-tier regulations
SENIOR_HANDOVERS = [
    SourceDocument(
        id="voice_handover_ssgmce_01",
        title="SSGMCE Senior Voice Handover #01 — Exam Cell & ATKT Submission Tip",
        category="VOICE_HANDOVER",
        institution="SSGMCE_SGBAU",
        language="mr-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (SSGMCE Shegaon Batch '25): For SGBAU ATKT carry-forward verification "
            "and medical attendance condonation forms, get your Department HOD signature first and "
            "submit directly to the SSGMCE Exam Section before 2 PM with two xerox copies of your "
            "registered medical certificate and previous semester grade card."
        ),
    ),
    SourceDocument(
        id="voice_handover_ssgmce_02",
        title="SSGMCE Vihang Club Senior Handover #02 — F405 Drone Stack & Lab Safety",
        category="VOICE_HANDOVER",
        institution="SSGMCE_SGBAU",
        language="hi-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (Vihang Club Lead, SSGMCE Shegaon): Before connecting a 4S/6S LiPo "
            "pack to the SpeedyBee F405 flight controller stack in the robotics lab, ALWAYS plug in the "
            "smoke stopper first. In 2024 a reversed XT60 lead fried two ESCs right before national trials. "
            "Off-campus gear checkout requires Lab Lead approval and a LiPo fireproof bag."
        ),
    ),
    SourceDocument(
        id="voice_handover_iitm_01",
        title="IIT Madras Senior Voice Handover #01 — Attendance & Medical Drop Workflow",
        category="VOICE_HANDOVER",
        institution="IIT_MADRAS",
        language="en-IN",
        ingested_via="saaras_v4_stt",
        content=(
            "Senior Handover (IIT Madras B.Tech Senior): If you miss classes due to illness, visit the "
            "IITM Institute Hospital immediately so your medical leave is officially certified on record "
            "before the Attendance Condonation / W-grade deadline; external clinic slips alone are not "
            "accepted without Institute Hospital endorsement."
        ),
    ),
]


def chunk_markdown(md_text: str, max_sections: int = 6, chunk_chars: int = 7500) -> list[str]:
    """Split OCR Markdown cleanly on headings/paragraphs into bounded regulatory sections."""
    text = re.sub(r"\n{3,}", "\n\n", md_text).strip()
    if not text:
        return []
    blocks = re.split(r"(?m)(?=^#{1,3}\s+)", text)
    chunks: list[str] = []
    buf = ""
    for blk in blocks:
        blk = blk.strip()
        if not blk:
            continue
        if len(buf) + len(blk) + 2 <= chunk_chars:
            buf = f"{buf}\n\n{blk}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = blk[:chunk_chars]
    if buf:
        chunks.append(buf)

    # Evenly sample across the full document if very long so we capture intro, core rules & annexures
    if len(chunks) <= max_sections:
        return chunks
    step = (len(chunks) - 1) / (max_sections - 1)
    indices = sorted({round(i * step) for i in range(max_sections)})
    return [chunks[i] for i in indices]


def main() -> None:
    if not settings.is_live:
        print("[ERROR] Set SARVAM_API_KEY in .env before running real corpus OCR & KG ingestion.")
        raise SystemExit(1)

    doc_ai = DocumentAIService()
    llm = SarvamLLMService()
    embeddings = EmbeddingsService()

    kg_path = settings.storage_dir / "knowledge_graph.json"
    kg = InstitutionalKnowledgeGraph(kg_path, embeddings=embeddings)
    telemetry: list[dict[str, Any]] = []

    print("=== AVINYA 3-TIER LIVE OCR -> KNOWLEDGE GRAPH INGESTION ===")
    for item in CORPUS_MANIFEST:
        pdf_path = RAW_PDF_DIR / item["file"]
        if not pdf_path.exists():
            print(f"[SKIP] Missing {pdf_path}")
            continue

        t0 = time.monotonic()
        print(f"\n[OCR] {item['institution']} | {item['file']} ...")
        parsed = doc_ai.parse_file(
            file_bytes=pdf_path.read_bytes(),
            filename=pdf_path.name,
            content_type="application/pdf",
            language=item["language"],
            use_cache=True,
        )
        ocr_ms = int((time.monotonic() - t0) * 1000)
        print(
            f"  -> Document AI OK ({ocr_ms}ms, cache={parsed.from_cache}, job={parsed.job_id}) "
            f"| {len(parsed.markdown):,} chars extracted"
        )

        sections = chunk_markdown(parsed.markdown, max_sections=item["max_sections"])
        print(f"  -> Split into {len(sections)} regulatory sections for Sarvam 105B KG extraction")

        total_nodes = 0
        total_edges = 0
        for sec_idx, sec_text in enumerate(sections, start=1):
            sec_title = f"{item['title']} [Part {sec_idx}/{len(sections)}]"
            t_kg = time.monotonic()
            try:
                extracted = llm.extract_knowledge_graph(sec_text, doc_title=sec_title)
            except Exception as exc:
                print(f"     [WARN] Part {sec_idx} extraction error: {exc}")
                continue
            kg_ms = int((time.monotonic() - t_kg) * 1000)

            # Namespace IDs with institution prefix to avoid cross-campus collisions
            inst_prefix = item["institution"].lower()
            id_map: dict[str, str] = {}
            for ent in extracted.get("entities", []):
                raw_id = re.sub(r"[^a-z0-9_]+", "_", str(ent.get("id") or ent.get("name", "")).lower()).strip("_")
                if not raw_id:
                    continue
                scoped_id = f"{inst_prefix}__{raw_id}"[:64]
                id_map[raw_id] = scoped_id
                ent["id"] = scoped_id
                if not ent.get("clause_ref"):
                    ent["clause_ref"] = f"{item['institution']} · Part {sec_idx}"

            for rel in extracted.get("relations", []):
                s_raw = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("source", "")).lower()).strip("_")
                t_raw = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("target", "")).lower()).strip("_")
                rel["source"] = id_map.get(s_raw, f"{inst_prefix}__{s_raw}"[:64])
                rel["target"] = id_map.get(t_raw, f"{inst_prefix}__{t_raw}"[:64])

            doc = SourceDocument(
                id=f"{inst_prefix}_{Path(item['file']).stem}_p{sec_idx}",
                title=sec_title,
                category=item["category"],
                institution=item["institution"],
                language=item["language"],
                content=sec_text,
                ingested_via="document_ai_ocr",
            )
            stats = kg.merge_extracted_subgraph(doc, extracted)
            total_nodes += stats["nodes_added"]
            total_edges += stats["edges_added"]
            print(
                f"     Part {sec_idx}/{len(sections)}: +{stats['nodes_added']} nodes, "
                f"+{stats['edges_added']} edges ({kg_ms}ms)"
            )

        telemetry.append(
            {
                "institution": item["institution"],
                "file": item["file"],
                "ocr_ms": ocr_ms,
                "from_cache": parsed.from_cache,
                "ocr_job_id": parsed.job_id,
                "extracted_chars": len(parsed.markdown),
                "sections_processed": len(sections),
                "nodes_added": total_nodes,
                "edges_added": total_edges,
            }
        )

    # Merge permanent Graduating Senior Voice Handovers
    print("\n[HANDOVERS] Extracting Senior Voice Handovers into 3-Tier Graph...")
    for hdoc in SENIOR_HANDOVERS:
        extracted = llm.extract_knowledge_graph(hdoc.content, doc_title=hdoc.title)
        inst_prefix = hdoc.institution.lower()
        id_map = {}
        for ent in extracted.get("entities", []):
            raw_id = re.sub(r"[^a-z0-9_]+", "_", str(ent.get("id") or ent.get("name", "")).lower()).strip("_")
            if not raw_id:
                continue
            scoped_id = f"{inst_prefix}__{raw_id}"[:64]
            id_map[raw_id] = scoped_id
            ent["id"] = scoped_id
            ent["type"] = "SENIOR_TIP"
        for rel in extracted.get("relations", []):
            s_raw = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("source", "")).lower()).strip("_")
            t_raw = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("target", "")).lower()).strip("_")
            rel["source"] = id_map.get(s_raw, f"{inst_prefix}__{s_raw}"[:64])
            rel["target"] = id_map.get(t_raw, f"{inst_prefix}__{t_raw}"[:64])
        stats = kg.merge_extracted_subgraph(hdoc, extracted)
        print(f"  -> {hdoc.title}: +{stats['nodes_added']} nodes, +{stats['edges_added']} edges")

    # Pre-warm and cache EmbeddingGemma 2 vectors for every node & document
    print("\n[EMBEDDINGS] Pre-computing & caching EmbeddingGemma 2 vectors for all nodes & docs...")
    t_emb = time.monotonic()
    kg._ensure_node_index()
    kg._ensure_doc_index()
    print(f"  -> Embeddings cached in {int((time.monotonic()-t_emb)*1000)}ms")

    kg.published = True
    kg.save()

    report_path = settings.storage_dir / "ingestion_telemetry.json"
    report_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    print("\n=== 3-TIER KNOWLEDGE GRAPH READY ===")
    print(f"Total Documents : {len(kg.documents)}")
    print(f"Total Nodes     : {kg.graph.number_of_nodes()}")
    print(f"Total Edges     : {kg.graph.number_of_edges()}")
    by_inst: dict[str, int] = {}
    for _, d in kg.graph.nodes(data=True):
        inst = d.get("institution", "UNKNOWN")
        by_inst[inst] = by_inst.get(inst, 0) + 1
    print(f"Nodes by Tier   : {by_inst}")
    print(f"Saved Graph     : {kg_path}")
    print(f"Saved Telemetry : {report_path}")


if __name__ == "__main__":
    main()
