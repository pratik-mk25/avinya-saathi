"""Live Behind-the-Scenes Eval Runner: Avinya v2 Hybrid GraphRAG vs. Naive Vector RAG.

Evaluates on real Sarvam-OCR'd UGC + IIT Madras + SSGMCE Shegaon (SGBAU) regulations using
live Sarvam Prism (sarvam-prism) Faithfulness & Relevance probabilities, exact multi-hop
fact recall, and latency telemetry.

Usage:
    PYTHONPATH=. .venv/bin/python evals/run_live_evals.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from avinya.config import settings
from avinya.pipeline import AvinyaPipeline


DATASET_PATH = Path(__file__).resolve().parent / "real_corpus_evals.json"


def _fact_recall(text: str, required_facts: list[str]) -> float:
    if not required_facts:
        return 1.0 if not text.strip() else 0.0
    lower = text.lower()
    hits = sum(1 for f in required_facts if f.lower() in lower)
    return hits / len(required_facts)


def main() -> None:
    if not settings.is_live:
        print("[ERROR] Set SARVAM_API_KEY in .env to run live Sarvam Prism evaluations.")
        raise SystemExit(1)

    pipeline = AvinyaPipeline()
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    v2_recalls: list[float] = []
    naive_recalls: list[float] = []
    faithfulness_list: list[float] = []
    relevance_list: list[float] = []
    latencies: list[int] = []
    rows: list[dict[str, Any]] = []

    print("=== AVINYA LIVE SARVAM PRISM EVAL SUITE (UGC + IIT MADRAS + SSGMCE SHEGAON) ===")
    for c in cases:
        q = c["question"]
        inst = c["institution"]
        req = c["required_facts"]

        g_ret = pipeline.kg.graph_retrieve(q, institution=inst)
        n_ret = pipeline.kg.naive_vector_retrieve(q, top_k=1, institution=inst)

        g_rec = _fact_recall(g_ret["context_text"], req)
        n_rec = _fact_recall(n_ret["context_text"], req)
        v2_recalls.append(g_rec)
        naive_recalls.append(n_rec)

        t0 = time.monotonic()
        ans = pipeline.ask_question(q, language_code="en-IN", institution=inst, include_audio=False)
        lat_ms = int((time.monotonic() - t0) * 1000)
        latencies.append(lat_ms)

        prism_scores = pipeline.prism.judge_faithfulness(
            question=q,
            context=g_ret["context_text"] or "NO_EVIDENCE_IN_CORPUS",
            answer=ans.spoken_answer,
        )
        faithfulness_list.append(prism_scores["faithful_prob"])
        relevance_list.append(prism_scores["relevance_prob"])

        # For abstention case, check that verdict is NEEDS_OFFICIAL_CHECK and no fabricated numbers
        abstention_ok = (ans.verdict == "NEEDS_OFFICIAL_CHECK") if not req else True
        row = {
            "id": c["id"],
            "institution": inst,
            "category": c["category"],
            "v2_graphrag_recall": round(g_rec, 3),
            "naive_rag_recall": round(n_rec, 3),
            "verdict": ans.verdict,
            "verdict_conf": ans.confidence,
            "prism_faithful": prism_scores["faithful_prob"],
            "prism_relevant": prism_scores["relevance_prob"],
            "hallucination_risk": prism_scores["hallucination_risk"],
            "abstention_ok": abstention_ok,
            "latency_ms": lat_ms,
        }
        rows.append(row)
        print(
            f"[{inst:12s}] {c['id']:28s} | Graph={g_rec:.2f} vs Naive={n_rec:.2f} "
            f"| Faith={prism_scores['faithful_prob']:.2f} | Rel={prism_scores['relevance_prob']:.2f} "
            f"| {ans.verdict} ({lat_ms}ms)"
        )

    summary = {
        "total_cases": len(cases),
        "v2_hybrid_graphrag_recall": round(sum(v2_recalls) / len(cases), 3),
        "naive_vector_rag_recall": round(sum(naive_recalls) / len(cases), 3),
        "recall_gain_pp": round((sum(v2_recalls) - sum(naive_recalls)) / len(cases) * 100, 1),
        "avg_prism_faithfulness": round(sum(faithfulness_list) / len(cases), 3),
        "avg_prism_relevance": round(sum(relevance_list) / len(cases), 3),
        "avg_hallucination_risk": round(1.0 - (sum(faithfulness_list) / len(cases)), 3),
        "avg_qa_latency_ms": round(sum(latencies) / len(cases)),
        "cases": rows,
    }

    out_dir = settings.storage_dir / "eval_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "v2_live_eval_report.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== LIVE EVAL SUMMARY ===")
    print(f"Avinya v2 Hybrid GraphRAG Recall : {summary['v2_hybrid_graphrag_recall']*100:.1f}%")
    print(f"Naive Vector RAG Baseline Recall : {summary['naive_vector_rag_recall']*100:.1f}%")
    print(f"Recall Improvement               : +{summary['recall_gain_pp']:.1f} percentage points")
    print(f"Avg Sarvam Prism Faithfulness    : {summary['avg_prism_faithfulness']*100:.1f}%")
    print(f"Avg Sarvam Prism Relevance       : {summary['avg_prism_relevance']*100:.1f}%")
    print(f"Avg Hallucination Risk           : {summary['avg_hallucination_risk']*100:.1f}%")
    print(f"Avg End-to-End Text QA Latency   : {summary['avg_qa_latency_ms']} ms")
    print(f"Saved Report                     : {json_path}")


if __name__ == "__main__":
    main()
