"""Ingest Vihang Club (SSGMCE Shegaon) official PDFs into the isolated VIHANG_CLUB workspace.

Uses Sarvam Document AI Parse (cached by SHA-256 in storage/ocr_cache/), Sarvam 105B
(reasoning_effort='none' + JSON mode) for Knowledge Graph extraction, full-page chunk indexing,
and Token Factory EmbeddingGemma 2 (updating compact storage/embeddings_cache.npz).
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

import numpy as np

from avinya.config import settings
from avinya.graph import InstitutionalKnowledgeGraph, SourceDocument
from avinya.sarvam.document_ai import DocumentAIService
from avinya.sarvam.embeddings import EmbeddingsService
from avinya.sarvam.llm import SarvamLLMService


DOWNLOADS = Path("/home/pratu/.gemini/antigravity/brain/2ddd42b7-4929-463f-8750-8f40efeeac19/browser_sandbox/downloads")
RAW_DIR = settings.storage_dir / "raw_pdfs"

VIHANG_PDFS = [
    {
        "src": DOWNLOADS / "club_policy.pdf",
        "dest_name": "vihang_club_policy_2025_26.pdf",
        "doc_id_prefix": "vihang_doc001_policy",
        "title": "Vihang Club DOC-001 — Policy Handbook 2025-26 (SSGMCE Shegaon)",
        "category": "ORDINANCE",
    },
    {
        "src": DOWNLOADS / "Project_Brief_Report.pdf",
        "dest_name": "vihang_project_brief_report.pdf",
        "doc_id_prefix": "vihang_doc003_projects",
        "title": "Vihang Club DOC-003 — Project Summary Sheet & Brief Report (SSGMCE)",
        "category": "CIRCULAR",
    },
    {
        "src": DOWNLOADS / "All_in_one_patent_1_.pdf",
        "dest_name": "vihang_patents_and_copyright.pdf",
        "doc_id_prefix": "vihang_doc004_patents",
        "title": "Vihang Club DOC-004 — Patent & Copyright IPR Compendium (SSGMCE)",
        "category": "ORDINANCE",
    },
]


def _chunk_markdown(md: str, max_chars: int = 3200) -> list[str]:
    parts = [p.strip() for p in re.split(r"\n{2,}", md) if p.strip()]
    chunks: list[str] = []
    buf = ""
    for p in parts:
        if len(buf) + len(p) + 2 <= max_chars:
            buf = f"{buf}\n\n{p}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = p[:max_chars]
    if buf:
        chunks.append(buf)
    return chunks


def main() -> None:
    assert settings.is_live, "SARVAM_API_KEY required in .env for Document AI OCR!"
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    doc_ai = DocumentAIService()
    llm = SarvamLLMService()
    emb = EmbeddingsService()
    kg = InstitutionalKnowledgeGraph(settings.storage_dir / "knowledge_graph.json", embeddings=emb)
    assert kg.load(), "Existing knowledge_graph.json not found!"

    before_nodes = kg.graph.number_of_nodes()
    before_docs = len(kg.documents)

    total_nodes_added = 0
    total_edges_added = 0
    total_chunks_added = 0

    for item in VIHANG_PDFS:
        src = item["src"]
        dest = RAW_DIR / item["dest_name"]
        if src.exists() and not dest.exists():
            shutil.copy2(src, dest)
        assert dest.exists(), f"Missing PDF: {dest}"

        t0 = time.monotonic()
        raw_bytes = dest.read_bytes()
        ocr = doc_ai.parse_file(
            file_bytes=raw_bytes,
            filename=dest.name,
            content_type="application/pdf",
            language="en-IN",
        )
        ocr_s = time.monotonic() - t0
        md = ocr.markdown.strip()
        print(f"[OCR] {dest.name}: {len(md)} chars in {ocr_s:.1f}s (cached={ocr.from_cache})")

        chunks = _chunk_markdown(md, max_chars=3200)
        print(f"  -> Splitting into {len(chunks)} searchable full-text chunks for VIHANG_CLUB")

        for idx, chunk in enumerate(chunks, 1):
            doc_id = f"{item['doc_id_prefix']}_p{idx:02d}"
            sdoc = SourceDocument(
                id=doc_id,
                title=f"{item['title']} (Section {idx}/{len(chunks)})",
                category=item["category"],
                institution="VIHANG_CLUB",
                language="en-IN",
                ingested_via="sarvam_document_ai_parse",
                content=chunk,
            )
            kg.add_document(sdoc)
            total_chunks_added += 1

            # Extract KG entities/relations on up to 6 key chunks per PDF (fast & credit-efficient)
            if idx <= 6:
                try:
                    extracted = llm.extract_knowledge_graph(
                        text=chunk,
                        doc_title=sdoc.title,
                    )
                    stats = kg.merge_extracted_subgraph(sdoc, extracted)
                    total_nodes_added += stats["nodes_added"]
                    total_edges_added += stats["edges_added"]
                except Exception as exc:
                    print(f"  [WARN] KG extraction skipped for {doc_id}: {exc}")

    kg.save()

    # Pre-warm Token Factory embeddinggemma-2 embeddings for all new VIHANG_CLUB nodes & docs
    kg._node_matrix = None
    kg._doc_matrix = None
    kg._ensure_node_index()
    kg._ensure_doc_index()

    # Rebuild compact float16 storage/embeddings_cache.npz so Vercel cold starts stay ₹0!
    cache_json = settings.storage_dir / "embeddings_cache.json"
    if cache_json.exists():
        raw_cache = json.loads(cache_json.read_text(encoding="utf-8"))
        keys = np.array(list(raw_cache.keys()), dtype="<U32")
        vecs = np.array([raw_cache[k] for k in keys], dtype=np.float16)
        np.savez_compressed(settings.storage_dir / "embeddings_cache.npz", keys=keys, vectors=vecs)
        print(f"[NPZ] Updated embeddings_cache.npz: {len(keys)} vectors ({(settings.storage_dir / 'embeddings_cache.npz').stat().st_size/1024:.1f} KB)")

    vihang_snap = kg.snapshot(allowed_namespaces={"VIHANG_CLUB"})
    print(
        f"\nDONE! VIHANG_CLUB now has {vihang_snap['node_count']} local nodes, "
        f"{vihang_snap['edge_count']} edges, {vihang_snap['document_count']} real docs!"
    )
    print(
        f"Total KG: {before_nodes} -> {kg.graph.number_of_nodes()} nodes (+{total_nodes_added}), "
        f"{kg.graph.number_of_edges()} edges (+{total_edges_added}), "
        f"{before_docs} -> {len(kg.documents)} docs (+{total_chunks_added})"
    )


if __name__ == "__main__":
    main()
