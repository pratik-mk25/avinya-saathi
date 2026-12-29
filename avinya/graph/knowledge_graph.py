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

from avinya.privacy import classify_record_visibility, is_public_safe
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

    @staticmethod
    def _infer_year(text: str) -> int | None:
        years = [int(y) for y in re.findall(r"\b(20[12]\d)\b", text or "")]
        return max(years) if years else None

    def add_document(self, doc: SourceDocument) -> None:
        if doc.effective_year is None:
            doc.effective_year = self._infer_year(doc.title)
        if str(doc.visibility or "PUBLIC").upper() == "PUBLIC":
            vis, reason = classify_record_visibility(doc.id, doc.title, doc.content, category=doc.category)
            if vis != "PUBLIC":
                doc.visibility = vis
                doc.visibility_reason = reason
        self.documents[doc.id] = doc
        self._doc_matrix = None

    def set_document_status(
        self,
        doc_id: str,
        status: str,
        superseded_by: str | None = None,
    ) -> dict[str, Any]:
        """Graphiti-inspired bi-temporal invalidation: tag a doc & its linked nodes ACTIVE/SUPERSEDED/ARCHIVED."""
        norm_status = status.upper()
        if norm_status not in {"ACTIVE", "SUPERSEDED", "ARCHIVED"}:
            raise ValueError(f"Invalid status '{status}'. Must be ACTIVE, SUPERSEDED, or ARCHIVED.")
        if doc_id not in self.documents:
            raise KeyError(f"Document '{doc_id}' not found.")
        doc = self.documents[doc_id]
        doc.status = norm_status
        doc.superseded_by = superseded_by
        affected_nodes = 0
        for nid in self.graph.nodes:
            if self.graph.nodes[nid].get("source_doc_id") == doc_id:
                self.graph.nodes[nid]["status"] = norm_status
                self.graph.nodes[nid]["superseded_by"] = superseded_by
                affected_nodes += 1
        self.version += 1
        self.save()
        return {
            "doc_id": doc_id,
            "status": norm_status,
            "superseded_by": superseded_by,
            "affected_nodes": affected_nodes,
        }

    def upsert_node(self, node: GraphNode) -> None:
        if str(node.visibility or "PUBLIC").upper() == "PUBLIC":
            vis, reason = classify_record_visibility(
                node.id, node.name, node.summary, category=node.type, source_doc_id=node.source_doc_id
            )
            if vis != "PUBLIC":
                node.visibility = vis
                node.visibility_reason = reason
        self.graph.add_node(node.id, **node.model_dump())
        self._node_matrix = None

    def _is_node_public(self, nid: str) -> bool:
        data = self.graph.nodes[nid]
        if str(data.get("visibility", "PUBLIC")).upper() != "PUBLIC":
            return False
        src_did = str(data.get("source_doc_id") or "")
        if src_did and src_did in self.documents:
            if str(self.documents[src_did].visibility or "PUBLIC").upper() != "PUBLIC":
                return False
        return is_public_safe(
            nid,
            str(data.get("name", "")),
            str(data.get("summary", "")),
            category=str(data.get("type", "")),
            source_doc_id=src_did,
            visibility=str(data.get("visibility", "PUBLIC")),
        )

    def _is_doc_public(self, doc: SourceDocument) -> bool:
        return is_public_safe(
            doc.id,
            doc.title,
            doc.content,
            category=doc.category,
            visibility=str(doc.visibility or "PUBLIC"),
        )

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
                institution=doc.institution,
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
        "tell", "list", "give", "show", "please", "want", "need", "also", "more",
        "really", "very", "just", "like", "here", "there", "some", "many", "much",
        "feel", "feeling", "worried", "heartbroken", "disappointed", "happy", "sad",
        "sorry", "mean", "wait", "umm", "uhh", "haha", "oh", "wonderful", "another",
        "great", "right", "before", "after", "dont", "don", "doesnt", "went", "fell",
        "been", "being", "its", "it", "am", "im", "i",
    }

    # Generic question words excluded from the unsupported-entity abstention guard
    _GENERIC_TOPIC_WORDS = {
        "rule", "rules", "policy", "policies", "guideline", "guidelines", "info",
        "information", "details", "detail", "entry", "fee", "fees", "schedule",
        "date", "deadline", "cost", "price", "eligibility", "eligible", "requirement",
        "requirements", "limit", "limits", "status", "record", "records", "document",
        "documents", "club", "college", "university", "institute", "student", "students",
        "team", "program", "course", "portal", "official", "explain", "describe",
        "vihang", "ssgmce", "shegaon", "sgbau", "iit", "madras", "iitm", "nyaya",
        "saathi", "chambers", "india", "indian", "check", "confirm", "help", "know",
        "new", "latest", "exact", "total", "minimum", "maximum", "per", "year", "years",
        "host", "hosts", "hosting", "hold", "holds", "organize", "organizes", "conduct", "conducts", "run", "runs",
    }

    @classmethod
    def _tokenize_unicode(cls, text: str) -> list[str]:
        return [
            t for t in re.findall(r"[a-z0-9]+|[\u0900-\u0D7F]+", (text or "").lower())
            if (len(t) > 2 or t.isdigit()) and t not in cls.STOPWORDS
        ]

    @classmethod
    def _lexical_score(cls, query: str, text: str) -> float:
        q_tokens = set(cls._tokenize_unicode(query))
        t_tokens = set(cls._tokenize_unicode(text))
        if not q_tokens:
            return 0.0
        overlap = len(q_tokens & t_tokens)
        return overlap / len(q_tokens)

    @classmethod
    def _passes_specificity_guard(
        cls,
        query: str,
        candidate_blobs: list[str],
        top_sem: float,
    ) -> bool:
        """Refuse spurious matches on fictional/out-of-scope entities (e.g. 'Martian Submarine Race 2029')."""
        q_tokens = [
            t for t in cls._tokenize_unicode(query)
            if t not in cls._GENERIC_TOPIC_WORDS and len(t) >= 4
        ]
        # Keep only distinctive tokens (ignore plain numbers like '2024' unless unusual like '2029')
        distinctive = [t for t in q_tokens if not (t.isdigit() and t in {"2020", "2021", "2022", "2023", "2024", "2025", "2026"})]
        if len(distinctive) < 2:
            return True
        corpus_blob = " ".join(candidate_blobs).lower()
        # Require substantive coverage of distinctive query tokens so fictional multi-word events abstain cleanly
        matched = 0
        for tok in distinctive:
            stem = tok[:5] if len(tok) >= 6 else tok
            if tok in corpus_blob or (len(stem) >= 5 and stem in corpus_blob):
                matched += 1
        # If query has >=2 distinctive tokens, require at least 1 match (with generic verbs/hosts excluded)
        if matched >= 1:
            return True
        if top_sem >= 0.78:
            return True
        return False

    def graph_retrieve(
        self,
        query: str,
        top_k_seeds: int = 3,
        max_hops: int = 2,
        institution: str = "ALL",
        allowed_namespaces: set[str] | None = None,
        top_k: int | None = None,
        hops: int | None = None,
        doc_top_k: int = 3,
    ) -> dict[str, Any]:
        """HippoRAG + LightRAG inspired retrieval (RRF + Personalized PageRank) strictly scoped to allowed_namespaces."""
        if top_k is not None:
            top_k_seeds = top_k
        if hops is not None:
            max_hops = hops

        self._ensure_node_index()
        if not self._node_ids:
            return {"nodes": [], "edges": [], "context_text": "", "source_docs": [], "top_score": 0.0}

        q_vec = self.embeddings.embed_query(query)
        sem_scores = (self._node_matrix @ q_vec) if self._node_matrix is not None else np.zeros(len(self._node_ids))

        allowed: set[str] | None = None
        if allowed_namespaces is not None:
            allowed = {ns.upper() for ns in allowed_namespaces}
        elif institution and institution.upper() != "ALL":
            allowed = {institution.upper()}

        # Filter candidates strictly inside allowed_namespaces + PUBLIC visibility + Graphiti bi-temporal status
        raw_candidates: list[tuple[str, float, float, float]] = []
        for idx, nid in enumerate(self._node_ids):
            data = self.graph.nodes[nid]
            node_inst = str(data.get("institution", "SSGMCE_SGBAU")).upper()
            if allowed is not None and node_inst not in allowed:
                continue
            if not self._is_node_public(nid):
                continue
            node_status = str(data.get("status", "ACTIVE")).upper()
            if node_status == "ARCHIVED":
                continue
            blob = f"{node_inst} {data.get('name', '')} {data.get('clause_ref', '')} {data.get('summary', '')}"
            lex = self._lexical_score(query, blob)
            sem = float(sem_scores[idx]) if idx < len(sem_scores) else 0.0
            from avinya.config import settings as _cfg
            if _cfg.is_live:
                combined = 0.60 * max(0.0, sem) + 0.40 * lex
            else:
                # Offline hash embeddings are random projections; favor Unicode lexical overlap
                combined = 0.25 * max(0.0, sem) + 0.75 * lex
            # Demote low-information OCR placeholder nodes (e.g. embedded base64 stubs)
            summ_low = str(data.get("summary", "")).lower()
            if (
                "embedded base64 image data" in summ_low
                or "no extractable regulatory thresholds" in summ_low
                or re.search(r"part\s+\d+\s+of\s+\d+\s+sections?\s+analyzing", summ_low)
            ):
                combined *= 0.20
            # Penalize SUPERSEDED rules so ACTIVE amendments always outrank stale rules
            if node_status == "SUPERSEDED":
                combined *= 0.55
            else:
                yr = data.get("effective_year") or self._infer_year(f"{data.get('name', '')} {data.get('clause_ref', '')}")
                if yr and yr >= 2025:
                    combined += 0.025
                elif yr and yr == 2024:
                    combined += 0.012
            raw_candidates.append((nid, combined, sem, lex))

        if not raw_candidates:
            return {"nodes": [], "edges": [], "context_text": "", "source_docs": [], "top_score": 0.0}

        # Reciprocal Rank Fusion (RRF, k=60) combining semantic & lexical rankings
        sem_ranked = {nid: rank for rank, (nid, _, _, _) in enumerate(sorted(raw_candidates, key=lambda x: x[2], reverse=True), 1)}
        lex_ranked = {nid: rank for rank, (nid, _, _, _) in enumerate(sorted(raw_candidates, key=lambda x: x[3], reverse=True), 1)}
        rrf_scores = {
            nid: (1.0 / (60 + sem_ranked[nid])) + (1.0 / (60 + lex_ranked[nid]))
            for nid, _, _, _ in raw_candidates
        }

        scored = sorted(
            [(combined, rrf_scores[nid], lex, sem, nid) for nid, combined, sem, lex in raw_candidates],
            key=lambda x: (x[0] * 0.75 + x[1] * 12.0, x[0]),
            reverse=True,
        )
        top_score = scored[0][0]
        top_lex = scored[0][2]
        top_sem = scored[0][3]

        # Abstention guard: refuse weak/spurious matches (prevents hallucinations on out-of-scope queries)
        min_threshold = 0.14 if top_lex > 0 else 0.34
        if top_score < min_threshold:
            return {
                "nodes": [],
                "edges": [],
                "context_text": "",
                "source_docs": [],
                "top_score": round(top_score, 4),
            }

        # Query-specificity guard: reject fictional/unsupported entities even if workspace name matched
        top_blobs = [
            f"{self.graph.nodes[nid].get('name', '')} {self.graph.nodes[nid].get('clause_ref', '')} {self.graph.nodes[nid].get('summary', '')}"
            for _, _, _, _, nid in scored[:5]
        ]
        top_ocr_preview = self._search_documents(query, allowed_namespaces=allowed, top_k=2)
        top_blobs.extend(f"{d.title} {d.content[:1200]}" for d in top_ocr_preview)
        if not self._passes_specificity_guard(query, top_blobs, top_sem):
            return {
                "nodes": [],
                "edges": [],
                "context_text": "",
                "source_docs": [],
                "top_score": round(top_score, 4),
            }

        seed_ids = [nid for score, _, _, _, nid in scored[:top_k_seeds] if score >= max(0.14, top_score * 0.50)]
        ordered_visited: list[str] = list(seed_ids)
        visited = set(seed_ids)

        # HippoRAG-inspired Personalized PageRank (PPR) on the isolated tenant subgraph
        allowed_node_ids = [nid for nid, _, _, _ in raw_candidates]
        tenant_sub = self.graph.subgraph(allowed_node_ids).to_undirected(as_view=True)
        if tenant_sub.number_of_edges() > 0 and seed_ids:
            try:
                personalization = {nid: (1.0 if nid in visited else 0.0) for nid in tenant_sub.nodes}
                ppr = nx.pagerank(tenant_sub, alpha=0.80, personalization=personalization, max_iter=50)
                for nid, p_score in sorted(ppr.items(), key=lambda kv: kv[1], reverse=True):
                    if nid not in visited and p_score >= 0.04:
                        visited.add(nid)
                        ordered_visited.append(nid)
                    if len(ordered_visited) >= 6:
                        break
            except Exception:
                pass

        # Explicit multi-hop traversal over AMENDS / SUPERSEDES / WARNS / REQUIRES / GOVERNS edges
        frontier = list(seed_ids)
        for _ in range(max_hops):
            next_frontier: list[str] = []
            for nid in frontier:
                for src, _, edata in self.graph.in_edges(nid, data=True):
                    src_inst = str(self.graph.nodes[src].get("institution", "")).upper()
                    if allowed is not None and src_inst not in allowed:
                        continue
                    if not self._is_node_public(src):
                        continue
                    if edata.get("relation") in HIGH_PRIORITY_RELATIONS and src not in visited:
                        visited.add(src)
                        ordered_visited.append(src)
                        next_frontier.append(src)
                for _, tgt, edata in self.graph.out_edges(nid, data=True):
                    tgt_inst = str(self.graph.nodes[tgt].get("institution", "")).upper()
                    if allowed is not None and tgt_inst not in allowed:
                        continue
                    if not self._is_node_public(tgt):
                        continue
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

        # Collect linked source docs + hybrid full-text OCR section search strictly within allowed_namespaces
        doc_ids = {n.get("source_doc_id") for n in sub_nodes if n.get("source_doc_id") in self.documents}
        top_ocr_docs = self._search_documents(query, allowed_namespaces=allowed, top_k=doc_top_k)
        ordered_docs: list[SourceDocument] = []
        seen_doc_ids: set[str] = set()
        for d in top_ocr_docs:
            if d.id not in seen_doc_ids:
                seen_doc_ids.add(d.id)
                ordered_docs.append(d)
        for did in doc_ids:
            d = self.documents[did]
            if allowed is not None and d.institution.upper() not in allowed:
                continue
            if did not in seen_doc_ids:
                seen_doc_ids.add(did)
                ordered_docs.append(d)
        source_docs = ordered_docs[:5]

        lines = ["### Matched Institutional Entities & Rules"]
        for n in sub_nodes:
            flag = " [AMENDMENT/CIRCULAR]" if n.get("is_amendment") else ""
            st_tag = str(n.get("status", "ACTIVE")).upper()
            yr = n.get("effective_year")
            temporal = f"[{st_tag}{' · ' + str(yr) if yr else ''}]"
            if st_tag == "SUPERSEDED" and n.get("superseded_by"):
                temporal = f"[SUPERSEDED by {n['superseded_by']}]"
            lines.append(
                f"- [{n.get('institution', 'CAMPUS')} | {n.get('type')}] {temporal}{flag} {n.get('name')} "
                f"({n.get('clause_ref')}): {n.get('summary')}"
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
            lines.append("\n### Grounded Official OCR Excerpts & Tables")
            for d in source_docs:
                lines.append(f"[{d.institution} | {d.title} | {d.category}]:\n{d.content[:1800]}")

        return {
            "nodes": sub_nodes,
            "edges": sub_edges,
            "context_text": "\n".join(lines),
            "source_docs": [d.model_dump() for d in source_docs],
            "top_score": round(top_score, 4),
        }

    def _search_documents(
        self,
        query: str,
        institution: str = "ALL",
        allowed_namespaces: set[str] | None = None,
        top_k: int = 3,
    ) -> list[SourceDocument]:
        """Search all full OCR document sections strictly within allowed_namespaces."""
        self._ensure_doc_index()
        if not self._doc_ids:
            return []
        q_vec = self.embeddings.embed_query(query)
        sem_scores = (self._doc_matrix @ q_vec) if self._doc_matrix is not None else np.zeros(len(self._doc_ids))
        allowed = allowed_namespaces
        if allowed is None and institution and institution.upper() != "ALL":
            allowed = {institution.upper()}

        scored: list[tuple[float, str]] = []
        for idx, did in enumerate(self._doc_ids):
            doc = self.documents[did]
            if allowed is not None and doc.institution.upper() not in allowed:
                continue
            if not self._is_doc_public(doc):
                continue
            lex = self._lexical_score(query, f"{doc.title} {doc.content[:3000]}")
            sem = float(sem_scores[idx]) if idx < len(sem_scores) else 0.0
            scored.append((0.65 * max(0.0, sem) + 0.35 * lex, did))
        scored.sort(reverse=True)
        return [self.documents[did] for score, did in scored[:top_k] if score >= 0.16]

    def naive_vector_retrieve(
        self,
        query: str,
        top_k: int = 1,
        institution: str = "ALL",
    ) -> dict[str, Any]:
        """Single-hop Naive RAG baseline (top-1 PUBLIC document chunk only) used by the Eval harness."""
        self._ensure_doc_index()
        if not self._doc_ids:
            return {"context_text": "", "doc_ids": [], "top_score": 0.0}

        q_vec = self.embeddings.embed_query(query)
        sem_scores = (self._doc_matrix @ q_vec) if self._doc_matrix is not None else np.zeros(len(self._doc_ids))
        inst_filter = (institution or "ALL").upper()
        scored = []
        for idx, did in enumerate(self._doc_ids):
            doc = self.documents[did]
            if inst_filter != "ALL" and doc.institution.upper() != inst_filter:
                continue
            if not self._is_doc_public(doc):
                continue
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

    def snapshot(
        self,
        allowed_namespaces: set[str] | None = None,
        include_restricted: bool = False,
    ) -> dict[str, Any]:
        """Serialize current graph state (excluding restricted/sensitive records unless include_restricted=True)."""
        if allowed_namespaces is None:
            nodes = [
                dict(self.graph.nodes[nid])
                for nid in self.graph.nodes
                if include_restricted or self._is_node_public(nid)
            ]
            keep_ids = {n["id"] for n in nodes}
            edges = [
                dict(edata) for u, v, edata in self.graph.edges(data=True)
                if u in keep_ids and v in keep_ids
            ]
            docs = [
                d.model_dump() for d in self.documents.values()
                if include_restricted or self._is_doc_public(d)
            ]
        else:
            allowed = {ns.upper() for ns in allowed_namespaces}
            keep_ids = {
                nid for nid in self.graph.nodes
                if str(self.graph.nodes[nid].get("institution", "")).upper() in allowed
                and (include_restricted or self._is_node_public(nid))
            }
            nodes = [dict(self.graph.nodes[nid]) for nid in keep_ids]
            edges = [
                dict(edata) for u, v, edata in self.graph.edges(data=True)
                if u in keep_ids and v in keep_ids
            ]
            docs = [
                d.model_dump() for d in self.documents.values()
                if d.institution.upper() in allowed
                and (include_restricted or self._is_doc_public(d))
            ]
        return {
            "version": self.version,
            "published": self.published,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "document_count": len(docs),
            "nodes": nodes,
            "edges": edges,
            "documents": docs,
        }

    def _runtime_path(self) -> Path:
        from avinya.config import settings

        if settings.is_vercel:
            return settings.writable_storage_dir / self.storage_path.name
        return self.storage_path

    def save(self) -> None:
        target = self._runtime_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = self.snapshot(include_restricted=True)
            target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            # Read-only serverless filesystem fallback
            pass

    def load(self) -> bool:
        runtime_path = self._runtime_path()
        source_path = runtime_path if runtime_path.exists() else self.storage_path
        if not source_path.exists():
            return False
        raw = json.loads(source_path.read_text(encoding="utf-8"))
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
