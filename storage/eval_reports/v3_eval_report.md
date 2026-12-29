# Avinya v3 Eval Report — HippoRAG (PPR+RRF), 3 Flagship Products, Security & Blueprints

## Executive Metrics
- **Avinya v3 HippoRAG (PPR + RRF + Statutory Mapper) Recall:** **95.2%** vs. Naive Vector RAG **82.1%** (**`+13.1 pp`** gain)
- **Average Retrieval Latency (358-node KG):** **`84.0 ms`**
- **Cross-Tenant Isolation Violations:** **`0`** (0% leakage across Club / University / Legal)
- **Red-Team Prompt-Injection Block Rate:** **`3/3` (`100%`)**
- **Domain Blueprint Factory Verified:** **`5/5`** blueprints (avg spawn: `0.52 ms`)

## Per-Product Breakdown
| Probe | Workspace | HippoRAG PPR+RRF Recall | Naive RAG Recall | Nodes | Latency |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `club_01` | `vihang_club` | **100%** | 75% | 5 | 518.2 ms |
| `club_02` | `vihang_club` | **100%** | 100% | 7 | 22.2 ms |
| `univ_01` | `iit_madras` | **100%** | 100% | 4 | 16.7 ms |
| `univ_02` | `ssgmce_shegaon` | **67%** | 0% | 6 | 26.2 ms |
| `legal_01` | `legal_advocate` | **100%** | 100% | 4 | 1.6 ms |
| `legal_02` | `legal_advocate` | **100%** | 100% | 4 | 1.2 ms |
| `legal_03` | `legal_advocate` | **100%** | 100% | 4 | 1.8 ms |
