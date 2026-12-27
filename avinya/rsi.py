"""Bounded Recursive Self-Improvement (RSI) Engine for Avinya.

Implements three safe, monotonically verified self-improvement loops:
1. Inference-Time Prism Reflexion: expands retrieval & repairs borderline answers via Sarvam 105B
   only when Sarvam Prism faithfulness strictly improves.
2. Closed-Loop Acoustic Pronunciation RSI (TTS -> Saaras v4 STT): verifies what listeners actually
   hear from Sarvam TTS and promotes verified lexicon fixes into storage/speech_lexicon.json.
3. Workspace Knowledge-Gap Self-Healing Queue: logs unanswered (NEEDS_OFFICIAL_CHECK) questions per
   isolated workspace and automatically re-verifies & heals them once admins feed missing circulars.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from avinya.config import settings


DEFAULT_SPEECH_LEXICON: dict[str, str] = {
    "SGBAU": "S G B A U",
    "BNSS": "B N S S",
    "BNS": "B N S",
    "BSA": "B S A",
    "CPC": "C P C",
    "DGCA": "D G C A",
    "AIS-156": "A I S 156",
    "e-FIR": "e F I R",
    "FIR": "F I R",
    "quadcopter": "quad copter",
    "Quadcopter": "quad copter",
    "quadcopters": "quad copters",
    "hexacopter": "hexa copter",
    "DigitalSky": "Digital Sky",
    "SpeedyBee": "Speedy Bee",
}


class SpeechLexicon:
    """Persistent, monotonically verified pronunciation lexicon used by normalize_for_speech()."""

    def __init__(self, storage_path: Path | None = None):
        self.storage_path = storage_path or (settings.storage_dir / "speech_lexicon.json")
        self.rules: dict[str, str] = dict(DEFAULT_SPEECH_LEXICON)
        self.history: list[dict[str, Any]] = []
        self.load()

    def _runtime_path(self) -> Path:
        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def load(self) -> None:
        rt = self._runtime_path()
        src = rt if rt.exists() else self.storage_path
        if src.exists():
            try:
                raw = json.loads(src.read_text(encoding="utf-8"))
                self.rules = {**DEFAULT_SPEECH_LEXICON, **raw.get("rules", {})}
                self.history = list(raw.get("history", []))
                return
            except Exception:
                pass
        self.save()

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "rules": self.rules,
                "history": self.history[-50:],
            }
            target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def apply(self, text: str) -> str:
        out = text
        # Apply longer tokens first so BNSS is matched before BNS
        for src_tok in sorted(self.rules.keys(), key=len, reverse=True):
            spoken = self.rules[src_tok]
            out = re.sub(rf"\b{re.escape(src_tok)}\b", spoken, out)
        return out

    def promote_rule(
        self,
        source_token: str,
        spoken_form: str,
        before_score: float,
        after_score: float,
        note: str = "",
    ) -> bool:
        """Monotonic ratchet: accept rule ONLY if acoustic round-trip score strictly improves."""
        if after_score <= before_score:
            return False
        self.rules[source_token] = spoken_form
        self.history.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source_token": source_token,
                "spoken_form": spoken_form,
                "before_score": round(before_score, 4),
                "after_score": round(after_score, 4),
                "delta": round(after_score - before_score, 4),
                "note": note,
            }
        )
        self.save()
        return True


class KnowledgeGapTracker:
    """Tracks unanswered student/advocate questions per workspace so admins can self-heal blind spots."""

    def __init__(self, storage_path: Path | None = None):
        self.storage_path = storage_path or (settings.storage_dir / "knowledge_gaps.json")
        self.gaps: list[dict[str, Any]] = []
        self.load()

    def _runtime_path(self) -> Path:
        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def load(self) -> None:
        rt = self._runtime_path()
        src = rt if rt.exists() else self.storage_path
        if src.exists():
            try:
                raw = json.loads(src.read_text(encoding="utf-8"))
                self.gaps = list(raw.get("gaps", []))
                return
            except Exception:
                pass
        self.gaps = []

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps({"gaps": self.gaps[-100:]}, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def record_gap(self, workspace_id: str, question: str, language_code: str = "en-IN") -> dict[str, Any]:
        clean_q = question.strip()
        norm_q = re.sub(r"\s+", " ", clean_q.lower())
        for g in self.gaps:
            if g["workspace_id"] == workspace_id and re.sub(r"\s+", " ", g["question"].lower()) == norm_q:
                g["hits"] = int(g.get("hits", 1)) + 1
                g["last_seen"] = datetime.now(timezone.utc).isoformat()
                if g.get("status") == "SELF_HEALED":
                    g["status"] = "OPEN"
                self.save()
                return g
        entry = {
            "id": f"gap_{len(self.gaps) + 1:03d}",
            "workspace_id": workspace_id,
            "question": clean_q,
            "language_code": language_code,
            "status": "OPEN",
            "hits": 1,
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "healed_at": None,
        }
        self.gaps.append(entry)
        self.save()
        return entry

    def list_gaps(self, workspace_id: str | None = None) -> list[dict[str, Any]]:
        if not workspace_id:
            return list(reversed(self.gaps))
        return [g for g in reversed(self.gaps) if g["workspace_id"] == workspace_id]

    def mark_healed(self, gap_id: str, verdict: str, confidence: float) -> None:
        for g in self.gaps:
            if g["id"] == gap_id:
                g["status"] = "SELF_HEALED"
                g["healed_verdict"] = verdict
                g["healed_confidence"] = round(confidence, 4)
                g["healed_at"] = datetime.now(timezone.utc).isoformat()
                break
        self.save()


def acoustic_token_accuracy(expected_text: str, heard_text: str) -> float:
    """Compute normalized token overlap between intended spoken words and Saaras v4 heard transcript."""
    norm = lambda s: [t for t in re.findall(r"[a-z0-9]+", s.lower()) if len(t) >= 1]
    exp = norm(expected_text)
    hrd = set(norm(heard_text))
    if not exp:
        return 1.0
    hits = sum(1 for tok in exp if tok in hrd)
    return round(hits / len(exp), 4)
