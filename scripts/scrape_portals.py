"""Scrape live public regulatory pages for Tier 1 (UGC), Tier 2 (IIT Madras), and Tier 3 (SGBAU / SSGMCE).

Respects robots.txt and strictly stops on Cloudflare/anti-bot gates (never bypasses them).
Clean HTML text is indexed directly (₹0 OCR credits), KG entities are extracted via Sarvam 105B,
and EmbeddingGemma 2 vectors are cached on disk.

Usage:
    PYTHONPATH=. .venv/bin/python scripts/scrape_portals.py
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from avinya.config import settings
from avinya.graph import InstitutionalKnowledgeGraph, SourceDocument
from avinya.sarvam import EmbeddingsService, SarvamLLMService
from avinya.scraper import PortalScraperService


TARGETS = [
    # Tier 1: Official UGC (National Regulatory Layer)
    {
        "institution": "UGC",
        "category": "ORDINANCE",
        "title": "UGC Official Regulations & Statutory Guidelines Portal",
        "url": "https://www.ugc.gov.in/regulations",
    },
    {
        "institution": "UGC",
        "category": "CIRCULAR",
        "title": "UGC Student Corner — Scholarships, Grievances & Anti-Ragging",
        "url": "https://www.ugc.gov.in/Home/student_Corner",
    },
    {
        "institution": "UGC",
        "category": "ORDINANCE",
        "title": "UGC National Credit Framework (NCrF) Key Initiative",
        "url": "https://www.ugc.gov.in/KeyInitiative?ID=zTPDjUIHVSxLuFL/Kq4EXA==",
    },
    # Tier 2: Official IIT Madras (Premier Institute Layer)
    {
        "institution": "IIT_MADRAS",
        "category": "ORDINANCE",
        "title": "IIT Madras Academic Fees Structure & Payment Rules",
        "url": "https://www.iitm.ac.in/academics/academic-services/fees",
    },
    {
        "institution": "IIT_MADRAS",
        "category": "ORDINANCE",
        "title": "IIT Madras Scholarships & Financial Assistance Rules",
        "url": "https://www.iitm.ac.in/academics/academic-services/scholarships-and-financial-assistance",
    },
    {
        "institution": "IIT_MADRAS",
        "category": "ORDINANCE",
        "title": "IIT Madras Academic Calendar & Schedule Rules",
        "url": "https://www.iitm.ac.in/academics/academic-calendar",
    },
    {
        "institution": "IIT_MADRAS",
        "category": "LAB_SOP",
        "title": "IIT Madras Hostel Life & Campus Residence Rules",
        "url": "https://www.iitm.ac.in/campus-life/hostel-life",
    },
    # Tier 3: SSGMCE Shegaon & Affiliating University SGBAU Amravati
    {
        "institution": "SSGMCE_SGBAU",
        "category": "CIRCULAR",
        "title": "SSGMCE Shegaon Official Academic Rules Portal",
        "url": "https://www.ssgmce.ac.in/academics/rules",
    },
    {
        "institution": "SSGMCE_SGBAU",
        "category": "CIRCULAR",
        "title": "SGBAU Amravati (SSGMCE Affiliating Univ) Examination Notices & Circulars",
        "url": "https://www.sgbau.ac.in/Examination/ExamNoticeUpload.aspx",
    },
    {
        "institution": "SSGMCE_SGBAU",
        "category": "ORDINANCE",
        "title": "SGBAU Amravati Examination Forms, Schedules & Rules",
        "url": "https://www.sgbau.ac.in/Examination/formandschedules.aspx",
    },
]


def main() -> None:
    scraper = PortalScraperService()
    llm = SarvamLLMService()
    embeddings = EmbeddingsService()
    kg_path = settings.storage_dir / "knowledge_graph.json"
    kg = InstitutionalKnowledgeGraph(kg_path, embeddings=embeddings)
    kg.load()

    cache_dir = settings.storage_dir / "web_scrape_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    report: list[dict[str, Any]] = []

    print("=== AVINYA ETHICAL 3-TIER PORTAL WEB SCRAPER (UGC · IIT MADRAS · SSGMCE/SGBAU) ===")
    for idx, t in enumerate(TARGETS, start=1):
        t0 = time.monotonic()
        page = scraper.scrape_url(t["url"])
        scrape_ms = int((time.monotonic() - t0) * 1000)

        if page.blocked_reason:
            print(f"[{t['institution']:12s}] SKIP/BLOCKED ({scrape_ms}ms) {t['url']}\n   -> {page.blocked_reason}")
            report.append({"institution": t["institution"], "url": t["url"], "status": "blocked_or_spa", "reason": page.blocked_reason})
            continue

        slug = re.sub(r"[^a-z0-9]+", "_", t["title"].lower()).strip("_")[:48]
        (cache_dir / f"{t['institution'].lower()}__{slug}.md").write_text(
            f"# {page.title}\nSource URL: {page.url}\n\n{page.text}", encoding="utf-8"
        )

        # Extract KG entities & merge cleanly into our 3-tier graph
        doc_id = f"{t['institution'].lower()}__web_{idx:02d}_{slug[:24]}"
        doc = SourceDocument(
            id=doc_id,
            title=f"{t['title']} (Web Scrape)",
            category=t["category"],
            institution=t["institution"],
            language="en-IN",
            content=f"Source URL: {page.url}\n\n{page.text[:9000]}",
            ingested_via="portal_web_scraper",
        )

        nodes_added = 0
        edges_added = 0
        if settings.is_live:
            try:
                extracted = llm.extract_knowledge_graph(page.text[:9000], doc_title=t["title"])
                inst_prefix = t["institution"].lower()
                id_map = {}
                for ent in extracted.get("entities", []):
                    raw_id = re.sub(r"[^a-z0-9_]+", "_", str(ent.get("id") or ent.get("name", "")).lower()).strip("_")
                    if not raw_id:
                        continue
                    scoped = f"{inst_prefix}__web{idx}_{raw_id}"[:64]
                    id_map[raw_id] = scoped
                    ent["id"] = scoped
                    if not ent.get("clause_ref"):
                        ent["clause_ref"] = f"{t['institution']} Web ({urlparse_host(page.url)})"
                for rel in extracted.get("relations", []):
                    s = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("source", "")).lower()).strip("_")
                    tg = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("target", "")).lower()).strip("_")
                    rel["source"] = id_map.get(s, f"{inst_prefix}__web{idx}_{s}"[:64])
                    rel["target"] = id_map.get(tg, f"{inst_prefix}__web{idx}_{tg}"[:64])
                stats = kg.merge_extracted_subgraph(doc, extracted)
                nodes_added = stats["nodes_added"]
                edges_added = stats["edges_added"]
            except Exception as exc:
                kg.add_document(doc)
                print(f"   [WARN] KG extraction skipped for {t['title']}: {exc}")
        else:
            kg.add_document(doc)

        print(
            f"[{t['institution']:12s}] OK ({scrape_ms}ms) | {len(page.text):,} chars | "
            f"+{nodes_added} nodes, +{edges_added} edges | {len(page.discovered_pdfs)} PDFs linked -> {t['title']}"
        )
        report.append(
            {
                "institution": t["institution"],
                "title": t["title"],
                "url": page.url,
                "status": "indexed",
                "chars": len(page.text),
                "nodes_added": nodes_added,
                "edges_added": edges_added,
                "discovered_pdfs": len(page.discovered_pdfs),
            }
        )

    print("\n[EMBEDDINGS] Updating EmbeddingGemma 2 disk cache for newly scraped pages...")
    kg._ensure_node_index()
    kg._ensure_doc_index()
    kg.published = True
    kg.save()

    rep_path = settings.storage_dir / "web_scrape_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    by_inst: dict[str, int] = {}
    for _, d in kg.graph.nodes(data=True):
        inst = d.get("institution", "UNKNOWN")
        by_inst[inst] = by_inst.get(inst, 0) + 1

    print(
        f"\n=== SCRAPE & INDEX COMPLETE ===\n"
        f"Total Chunks/Docs : {len(kg.documents)}\n"
        f"Total KG Nodes    : {kg.graph.number_of_nodes()} ({by_inst})\n"
        f"Total KG Edges    : {kg.graph.number_of_edges()}\n"
        f"Saved Report      : {rep_path}"
    )


def urlparse_host(u: str) -> str:
    from urllib.parse import urlparse
    return urlparse(u).netloc


if __name__ == "__main__":
    main()
