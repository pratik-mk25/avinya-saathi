# AVINYA — One Self-Improving Sovereign Voice Pipeline for India

> **Sarvam Year-End Hackathon (Dec 25 – 30, 2026) · Team Avinya · Track: `Beta Testers`**  
> **Live Public App:** https://avinya-saathi.vercel.app/hub  
> **Admin Studio (`Avinya Feeder`):** https://avinya-saathi.vercel.app/admin  
> **Interactive OpenAPI Docs:** https://avinya-saathi.vercel.app/docs

![Avinya Two-Portal Voice Architecture](docs/architecture-wireframe.png)

---

## The Thesis: One Full-Proof Pipeline → Any Domain in 1 Click
Every student technical club, university, and law chamber in India faces the exact same two failures:
1. **Institutional amnesia:** Graduating seniors and outgoing leads leave with years of hardware warnings, filing traps, and unwritten know-how.
2. **Dense, amended regulations:** Students, non-English-speaking parents, and advocates struggle to navigate 100+ page ordinances, scanned bilingual circulars, and superseded statutes (such as **BNS/BNSS/BSA 2023 replacing IPC/CrPC/IEA**).

Instead of building a single hardcoded chatbot, **Avinya** implements **one reusable 9-product Sarvam AI pipeline** with **1-Click Domain Blueprints**, **strict tenant isolation**, **Graphiti-style bi-temporal staleness tagging**, and **3 Bounded Recursive Self-Improvement (RSI) loops** — proven live across **3 flagship products** (+ 3 additional workspaces):

| # | Flagship Product | Live Public URL | Isolated Namespace + Shared Regulator |
| :- | :--- | :--- | :--- |
| **1** | **Avinya Chat Bot — Vihang Drone Club** *(SSGMCE Shegaon, `ssgmce.ac.in/vihang/#/`, 101 real nodes / 198 docs)* | https://avinya-saathi.vercel.app/?workspace=vihang_club | `VIHANG_CLUB` + Shared `DGCA_DRONE_FED` |
| **2** | **University Chat Bot — IIT Madras** *(319th Senate B.Tech Ordinance 2024 + UGC NEP 2020)* | https://avinya-saathi.vercel.app/?workspace=iit_madras | `IIT_MADRAS` + Shared `UGC` |
| **3** | **Nyaya Saathi — Legal & Advocates Portal** *(Chambers SOPs + BNS/BNSS/BSA 2023 & CPC Order VII)* | https://avinya-saathi.vercel.app/?workspace=legal_advocate | `LEGAL_CHAMBERS` + Shared `BNS_BNSS_LAW` |
| *+* | **SSGMCE Shegaon (SGBAU)**, **Campus Robotics Club (+IEEE RAS)**, **Motorsports Club (+SAE/MoRTH)**, plus **5 1-Click Domain Blueprints** (*Tech Club, University, Law Chambers, Healthcare OPD, Startup HR*) | https://avinya-saathi.vercel.app/hub | Zero cross-tenant leakage (`0` violations) |

---

## 9 Genuinely Integrated Sarvam AI Products

| # | Sarvam Product | Exact API / Model Used | Role in Avinya |
| :- | :--- | :--- | :--- |
| 1 | **Document AI** | `/doc-ai/v1` Parse (`client.doc_ai.parse`) | OCR'd **612 real official PDF pages** (UGC, IIT Madras, SGBAU/SSGMCE, Vihang Club including a 134 MB / 158-page patent PDF) with auto 25-page chunking & SHA-256 disk caching. |
| 2 | **Sarvam 105B** | `sarvam-105b` & `sarvam-105b-conversations` (`/v2/chat/completions`) | Extracts typed Knowledge Graph entities & `AMENDS`/`SUPERSEDES`/`WARNS` edges (`reasoning_effort="none"` + JSON mode = **11× faster**: `9.2s → 0.83s`) and synthesizes grounded answers. |
| 3 | **Token Factory** | `embeddinggemma-2` (`/v2/embeddings`) | Dual-level semantic retrieval over **455 nodes & 450 docs** with required task prefixes, quantized into a **1.48 MB float16 `.npz`** cache (`1,078` vectors) for ₹0 Vercel cold starts. |
| 4 | **Sarvam Prism** | `sarvam-prism` (`/v2/systemone` Decisions API) | Computes calibrated verdicts (`ELIGIBLE` / `CONDITIONAL` / `NOT_ELIGIBLE` / `NEEDS_OFFICIAL_CHECK`), real-time grounding verification (**97.3% faithfulness**), and **RSI Loop 1 Reflexion**. |
| 5 | **Saaras** | `saaras:v4` (`/speech-to-text`) | Multilingual voice queries across **10 Indian languages + English**, graduating senior voice handovers, AND the acoustic critic in our **RSI Loop 2 (`TTS → Saaras v4`)**. |
| 6 | **Bulbul / Sarvam's Latest TTS** | `bulbul:v4-flash` & Sarvam's latest expressive TTS model (via encrypted `.env`) | Warm, expressive multilingual replies enhanced by our Roman-numeral & G2P morpheme-boundary normalizer (`normalize_for_speech()`). |
| 7 | **Mayura / Sarvam Translate** | `mayura:v1` (`/translate`) | Cross-lingual Indic query normalization & full native-script translation (`summary`, `spoken_answer`, `checklist`) across **10 Indian languages** (`hi-IN`, `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN`). |
| 8 | **Dictate** | `POST /api/admin/dictate` (in `Avinya Feeder`) | Live spoken circular & SOP dictation for registrars, faculty, advocates, and club leads directly into the Knowledge Graph. |
| 9 | **Content Studio** | `POST /api/admin/briefing` (in `Avinya Feeder`) | 1-click **Multilingual Audio Circular Briefing Studio** generating playable `.wav` orientation/policy bulletins in 10 Indian languages. |

---

## Architecture & Engineering Highlights

### 1. HippoRAG (Personalized PageRank + RRF) + Graphiti Bi-Temporal Staleness
- **Retrieval (`avinya/graph/knowledge_graph.py`):** Enforces `allowed_namespaces` before scoring, blends semantic + lexical rankings via **Reciprocal Rank Fusion (`RRF, k=60`)**, and runs in-memory **NetworkX Personalized PageRank (`nx.pagerank`)** + multi-hop `AMENDS`/`SUPERSEDES`/`WARNS`/`REQUIRES` traversal (<3 ms).
- **Old-Data Control (`avinya/graph/schema.py`):** Every document & node carries `status` (`ACTIVE` | `SUPERSEDED` | `ARCHIVED`) and `effective_year`. Archived docs are excluded, superseded rules are demoted (`×0.55`) while remaining auditable, and admins can click **Mark Outdated / Restore** in `/admin`.
- **Legacy Statute Cross-Referencing & Security (`avinya/blueprints.py`):** Deterministically maps legacy Indian sections (`IPC 420 → BNS 318`, `IPC 302 → BNS 103`, `CrPC 167 → BNSS 187`, `CrPC 154 → BNSS 173`, `IEA 65B → BSA 63`, `CPC Order VII Rule 11`) and blocks prompt-injection / tenant-escape attacks (**100% block rate**).

### 2. Three Bounded, Monotonic Recursive Self-Improvement (RSI) Loops (`avinya/rsi.py`)
1. **RSI Loop 1 — Inference-Time `Sarvam Prism` Reflexion:** When live Prism scores grounding `< 0.85` on an in-domain query, Avinya widens isolated retrieval (`hops=2`, top-5 full OCR chunks), injects Prism's critique into `Sarvam 105B`, and accepts the retry **only if Prism's score strictly rises**.
2. **RSI Loop 2 — Closed-Loop Acoustic Pronunciation RSI (`Sarvam TTS → Saaras v4 STT`):** Feeds generated `.wav` audio back into `Saaras v4` to catch real-world pronunciation bugs and monotonically promotes verified fixes into `storage/speech_lexicon.json`.
3. **RSI Loop 3 — Knowledge-Gap Self-Healing Queue (`/admin`):** Logs anonymized `NEEDS_OFFICIAL_CHECK` blind spots per workspace; once an admin uploads or dictates the missing circular, clicking **Re-Verify & Heal** re-tests open gaps via `Sarvam Prism` (`OPEN → SELF_HEALED`).

### 3. Days 4–5 UX, Conversational Memory & Feedback Loop
- **3-Turn Conversational Memory:** `POST /api/saathi/ask` carries the last 3 Q&A turns via `history` so students, parents, and advocates can ask natural follow-up questions without repeating context.
- **Collapsible Verbatim Source Quotes Drawer:** Every answer card includes a `<details>` drawer showing retrieved `traversed_nodes` summaries and exact clause references for instant verification.
- **User Feedback → RSI Self-Healing Queue:** `👍 Helpful` / `👎 Flag Outdated` buttons (`POST /api/saathi/feedback`) let users flag stale or missing rules straight into the `/admin` RSI Self-Healing Queue (`gap_tracker`) for re-verification.
- **Optional Standalone Local TTS Script (`scripts/local_chatterbox_demo.py`):** Offline demo showing how Avinya's `normalize_for_speech()` and `storage/speech_lexicon.json` also improve local Chatterbox TTS pronunciation alongside Sarvam's latest TTS model.

### 4. Beta Testers Track — Two Concrete TTS Text-Front-End Findings + Fixes
1. **Context-Dependent Text Normalization (TN) Failure on Roman Numerals & Legal Symbols:** Raw TTS turned `"VII or VIII semester"` into `"VII or AIE"` and dropped `"Section"` on `§318`/`§63`. Our pre-TTS normalizer boosted round-trip `TTS → Saaras v4` acoustic accuracy from **`65% → 94% (+29%)`** on university clauses and **`+9%`** on legal clauses without corrupting acronyms (`IITM`, `ATKT`, `5V`).
2. **G2P Out-of-Vocabulary (OOV) Compound-Word Morpheme Mis-segmentation:** Raw TTS mispronounced `"quadcopter"` as `"quadtacter"`. Adding morpheme-boundary splitting (`quadcopter → quad copter`, `DigitalSky → Digital Sky`, `SpeedyBee → Speedy Bee`) in `SpeechLexicon` fixed the phonetic drift cleanly.

---

## Verified Evaluation Benchmarks (`evals/`)

| Eval Suite | Key Metric | Result | Report |
| :--- | :--- | :--- | :--- |
| **Live Sarvam Prism Eval** *(127 OCR'd UGC + IITM + SGBAU pages)* | Faithfulness / Hallucination Risk / Recall Gain | **`97.3%` Faithfulness · `2.7%` Risk · `+25.0 pp` Recall vs Naive RAG** | `evals/run_live_evals.py` |
| **v3 Multi-Product + Security + Blueprints Eval** | Recall / Isolation / Red-Team / Spawn Latency | **`95.2%` Recall (`+13.1 pp`) · `0` Isolation Violations · `100%` Injection Blocked · `5/5` Blueprints (`0.38 ms`)** | `storage/eval_reports/v3_eval_report.md` |
| **Closed-Loop Acoustic RSI (`TTS → Saaras v4`)** | Round-Trip Acoustic Token Accuracy | **University: `65% → 94% (+29%)` · Legal `§318/§63`: `+9%`** | `storage/eval_reports/acoustic_rsi_report.md` |
| **6-Language Expressive TTS Stress Test** | Avg Latency & Warnings (EN/MR/HI/TA/TE/BN) | **`1,794 ms` avg · `0` warnings on 5/6 langs** *(surfaced Telugu code-mixed acronym note)* | `storage/eval_reports/sarvam_product_feedback_draft.md` |
| **Automated CI Regression Suite** | Pytest (Isolation, Temporal, RSI, Blueprints, APIs) | **`15/15` PASSED (`1.26s`)** | `.github/workflows/ci.yml` |

---

## Quickstart & Local Run
```bash
git clone https://github.com/pratik-mk25/avinya-saathi.git
cd avinya-saathi
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Add SARVAM_API_KEY from https://indus.sarvam.ai/key-management
uvicorn app.main:app --reload --port 8055
```
- **Pipeline Showcase Hub:** http://localhost:8055/hub
- **Voice Portal (`Avinya Saathi`):** http://localhost:8055/?workspace=vihang_club (or `iit_madras`, `legal_advocate`, `ssgmce_shegaon`)
- **Admin Studio (`Avinya Feeder`):** http://localhost:8055/admin
- **Run Tests & Evals:**
```bash
SARVAM_API_KEY="" PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -v
PYTHONPATH=. python -m evals.run_v3_evals
```

---

## Build Sprint Log
- **Day 1 (Dec 25):** Two-Portal architecture (`Avinya Feeder` + `Avinya Saathi`), 7 Sarvam integrations, Knowledge Graph, UX4G-accessible UI, and behind-the-scenes Eval harness.
- **Day 2 (Dec 26):** 612 real official PDF pages OCR'd (UGC, IITM, SGBAU/SSGMCE, Vihang Club), Vercel Fluid Compute live deploy (`https://avinya-saathi.vercel.app/hub`), 3 Flagship Products (Club · University · Legal), 3 Bounded RSI Loops (`65% → 94%` acoustic proof), 1-Click Domain Blueprints, HippoRAG PPR+RRF, Graphiti bi-temporal staleness tagging, Bulk Large-PDF Auto-Splitter, and `15/15` CI tests.
- **Day 3 (Dec 27):** G2P OOV compound-word morpheme-splitting finding (`"quadcopter"` → `"quad copter"`), warmer expressive voice mentoring prompt, Stranger-Test UX onboarding polish, and full README + eval documentation overhaul.
- **Days 4–5 (Dec 28–29):** 3-turn conversational memory (`history` on `/api/saathi/ask`), collapsible Verbatim Source Quotes drawer, `👍/👎 Flag Outdated` feedback wired into the RSI Self-Healing Queue, and optional standalone local Chatterbox script (`scripts/local_chatterbox_demo.py`).
