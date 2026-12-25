"""Dual-level amendment-aware Institutional Knowledge Graph (LightRAG-inspired on NetworkX).

Combines semantic retrieval via Sarvam Token Factory (embeddinggemma-2) with explicit
multi-hop NetworkX graph traversal over AMENDS, SUPERSEDES, GOVERNS, REQUIRES, and WARNS edges.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np

from avinya.sarvam.embeddings import EmbeddingsService
from .schema import GraphEdge, GraphNode, SourceDocument


HIGH_PRIORITY_RELATIONS = {"AMENDS", "SUPERSEDES", "REQUIRES", "WARNS", "GOVERNS", "APPLIES_TO"}


class InstitutionalKnowledgeGraph:
    """Manages the institution's living Knowledge Graph with draft/publish separation."""

    def __init__(self, storage_path: Path, embeddings: EmbeddingsService | None = None):
        self.storage_path = storage_path
        self.embeddings = embeddings or EmbeddingsService()
        self.graph = nx.DiGraph()
        self.documents: dict[str, SourceDocument] = {}
        self.published: bool = True
        self.version: int = 1
        self._node_ids: list[str] = []
        self._node_matrix: np.ndarray | None = None
        self._doc_ids: list[str] = []
        self._doc_matrix: np.ndarray | None = None

    def add_document(self, doc: SourceDocument) -> None:
        self.documents[doc.id] = doc
        self._doc_matrix = None

    def upsert_node(self, node: GraphNode) -> None:
        self.graph.add_node(node.id, **node.model_dump())
        self._node_matrix = None

    def upsert_edge(self, edge: GraphEdge) -> None:
        if edge.source in self.graph and edge.target in self.graph:
            self.graph.add_edge(edge.source, edge.target, **edge.model_dump())

    def merge_extracted_subgraph(
        self,
        doc: SourceDocument,
        extracted: dict[str, Any],
    ) -> dict[str, int]:
        """Incrementally merge newly extracted entities & edges into the graph."""
        self.add_document(doc)
        added_nodes = 0
        added_edges = 0

        for ent in extracted.get("entities", []):
            nid = re.sub(r"[^a-z0-9_]+", "_", str(ent.get("id") or ent.get("name", "")).lower()).strip("_")
            if not nid:
                continue
            node = GraphNode(
                id=nid,
                name=str(ent.get("name") or nid),
                type=str(ent.get("type") or "RULE").upper(),
                summary=str(ent.get("summary") or ""),
                clause_ref=str(ent.get("clause_ref") or doc.title),
                source_doc_id=doc.id,
                is_amendment=str(ent.get("type", "")).upper() == "CIRCULAR",
            )
            self.upsert_node(node)
            added_nodes += 1

        for rel in extracted.get("relations", []):
            src = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("source", "")).lower()).strip("_")
            tgt = re.sub(r"[^a-z0-9_]+", "_", str(rel.get("target", "")).lower()).strip("_")
            if src in self.graph and tgt in self.graph and src != tgt:
                edge = GraphEdge(
                    source=src,
                    target=tgt,
                    relation=str(rel.get("relation") or "APPLIES_TO").upper(),
                    evidence=str(rel.get("evidence") or ""),
                )
                self.upsert_edge(edge)
                added_edges += 1

        self.version += 1
        self.save()
        return {"nodes_added": added_nodes, "edges_added": added_edges}

    def _ensure_node_index(self) -> None:
        if self._node_matrix is not None and len(self._node_ids) == self.graph.number_of_nodes():
            return
        self._node_ids = list(self.graph.nodes)
        if not self._node_ids:
            self._node_matrix = np.zeros((0, 1), dtype=np.float32)
            return
        texts = []
        titles = []
        for nid in self._node_ids:
            data = self.graph.nodes[nid]
            titles.append(data.get("name", nid))
            texts.append(
                f"{data.get('name', '')} ({data.get('type', '')}, {data.get('clause_ref', '')}): "
                f"{data.get('summary', '')}"
            )
        self._node_matrix = self.embeddings.embed_documents(texts, titles=titles)

    def _ensure_doc_index(self) -> None:
        if self._doc_matrix is not None and len(self._doc_ids) == len(self.documents):
            return
        self._doc_ids = list(self.documents.keys())
        if not self._doc_ids:
            self._doc_matrix = np.zeros((0, 1), dtype=np.float32)
            return
        texts = [self.documents[did].content for did in self._doc_ids]
        titles = [self.documents[did].title for did in self._doc_ids]
        self._doc_matrix = self.embeddings.embed_documents(texts, titles=titles)

    STOPWORDS = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "what", "when", "where", "which", "who", "how", "can", "may", "will",
        "have", "has", "had", "does", "did", "not", "but", "into", "about", "under",
        "your", "our", "their", "they", "you", "all", "any", "get", "due", "is",
        "in", "of", "to", "on", "at", "by", "or", "if", "my", "me", "be", "as",
    }

    @classmethod
    def _lexical_score(cls, query: str, text: str) -> float:
        q_tokens = {
            t for t in re.findall(r"[a-z0-9]+", query.lower())
            if len(t) > 2 and t not in cls.STOPWORDS
        }
        t_tokens = {
            t for t in re.findall(r"[a-z0-9]+", text.lower())
            if len(t) > 2 and t not in cls.STOPWORDS
        }
        if not q_tokens:
            return 0.0
        overlap = len(q_tokens & t_tokens)
        return overlap / len(q_tokens)

    def graph_retrieve(self, query: str, top_k_seeds: int = 3, max_hops: int = 2) -> dict[str, Any]:
        """Dual-level LightRAG-style retrieval: semantic + lexical seed nodes + multi-hop expansion."""
        self._ensure_node_index()
        if not self._node_ids:
            return {"nodes": [], "edges": [], "context_text": "", "source_docs": [], "top_score": 0.0}

        q_vec = self.embeddings.embed_query(query)
        sem_scores = (self._node_matrix @ q_vec) if self._node_matrix is not None else np.zeros(len(self._node_ids))

        scored: list[tuple[float, str]] = []
        for idx, nid in enumerate(self._node_ids):
            data = self.graph.nodes[nid]
            blob = f"{data.get('name', '')} {data.get('clause_ref', '')} {data.get('summary', '')}"
            lex = self._lexical_score(query, blob)
            sem = float(sem_scores[idx]) if idx < len(sem_scores) else 0.0
            combined = 0.55 * max(0.0, sem) + 0.45 * lex
            scored.append((combined, nid))

        scored.sort(reverse=True)
        top_score = scored[0][0] if scored else 0.0

        # Abstention guard: if query has virtually no match in the institutional corpus, return empty
        if top_score < 0.14:
            return {
                "nodes": [],
                "edges": [],
                "context_text": "",
                "source_docs": [],
                "top_score": round(top_score, 4),
            }

        seed_ids = [nid for score, nid in scored[:top_k_seeds] if score >= max(0.14, top_score * 0.50)]
        ordered_visited: list[str] = list(seed_ids)
        visited = set(seed_ids)
        frontier = list(seed_ids)

        # Multi-hop expansion prioritizing AMENDS, SUPERSEDES, REQUIRES, WARNS, GOVERNS
        for _ in range(max_hops):
            next_frontier: list[str] = []
            for nid in frontier:
                # Incoming edges catch newer Circulars that AMEND or WARN about this rule
                for src, _, edata in self.graph.in_edges(nid, data=True):
                    if edata.get("relation") in HIGH_PRIORITY_RELATIONS and src not in visited:
                        visited.add(src)
                        ordered_visited.append(src)
                        next_frontier.append(src)
                # Outgoing edges catch required documents, caps, and governed targets
                for _, tgt, edata in self.graph.out_edges(nid, data=True):
                    if edata.get("relation") in HIGH_PRIORITY_RELATIONS and tgt not in visited:
                        visited.add(tgt)
                        ordered_visited.append(tgt)
                        next_frontier.append(tgt)
            frontier = next_frontier
            if len(ordered_visited) >= 8:
                break

        sub_nodes = [dict(self.graph.nodes[nid]) for nid in ordered_visited]
        sub_edges = [
            dict(edata)
            for u, v, edata in self.graph.edges(data=True)
            if u in visited and v in visited
        ]

        # Collect linked full source snippets
        doc_ids = {n.get("source_doc_id") for n in sub_nodes if n.get("source_doc_id") in self.documents}
        source_docs = [self.documents[did] for did in doc_ids]

        lines = ["### Matched Institutional Entities & Rules"]
        for n in sub_nodes:
            flag = " [AMENDMENT/CIRCULAR]" if n.get("is_amendment") else ""
            lines.append(
                f"- [{n.get('type')}]{flag} {n.get('name')} ({n.get('clause_ref')}): {n.get('summary')}"
            )
        if sub_edges:
            lines.append("\n### Verified Multi-Hop Relationships")
            for e in sub_edges:
                src_name = self.graph.nodes[e["source"]].get("name", e["source"])
                tgt_name = self.graph.nodes[e["target"]].get("name", e["target"])
                lines.append(
                    f"- {src_name} --[{e['relation']}]--> {tgt_name} (Evidence: {e.get('evidence', '')})"
                )
        if source_docs:
            lines.append("\n### Grounded Source Excerpts")
            for d in source_docs:
                lines.append(f"[{d.title} | {d.category}]: {d.content[:900]}")

        return {
            "nodes": sub_nodes,
            "edges": sub_edges,
            "context_text": "\n".join(lines),
            "source_docs": [d.model_dump() for d in source_docs],
            "top_score": round(top_score, 4),
        }

    def naive_vector_retrieve(self, query: str, top_k: int = 1) -> dict[str, Any]:
        """Single-hop Naive RAG baseline (top-1 document chunk only) used by the Eval harness."""
        self._ensure_doc_index()
        if not self._doc_ids:
            return {"context_text": "", "doc_ids": [], "top_score": 0.0}

        q_vec = self.embeddings.embed_query(query)
        sem_scores = (self._doc_matrix @ q_vec) if self._doc_matrix is not None else np.zeros(len(self._doc_ids))
        scored = []
        for idx, did in enumerate(self._doc_ids):
            doc = self.documents[did]
            lex = self._lexical_score(query, f"{doc.title} {doc.content}")
            sem = float(sem_scores[idx]) if idx < len(sem_scores) else 0.0
            scored.append((0.6 * max(0.0, sem) + 0.4 * lex, did))
        scored.sort(reverse=True)

        chosen = [did for score, did in scored[:top_k] if score >= 0.14]
        excerpts = [f"[{self.documents[did].title}]: {self.documents[did].content}" for did in chosen]
        return {
            "context_text": "\n\n".join(excerpts),
            "doc_ids": chosen,
            "top_score": round(scored[0][0], 4) if scored else 0.0,
        }

    def snapshot(self) -> dict[str, Any]:
        """Serialize current graph state for Admin Feeder visualization."""
        return {
            "version": self.version,
            "published": self.published,
            "node_count": self.graph.number_of_nodes(),
            "edge_count": self.graph.number_of_edges(),
            "document_count": len(self.documents),
            "nodes": [dict(self.graph.nodes[nid]) for nid in self.graph.nodes],
            "edges": [dict(edata) for _, _, edata in self.graph.edges(data=True)],
            "documents": [d.model_dump() for d in self.documents.values()],
        }

    def save(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = self.snapshot()
        self.storage_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def load(self) -> bool:
        if not self.storage_path.exists():
            return False
        raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
        self.graph.clear()
        self.documents.clear()
        self.version = int(raw.get("version", 1))
        self.published = bool(raw.get("published", True))
        for d in raw.get("documents", []):
            doc = SourceDocument(**d)
            self.documents[doc.id] = doc
        for n in raw.get("nodes", []):
            self.upsert_node(GraphNode(**n))
        for e in raw.get("edges", []):
            self.upsert_edge(GraphEdge(**e))
        return True
