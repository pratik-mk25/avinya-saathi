"""Behind-the-scenes Evaluation Harness: Avinya GraphRAG vs. Naive Vector RAG.

Runs offline (not exposed on the citizen UI) to iteratively optimize Sarvam Document AI chunking,
Knowledge Graph extraction, Sarvam Prism grounding gates, and hallucination reduction.

Usage:
    python -m evals.run_evals
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from avinya.pipeline import AvinyaPipeline


DATASET_PATH = Path(__file__).resolve().parent / "golden_dataset.json"


def _fact_recall(context_text: str, required_facts: list[str]) -> float:
    if not required_facts:
        # Abstention case: perfect score when no spurious context is retrieved
        return 1.0 if not context_text.strip() else 0.0
    lower = context_text.lower()
    hits = sum(1 for fact in required_facts if fact.lower() in lower)
    return hits / len(required_facts)


def run_benchmark() -> dict[str, Any]:
    pipeline = AvinyaPipeline()
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    graph_recalls: list[float] = []
    naive_recalls: list[float] = []
    verdict_hits = 0
    faithfulness_scores: list[float] = []
    case_results: list[dict[str, Any]] = []

    for case in cases:
        q = case["question"]
        req_facts = case["required_facts"]

        g_ret = pipeline.kg.graph_retrieve(q)
        n_ret = pipeline.kg.naive_vector_retrieve(q, top_k=1)

        g_recall = _fact_recall(g_ret["context_text"], req_facts)
        n_recall = _fact_recall(n_ret["context_text"], req_facts)
        graph_recalls.append(g_recall)
        naive_recalls.append(n_recall)

        ans = pipeline.ask_question(q, language_code="en-IN", include_audio=False)
        verdict_ok = ans.verdict == case["expected_verdict"]
        if verdict_ok:
            verdict_hits += 1

        prism_eval = pipeline.prism.judge_faithfulness(
            question=q,
            context=g_ret["context_text"] or "NO_CONTEXT_AVAILABLE",
            answer=ans.spoken_answer,
        )
        faithfulness_scores.append(prism_eval["faithful_prob"])

        case_results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "graph_recall": round(g_recall, 3),
                "naive_recall": round(n_recall, 3),
                "expected_verdict": case["expected_verdict"],
                "actual_verdict": ans.verdict,
                "verdict_match": verdict_ok,
                "faithfulness": prism_eval["faithful_prob"],
                "hallucination_risk": prism_eval["hallucination_risk"],
                "latency_ms": ans.latency_ms,
            }
        )

    summary = {
        "total_cases": len(cases),
        "avinya_graphrag_recall": round(sum(graph_recalls) / len(cases), 3),
        "naive_vector_rag_recall": round(sum(naive_recalls) / len(cases), 3),
        "verdict_accuracy": round(verdict_hits / len(cases), 3),
        "avg_faithfulness": round(sum(faithfulness_scores) / len(cases), 3),
        "cases": case_results,
    }
    return summary


if __name__ == "__main__":
    report = run_benchmark()
    print("=== AVINYA BEHIND-THE-SCENES EVAL REPORT ===")
    print(f"Total Test Cases          : {report['total_cases']}")
    print(f"Avinya GraphRAG Recall    : {report['avinya_graphrag_recall'] * 100:.1f}%")
    print(f"Naive Vector RAG Recall   : {report['naive_vector_rag_recall'] * 100:.1f}%")
    print(f"Prism Verdict Accuracy    : {report['verdict_accuracy'] * 100:.1f}%")
    print(f"Avg Faithfulness (Prism)  : {report['avg_faithfulness'] * 100:.1f}%")
    print("--------------------------------------------")
    for row in report["cases"]:
        mark = "PASS" if row["verdict_match"] else "FAIL"
        print(
            f"[{mark}] {row['id']:38s} | Graph={row['graph_recall']:.2f} vs Naive={row['naive_recall']:.2f} "
            f"| Verdict={row['actual_verdict']}"
        )
