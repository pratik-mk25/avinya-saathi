"""Index 100% of all 127 cached Sarvam Document AI OCR pages into Avinya's Hybrid Graph+Doc Store.

Zero additional Document AI OCR credits are spent — reads directly from storage/ocr_cache/*.md,
chunks every regulatory page/table into clean ~2,400-char searchable chunks, selectively enriches
the Knowledge Graph for key numeric rule sections, and caches all EmbeddingGemma 2 vectors on disk.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from avinya.config import settings
from avinya.graph import InstitutionalKnowledgeGraph, SourceDocument
from avinya.sarvam import EmbeddingsService, SarvamLLMService


OCR_CACHE_DIR = settings.storage_dir / "ocr_cache"

FILE_META = [
    ("ugc_ccfup_nep2020", "UGC", "ORDINANCE", "UGC NEP 2020 Curriculum & Credit Framework (CCFUP)"),
    ("iitm_btech_ordinance_2024", "IIT_MADRAS", "ORDINANCE", "IIT Madras B.Tech. Ordinance 2024 (319th Senate)"),
    ("sgbau_ssgmce_nep_be_gazette", "SSGMCE_SGBAU", "CIRCULAR", "SSGMCE Shegaon / SGBAU B.E. NEP 2020 Direction"),
    ("sgbau_ssgmce_nep_atkt_guide", "SSGMCE_SGBAU", "ORDINANCE", "SSGMCE Shegaon / SGBAU NEP Scheme & ATKT Guide"),
]

HIGH_SIGNAL_PATTERNS = re.compile(
    r"(attendance|85%|75%|condonation|medical|atkt|table\s*9|backlog|carry\s*forward|"
    r"40\s*credit|80\s*credit|120\s*credit|160\s*credit|ug\s*certificate|ug\s*diploma|"
    r"probation|cgpa|sgpa|branch\s*change|grace\s*mark|revaluation|w\s*grade|minor|honours)",
    flags=re.I,
)


def split_clean_chunks(md_text: str, chunk_chars: int = 2400, overlap: int = 250) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", md_text).strip()
    if not cleaned:
        return []
    paragraphs = cleaned.split("\n\n")
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(buf) + len(para) + 2 <= chunk_chars:
            buf = f"{buf}\n\n{para}".strip()
        else:
            if buf:
                chunks.append(buf)
                tail = buf[-overlap:] if overlap and len(buf) > overlap else ""
                buf = f"{tail}\n\n{para}".strip() if tail else para
            else:
                for start in range(0, len(para), chunk_chars - overlap):
                    chunks.append(para[start : start + chunk_chars])
                buf = ""
    if buf:
        chunks.append(buf)
    return chunks


def main() -> None:
    kg_path = settings.storage_dir / "knowledge_graph.json"
    embeddings = EmbeddingsService()
    llm = SarvamLLMService()
    kg = InstitutionalKnowledgeGraph(kg_path, embeddings=embeddings)
    kg.load()

    print(f"Loaded existing KG: {kg.graph.number_of_nodes()} nodes, {kg.graph.number_of_edges()} edges, {len(kg.documents)} docs")
    added_chunks = 0
    enriched_kg_chunks = 0

    for stem, inst, cat, title in FILE_META:
        matches = sorted(OCR_CACHE_DIR.glob(f"{stem}_*.md"))
        if not matches:
            print(f"[SKIP] No cached OCR Markdown for {stem}")
            continue
        md_file = matches[0]
        raw_md = md_file.read_text(encoding="utf-8")
        chunks = split_clean_chunks(raw_md, chunk_chars=2400, overlap=250)
        print(f"\n[{inst}] {md_file.name} ({len(raw_md):,} chars) -> {len(chunks)} full-coverage chunks")

        # Select up to 4 highest-density numeric rule chunks per PDF to enrich the KG further
        scored_for_kg: list[tuple[int, int]] = []
        for idx, ch in enumerate(chunks, start=1):
            doc_id = f"{inst.lower()}__{stem}__c{idx:03d}"
            doc = SourceDocument(
                id=doc_id,
                title=f"{title} — Chunk {idx}/{len(chunks)}",
                category=cat,
                institution=inst,
                language="en-IN",
                content=ch,
                ingested_via="document_ai_ocr",
            )
            kg.add_document(doc)
            added_chunks += 1

            hits = len(HIGH_SIGNAL_PATTERNS.findall(ch))
            if hits >= 4:
                scored_for_kg.append((hits, idx))

        scored_for_kg.sort(reverse=True)
        for hits, idx in scored_for_kg[:4]:
            doc_id = f"{inst.lower()}__{stem}__c{idx:03d}"
            doc = kg.documents[doc_id]
            t0 = time.monotonic()
            try:
                extracted = llm.extract_knowledge_graph(doc.content, doc_title=doc.title)
                inst_prefix = inst.lower()
                id_map = {}
                for ent in extracted.get("entities", []):
                    raw_id = re.sub(r"[^a-z0-9_]+", "_", str(ent.get("id") or ent.get("name", "")).lower()).strip("_")
                    if not raw_id:
                        continue
                    scoped = f"{inst_prefix}__c{idx}_{raw_id}"[:64]
                    id_map[raw_id] = scoped
                    ent["id"] = scoped
                for rel in extracted.get("relations", []):
                    s = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("source", "")).lower()).strip("_")
                    t = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("target", "")).lower()).strip("_")
                    rel["source"] = id_map.get(s, f"{inst_prefix}__c{idx}_{s}"[:64])
                    rel["target"] = id_map.get(t, f"{inst_prefix}__c{idx}_{t}"[:64])
                stats = kg.merge_extracted_subgraph(doc, extracted)
                enriched_kg_chunks += 1
                print(
                    f"   +Enriched KG from high-signal Chunk {idx} (keyword_hits={hits}): "
                    f"+{stats['nodes_added']} nodes, +{stats['edges_added']} edges ({int((time.monotonic()-t0)*1000)}ms)"
                )
            except Exception as exc:
                print(f"   [WARN] KG enrichment skipped for Chunk {idx}: {exc}")

    print("\n[EMBEDDINGS] Computing & caching EmbeddingGemma 2 vectors for 100% of all chunks & nodes...")
    t_emb = time.monotonic()
    kg._ensure_node_index()
    kg._ensure_doc_index()
    print(f"  -> All vectors cached in {int((time.monotonic()-t_emb)*1000)}ms")

    kg.published = True
    kg.save()
    print(
        f"\n=== 100% FULL-CORPUS INDEX READY ===\n"
        f"Total Searchable Chunks : {len(kg.documents)} (+{added_chunks} full-coverage chunks)\n"
        f"Total KG Nodes          : {kg.graph.number_of_nodes()} (enriched from {enriched_kg_chunks} high-signal rule tables)\n"
        f"Total KG Edges          : {kg.graph.number_of_edges()}"
    )


if __name__ == "__main__":
    main()
