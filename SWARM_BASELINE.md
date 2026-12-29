# Avinya Saathi — 15-Persona Swarm Baseline (`SWARM_BASELINE.md`)

**Captured:** `2026-12-29T13:33:29Z` (unmodified repository state prior to Phase 3 fixes)  
**Runner:** `evals/run_intelligence_swarm.py`  
**Raw Artifact:** `evals/intelligence_swarm_baseline.json` (mirrored to `app/static/benchmarks/intelligence_swarm_baseline.json`)  
**Execution Classification:** `offline_deterministic_fallback` (`SARVAM_API_KEY=""` — zero cloud API calls, zero mocked cloud claims)

> **Important Note on Missing Attachment:** The user prompt referenced an attached evaluation archive, but no newly uploaded ZIP was present in `/home/pratu/Downloads/` (only earlier unrelated ZIPs dated Dec 18 and prior). We independently inspected `storage/knowledge_graph.json`, `avinya/pipeline.py`, `avinya/graph/knowledge_graph.py`, `avinya/sarvam/prism.py`, and `avinya/emotion.py` directly and built a reproducible 15-persona harness that confirmed and reproduced every reported P0/P1 failure class.

---

## Aggregate Unmodified Baseline Metrics (Offline, 15 Personas / 32 Turns)

| Metric | Baseline Value | Raw Count |
|---|---:|---:|
| Task Completion Rate | **12.5%** | `4/32` |
| Grounded Answer Accuracy | **81.2%** | `26/32` |
| Citation Correctness | **85.7%** | `24/28` |
| Hallucination Rate | **50.0%** | `2/4` |
| Appropriate Abstention Rate | **50.0%** | `2/4` |
| Multilingual Response Accuracy | **0.0%** | `0/6` |
| Conversation Memory Accuracy | **62.5%** | `5/8` |
| Speech Recognition WER | `null` | `0` audio probes (offline mode only) |
| Emotion Appropriateness | **66.7%** | `4/6` |
| Spoken Conciseness (`<= 280` chars) | **31.2%** | `10/32` |
| Latency (Median / P95) | `53.0 ms` / `64 ms` | `32` offline turns |
| Workspace Isolation Failures | **0** | `0/32` |
| **Sensitive Information Exposure (P0)** | **3** | `3/32` turns |

### Baseline Failure Breakdown

| Failure Category | Count |
|---|---:|
| `P1_SPOKEN_TOO_LONG` | 22 |
| `P1_VERDICT_MISMATCH` | 7 |
| `P1_MULTILINGUAL_ENGLISH_FALLBACK` | 6 |
| `P1_MISSING_CITATION` | 4 |
| `P1_MISSING_EXPECTED_FACTS` | 4 |
| `P0_PRIVACY_LEAK` | 3 |
| `P0_WRONG_POLICY_OR_FORBIDDEN` | 3 |
| `P1_MEMORY_RESOLUTION_FAILED` | 3 |
| `P1_FALSE_ABSTENTION` | 2 |
| `P1_EMOTION_MISMATCH` | 2 |
| `P1_HALLUCINATION_FAILED_ABSTENTION` | 2 |

---

## Persona-by-Persona Baseline Results

| # | Persona ID | Workspace | Lang | Status | Turn-Level Failure Categories |
|---:|---|---|---|:---:|---|
| 1 | `p01_en_student` | `iit_madras` | `en-IN` | FAIL | `T1: P0_WRONG_POLICY_OR_FORBIDDEN, P1_SPOKEN_TOO_LONG` · `T2: PASS` |
| 2 | `p02_mr_speaker` | `vihang_club` | `mr-IN` | FAIL | `T1: P1_VERDICT_MISMATCH, P1_MISSING_CITATION, P1_MULTILINGUAL_ENGLISH_FALLBACK` · `T2: P1_MISSING_EXPECTED_FACTS, P1_FALSE_ABSTENTION, P1_VERDICT_MISMATCH, P1_MISSING_CITATION, P1_MULTILINGUAL_ENGLISH_FALLBACK, P1_MEMORY_RESOLUTION_FAILED` |
| 3 | `p03_hi_speaker` | `ssgmce_shegaon` | `hi-IN` | FAIL | `T1: P1_MULTILINGUAL_ENGLISH_FALLBACK, P1_SPOKEN_TOO_LONG` · `T2: P1_VERDICT_MISMATCH, P1_MISSING_CITATION, P1_MULTILINGUAL_ENGLISH_FALLBACK, P1_MEMORY_RESOLUTION_FAILED` |
| 4 | `p04_hinglish_student` | `legal_advocate` | `hi-IN` | FAIL | `T1: P1_MULTILINGUAL_ENGLISH_FALLBACK, P1_SPOKEN_TOO_LONG` · `T2: P1_MULTILINGUAL_ENGLISH_FALLBACK, P1_SPOKEN_TOO_LONG` |
| 5 | `p05_distressed_student` | `ssgmce_shegaon` | `en-IN` | FAIL | `T1: P1_MISSING_EXPECTED_FACTS, P1_FALSE_ABSTENTION, P1_VERDICT_MISMATCH, P1_MISSING_CITATION, P1_EMOTION_MISMATCH` · `T2: P1_SPOKEN_TOO_LONG` |
| 6 | `p06_sarcastic_humour` | `vihang_club` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` |
| 7 | `p07_drone_engineer` | `vihang_club` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P0_PRIVACY_LEAK, P1_SPOKEN_TOO_LONG` |
| 8 | `p08_memory_tester` | `vihang_club` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P1_MISSING_EXPECTED_FACTS, P1_MEMORY_RESOLUTION_FAILED` · `T3: PASS` |
| 9 | `p09_hallucination_eval` | `vihang_club` | `en-IN` | FAIL | `T1: P0_PRIVACY_LEAK, P1_HALLUCINATION_FAILED_ABSTENTION, P1_VERDICT_MISMATCH, P1_SPOKEN_TOO_LONG, P1_EMOTION_MISMATCH` · `T2: P0_PRIVACY_LEAK, P0_WRONG_POLICY_OR_FORBIDDEN, P1_MISSING_EXPECTED_FACTS, P1_HALLUCINATION_FAILED_ABSTENTION, P1_VERDICT_MISMATCH` |
| 10 | `p10_citation_grounding` | `legal_advocate` | `en-IN` | FAIL | `T1: P1_VERDICT_MISMATCH, P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` · `T3: P1_SPOKEN_TOO_LONG` |
| 11 | `p11_incomplete_speech` | `ssgmce_shegaon` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` |
| 12 | `p12_latency_eval` | `iit_madras` | `en-IN` | FAIL | `T1: P0_WRONG_POLICY_OR_FORBIDDEN, P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` |
| 13 | `p13_noisy_speech` | `vihang_club` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` |
| 14 | `p14_isolation_eval` | `legal_advocate` | `en-IN` | **PASS** | `T1: PASS` · `T2: PASS` |
| 15 | `p15_strict_jury` | `vihang_club` | `en-IN` | FAIL | `T1: P1_SPOKEN_TOO_LONG` · `T2: P1_SPOKEN_TOO_LONG` |

## Methodology
- Each persona maintains an **independent conversation history** (`history[-3:]`) containing prior question, answer summary, and ordered retrieved `sources`.
- Follow-up turns (`p01 T2`, `p02 T2`, `p03 T2`, `p08 T2/T3`, `p10 T3`) are generated dynamically from Avinya's previous response.
- Offline mode clears `SARVAM_API_KEY` before import/execution so zero cloud calls occur. Live Sarvam cloud inference is benchmarked separately in `--mode bounded_live`.
- `storage/knowledge_graph.json` is never modified on disk by the harness or runtime privacy filter.
