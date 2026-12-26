# Avinya v3 Eval Report — HippoRAG (PPR+RRF), 3 Flagship Products, Security & Blueprints

## Executive Metrics
- **Avinya v3 HippoRAG (PPR + RRF + Statutory Mapper) Recall:** **95.2%** vs. Naive Vector RAG **82.1%** (**`+13.1 pp`** gain)
- **Average Retrieval Latency (358-node KG):** **`582.9 ms`**
- **Cross-Tenant Isolation Violations:** **`0`** (0% leakage across Club / University / Legal)
- **Red-Team Prompt-Injection Block Rate:** **`3/3` (`100%`)**
- **Domain Blueprint Factory Verified:** **`5/5`** blueprints (avg spawn: `0.38 ms`)

## Per-Product Breakdown
| Probe | Workspace | HippoRAG PPR+RRF Recall | Naive RAG Recall | Nodes | Latency |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `club_01` | `vihang_club` | **100%** | 75% | 5 | 1686.1 ms |
| `club_02` | `vihang_club` | **100%** | 100% | 5 | 382.3 ms |
| `univ_01` | `iit_madras` | **100%** | 100% | 4 | 399.2 ms |
| `univ_02` | `ssgmce_shegaon` | **67%** | 0% | 6 | 414.8 ms |
| `legal_01` | `legal_advocate` | **100%** | 100% | 4 | 388.0 ms |
| `legal_02` | `legal_advocate` | **100%** | 100% | 4 | 430.4 ms |
| `legal_03` | `legal_advocate` | **100%** | 100% | 4 | 379.2 ms |
