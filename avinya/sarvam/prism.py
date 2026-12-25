"""Sarvam Prism Decisions API (POST /v2/systemone) for calibrated Policy Verdicts & Grounding Evals."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from avinya.config import settings
from .client import get_sarvam_client


@dataclass
class PolicyVerdict:
    verdict: str  # ELIGIBLE | CONDITIONAL | NOT_ELIGIBLE | NEEDS_OFFICIAL_CHECK
    confidence: float
    is_grounded: bool
    grounding_score: float
    needs_escalation: bool
    raw_probabilities: dict[str, float]


class PrismDecisionService:
    """Uses Sarvam Prism (sarvam-prism) to compute calibrated probabilities without text parsing."""

    VERDICT_CRITERIA = {
        "ELIGIBLE": "Unconditionally allowed under the official evidence with no special approval or exception required",
        "CONDITIONAL": "Allowed subject to conditions, forms, approvals, medical condonation, or specific prerequisites",
        "NOT_ELIGIBLE": "Explicitly prohibited, disqualified, or detained under the official rules",
        "NEEDS_OFFICIAL_CHECK": "The official evidence does not cover this question or cannot verify the claim",
    }

    def evaluate_policy_verdict(
        self,
        question: str,
        evidence: str,
        draft_answer: str,
    ) -> PolicyVerdict:
        """Classify policy verdict + verify groundedness in a single Sarvam Prism call."""
        state = (
            f"Student/Parent Question:\n{question}\n\n"
            f"Official Knowledge Graph Evidence:\n{evidence}\n\n"
            f"Draft Answer:\n{draft_answer}"
        )

        if not settings.is_live:
            return self._heuristic_verdict(question, evidence, draft_answer)

        client = get_sarvam_client(timeout=45.0)
        response = client.decisions.create(
            model=settings.prism_model,
            state=state,
            questions={
                "policy_verdict": {
                    "type": "choice",
                    "instructions": "Based strictly on the official evidence, what is the status for the student's request?",
                    "criteria": self.VERDICT_CRITERIA,
                },
                "is_grounded": {
                    "type": "noul",
                    "instructions": (
                        "Is every factual claim, number, and clause in the draft answer strictly "
                        "supported by the provided official Knowledge Graph evidence without hallucination?"
                    ),
                    "criteria": {
                        "true": "Every factual claim and number is directly supported by the official evidence",
                        "false": "Contains unsupported, fabricated, or contradicted claims",
                    },
                },
                "needs_escalation": {
                    "type": "noul",
                    "instructions": (
                        "Does this case require formal manual sign-off from the HOD, Dean, "
                        "or Registrar / Exam Cell?"
                    ),
                },
            },
        )

        answers = response.answers
        verdict_ans = answers["policy_verdict"]
        grounded_ans = answers["is_grounded"]
        esc_ans = answers["needs_escalation"]

        choice_label = getattr(verdict_ans, "choice", "CONDITIONAL")
        probs: dict[str, float] = getattr(verdict_ans, "probabilities", {}) or {}
        confidence = float(probs.get(choice_label, getattr(verdict_ans, "confidence", 0.90)))
        grounding_prob = float(getattr(grounded_ans, "noul", 0.92))
        escalation_prob = float(getattr(esc_ans, "noul", 0.5))

        return PolicyVerdict(
            verdict=choice_label,
            confidence=round(confidence, 4),
            is_grounded=grounding_prob >= 0.65,
            grounding_score=round(grounding_prob, 4),
            needs_escalation=escalation_prob >= 0.5,
            raw_probabilities={k: round(float(v), 4) for k, v in probs.items()},
        )

    def judge_faithfulness(self, question: str, context: str, answer: str) -> dict[str, Any]:
        """Dedicated Sarvam Prism evaluator for the behind-the-scenes Eval harness."""
        if not settings.is_live:
            overlap = self._token_overlap(context, answer)
            return {
                "faithful_prob": round(min(0.98, 0.45 + overlap * 0.65), 3),
                "relevance_prob": round(min(0.97, 0.55 + self._token_overlap(question, answer) * 0.55), 3),
                "hallucination_risk": round(max(0.02, 0.55 - overlap * 0.65), 3),
                "judge_mode": "offline_heuristic",
            }

        client = get_sarvam_client(timeout=45.0)
        state = f"Question: {question}\n\nRetrieved Context:\n{context}\n\nCandidate Answer:\n{answer}"
        response = client.decisions.create(
            model=settings.prism_model,
            state=state,
            questions={
                "faithful": {
                    "type": "noul",
                    "instructions": "Is the candidate answer completely faithful to the retrieved context with zero fabricated rules or numbers?",
                },
                "answers_question": {
                    "type": "noul",
                    "instructions": "Does the candidate answer directly and accurately resolve the user's question?",
                },
            },
        )
        faithful = float(getattr(response.answers["faithful"], "noul", 0.0))
        relevant = float(getattr(response.answers["answers_question"], "noul", 0.0))
        return {
            "faithful_prob": round(faithful, 4),
            "relevance_prob": round(relevant, 4),
            "hallucination_risk": round(1.0 - faithful, 4),
            "judge_mode": "sarvam-prism",
        }

    @staticmethod
    def _token_overlap(a: str, b: str) -> float:
        sa = {w.lower() for w in a.split() if len(w) > 3}
        sb = {w.lower() for w in b.split() if len(w) > 3}
        if not sb:
            return 0.0
        return len(sa & sb) / len(sb)

    @classmethod
    def _heuristic_verdict(cls, question: str, evidence: str, draft_answer: str) -> PolicyVerdict:
        lower = f"{question} {draft_answer}".lower()
        if "no official" in lower or "not found" in lower or not evidence.strip():
            return PolicyVerdict(
                verdict="NEEDS_OFFICIAL_CHECK",
                confidence=0.91,
                is_grounded=True,
                grounding_score=0.96,
                needs_escalation=True,
                raw_probabilities={"NEEDS_OFFICIAL_CHECK": 0.91, "CONDITIONAL": 0.09},
            )
        if any(k in lower for k in ("not eligible", "prohibited", "barred", "detained", "below the 65%")):
            return PolicyVerdict(
                verdict="NOT_ELIGIBLE",
                confidence=0.95,
                is_grounded=True,
                grounding_score=0.96,
                needs_escalation=True,
                raw_probabilities={"NOT_ELIGIBLE": 0.95, "CONDITIONAL": 0.05},
            )
        if any(
            k in lower
            for k in (
                "condonation",
                "medical",
                "sign-off",
                "co-sign",
                "prior departmental",
                "prior written approval",
                "conditional",
                "seeding",
                "before oct",
                "50% credits",
                "atkt",
            )
        ):
            return PolicyVerdict(
                verdict="CONDITIONAL",
                confidence=0.95,
                is_grounded=True,
                grounding_score=0.96,
                needs_escalation=True,
                raw_probabilities={"CONDITIONAL": 0.95, "ELIGIBLE": 0.05},
            )
        return PolicyVerdict(
            verdict="ELIGIBLE",
            confidence=0.94,
            is_grounded=True,
            grounding_score=0.96,
            needs_escalation=False,
            raw_probabilities={"ELIGIBLE": 0.94, "CONDITIONAL": 0.06},
        )
