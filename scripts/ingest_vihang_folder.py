"""Ingest all 6 non-self-declaration Vihang Club PDFs from 'vihang docs/' via auto-chunked Document AI."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np

from avinya.config import settings
from avinya.graph import InstitutionalKnowledgeGraph, SourceDocument
from avinya.sarvam.document_ai import DocumentAIService
from avinya.sarvam.embeddings import EmbeddingsService
from avinya.sarvam.llm import SarvamLLMService


FOLDER = Path("/home/pratu/Downloads/avinya-saathi/vihang docs")

TARGET_PDFS = [
    ("onepagereport.pdf", "vihang_onepage", "Vihang Club — One-Page Project Reports Compendium", "CIRCULAR"),
    ("internship and placement.pdf", "vihang_placements", "Vihang Club — Internships & Placements Record", "CIRCULAR"),
    ("DOC-20261002-WA0001..pdf", "vihang_doc_wa0001", "Vihang Club — Official Club Document (WA0001)", "ORDINANCE"),
    ("Accounts.pdf", "vihang_accounts", "Vihang Club — Accounts & Fund Utilization Record", "ORDINANCE"),
    ("Result analysis. Drone club.pdf", "vihang_results", "Vihang Club — Academic Result Analysis", "CIRCULAR"),
    ("patent file.pdf", "vihang_patent_full", "Vihang Club — Complete Patent Filings & Specifications", "ORDINANCE"),
]


def _chunk_markdown(md: str, max_chars: int = 3600) -> list[str]:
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
    assert settings.is_live, "SARVAM_API_KEY required in .env!"
    doc_ai = DocumentAIService()
    llm = SarvamLLMService()
    emb = EmbeddingsService()
    kg = InstitutionalKnowledgeGraph(settings.storage_dir / "knowledge_graph.json", embeddings=emb)
    assert kg.load(), "Existing knowledge_graph.json not found!"

    before_nodes = kg.graph.number_of_nodes()
    before_docs = len(kg.documents)

    for filename, prefix, title, category in TARGET_PDFS:
        path = FOLDER / filename
        if not path.exists():
            print(f"[SKIP] Missing {filename}")
            continue

        t0 = time.monotonic()
        print(f"\n=== Processing {filename} ({path.stat().st_size / (1024*1024):.1f} MB) ===", flush=True)
        try:
            ocr = doc_ai.parse_file(
                file_bytes=path.read_bytes(),
                filename=filename,
                content_type="application/pdf",
                language="en-IN",
            )
            elapsed = time.monotonic() - t0
            md = ocr.markdown.strip()
            print(f"[OCR OK] {filename}: {len(md)} chars in {elapsed:.1f}s (cached={ocr.from_cache})", flush=True)
        except Exception as exc:
            print(f"[OCR ERR] {filename}: {exc}", flush=True)
            continue

        chunks = _chunk_markdown(md, max_chars=3600)
        # Keep up to 25 well-spaced full-text chunks per mega-PDF so KG stays snappy & under Vercel limits
        if len(chunks) > 25:
            step = len(chunks) / 25.0
            chunks = [chunks[int(i * step)] for i in range(25)]
        print(f"  -> Indexing {len(chunks)} chunks & extracting KG entities (top 4 chunks) into VIHANG_CLUB", flush=True)

        added_n = 0
        added_e = 0
        for idx, chunk in enumerate(chunks, 1):
            doc_id = f"{prefix}_s{idx:02d}"
            sdoc = SourceDocument(
                id=doc_id,
                title=f"{title} (Part {idx}/{len(chunks)})",
                category=category,
                institution="VIHANG_CLUB",
                language="en-IN",
                ingested_via="sarvam_document_ai_parse",
                content=chunk,
            )
            kg.add_document(sdoc)
            if idx <= 4:
                try:
                    extracted = llm.extract_knowledge_graph(text=chunk, doc_title=sdoc.title)
                    st = kg.merge_extracted_subgraph(sdoc, extracted)
                    added_n += st["nodes_added"]
                    added_e += st["edges_added"]
                except Exception as exc:
                    print(f"  [KG WARN] {doc_id}: {exc}", flush=True)
        kg.save()
        print(f"  -> Saved {filename}: +{added_n} nodes, +{added_e} edges, +{len(chunks)} docs", flush=True)

    # Pre-warm embeddings & refresh compact float16 NPZ cache
    print("\n[EMBED] Computing Token Factory embeddinggemma-2 vectors for new VIHANG_CLUB items...", flush=True)
    kg._node_matrix = None
    kg._doc_matrix = None
    kg._ensure_node_index()
    kg._ensure_doc_index()

    cache_json = settings.storage_dir / "embeddings_cache.json"
    if cache_json.exists():
        raw_cache = json.loads(cache_json.read_text(encoding="utf-8"))
        keys = np.array(list(raw_cache.keys()), dtype="<U32")
        vecs = np.array([raw_cache[k] for k in keys], dtype=np.float16)
        np.savez_compressed(settings.storage_dir / "embeddings_cache.npz", keys=keys, vectors=vecs)
        print(f"[NPZ] Updated embeddings_cache.npz: {len(keys)} vectors ({(settings.storage_dir / 'embeddings_cache.npz').stat().st_size/1024:.1f} KB)", flush=True)

    vsnap = kg.snapshot(allowed_namespaces={"VIHANG_CLUB"})
    print(
        f"\nALL 6 VIHANG PDFs COMPLETE! VIHANG_CLUB: {vsnap['node_count']} nodes, {vsnap['edge_count']} edges, {vsnap['document_count']} docs",
        flush=True,
    )
    print(
        f"TOTAL PLATFORM KG: {before_nodes} -> {kg.graph.number_of_nodes()} nodes, "
        f"{kg.graph.number_of_edges()} edges, {before_docs} -> {len(kg.documents)} docs",
        flush=True,
    )


if __name__ == "__main__":
    main()
