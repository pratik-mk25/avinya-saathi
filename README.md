# AVINYA — Evaluation-Driven Sovereign Indian Voice AI

> **Sarvam Year-End Hackathon (Dec 25 – 30, 2026) · Team Avinya · Track: `Beta Testers`**  
> **Jury Evidence Brief (Start Here — Playable Audio Proofs + Benchmarks):** https://avinya-saathi.vercel.app/jury  
> **Pipeline Showcase Hub:** https://avinya-saathi.vercel.app/hub  
> **Interactive Beta Testers Lab:** https://avinya-saathi.vercel.app/beta-lab  
> **Admin Studio (`Avinya Feeder` — Read-Only Jury Mode live):** https://avinya-saathi.vercel.app/admin  
> **Interactive OpenAPI Docs:** https://avinya-saathi.vercel.app/docs

![Avinya Two-Portal Voice Architecture](docs/architecture-wireframe.png)

---

## Positioning: Why Avinya Fits the `Beta Testers` Track
Avinya is an **evaluation-driven Indian voice AI system** built to solve two real failures across Indian technical clubs, universities, and law chambers: **institutional amnesia** (graduating seniors/leads leaving with unwritten know-how) and **dense, amended multilingual regulations** (hundreds of pages of ordinances, circulars, and BNS/BNSS/BSA 2023 statutes).

What differentiates Avinya for the **Beta Testers** track is that it does not stop at building a multilingual GraphRAG voice assistant — it **systematically detects speech and pragmatic failures on practical Indian text, applies deterministic fixes, and measures round-trip acoustic improvement via Saaras v4 STT** across both standard and Sarvam's latest expressive TTS model.

### One Sovereign Pipeline → Three Isolated Flagship Products
| # | Flagship Product | Live Public URL | Isolated Namespace + Shared Regulator |
| :- | :--- | :--- | :--- |
| **1** | **Avinya Chat Bot — Vihang Drone Club** *(SSGMCE Shegaon, `ssgmce.ac.in/vihang/#/`, 101 real nodes / 198 docs)* | https://avinya-saathi.vercel.app/?workspace=vihang_club | `VIHANG_CLUB` + Shared `DGCA_DRONE_FED` |
| **2** | **University Chat Bot — IIT Madras** *(319th Senate B.Tech Ordinance 2024 + UGC NEP 2020)* | https://avinya-saathi.vercel.app/?workspace=iit_madras | `IIT_MADRAS` + Shared `UGC` |
| **3** | **Nyaya Saathi — Legal & Advocates Portal** *(Chambers SOPs + BNS/BNSS/BSA 2023 & CPC Order VII)* | https://avinya-saathi.vercel.app/?workspace=legal_advocate | `LEGAL_CHAMBERS` + Shared `BNS_BNSS_LAW` |
| *+* | **SSGMCE Shegaon (SGBAU)**, **Campus Robotics Club (+IEEE RAS)**, **Motorsports Club (+SAE/MoRTH)**, plus **5 1-Click Domain Blueprints** | https://avinya-saathi.vercel.app/hub | Verified `0` cross-tenant leaks in automated negative tests |

---

## 11 Sarvam Ecosystem Capabilities (Honest Breakdown)
To remain transparent during jury inspection, we clearly distinguish **7 direct Sarvam REST API integrations** from **4 custom product workflows orchestrated over Sarvam's APIs**:

### Direct Sarvam API Integrations (7)
| # | Sarvam API | Model / Endpoint | Role in Avinya |
| :- | :--- | :--- | :--- |
| 1 | **Document AI** | `/doc-ai/v1` Parse (`client.doc_ai.parse`) | OCR'd **612 real official PDF pages** (UGC, IIT Madras, SGBAU/SSGMCE, Vihang Club incl. a 134 MB / 158p patent PDF) with auto 25-page chunking & SHA-256 disk caching. |
| 2 | **Sarvam 105B** | `sarvam-105b` & `sarvam-105b-conversations` (`/v2/chat/completions`) | Typed Knowledge Graph entity/edge extraction (`reasoning_effort="none"` + JSON mode: `9.2s → 0.83s`) and grounded answer synthesis. |
| 3 | **Token Factory** | `embeddinggemma-2` (`/v2/embeddings`) | Dual-level semantic retrieval over **455 nodes & 450 docs**, quantized into a **1.48 MB float16 `.npz`** (`1,078` vectors) for zero-cost Vercel cold starts. |
| 4 | **Sarvam Prism** | `sarvam-prism` (`/v2/systemone`) | Calibrated verdicts (`ELIGIBLE` / `CONDITIONAL` / `NOT_ELIGIBLE` / `NEEDS_OFFICIAL_CHECK`), faithfulness scoring (`97.3%` on 8-case live eval), and RSI Loop 1 Reflexion. |
| 5 | **Saaras** | `saaras:v4` (`/speech-to-text`) | Multilingual voice queries across 10 Indian languages + English, senior voice handovers, and the objective acoustic verifier in our TTS benchmarks. |
| 6 | **Bulbul / Sarvam's Latest TTS** | `bulbul:v4-flash` & Sarvam's latest expressive TTS model (via encrypted env) | Expressive multilingual voice replies paired with Avinya's Roman-numeral, legal-symbol, and compound-word normalizer. |
| 7 | **Mayura Translate** | `mayura:v1` (`/translate`) | Cross-lingual query normalization & full native-script translation (`summary`, `spoken_answer`, `expressive_script`, `checklist`) across **10 Indian languages** (`hi-IN`, `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN`). |

### Custom Workflows Built on Sarvam APIs (4)
| # | Workflow | Endpoint | Underlying Implementation |
| :- | :--- | :--- | :--- |
| 8 | **Live Circular Dictate** | `POST /api/admin/dictate` | Spoken circular/SOP dictation powered by `saaras:v4` + instant KG extraction. |
| 9 | **Multilingual Audio Briefing Studio** | `POST /api/admin/briefing` | 1-click orientation/policy `.wav` bulletins powered by `sarvam-105b` + `mayura:v1` + Sarvam TTS. |
| 10 | **Voice Agents Webhook + SSE Stream** | `POST /api/voice-agent/tool`, `GET /api/voice-agent/stream` | Low-latency structured tool-call & Server-Sent Events bridge for real-time voice agent orchestration. |
| 11 | **Cowork MCP Tool Server** | `GET /api/mcp/tools`, `POST /api/mcp/invoke` | 4-tool Model Context Protocol (`mcp/1.0`) server exposing workspace querying, normalization, and gap flagging. |

---

## Key Beta Testing Evidence & Reproducible Benchmarks (`evals/`)

### 1. V01 — 30-Case × 4-Condition Comparative Beta TTS Benchmark (`120` Audio+STT Samples)
Every one of 30 practical Indian sentences (6 categories × 5 cases) was synthesized across 4 strictly comparable conditions and transcribed back via **Saaras v4 STT** (`evals/run_v01_beta_tts_benchmark.py`, JSON in `evals/v01_beta_tts_results.json`, full report in `storage/eval_reports/v01_beta_tts_benchmark.md`):

| Condition | Model | Input | Avg Acoustic Accuracy | Avg TTS Latency | API Warnings |
| :--- | :--- | :--- | ---: | ---: | ---: |
| **A** | Standard Sarvam TTS (`bulbul:v4-flash`) | Raw | `69.1%` | `1,334 ms` | `0` |
| **B** | Standard Sarvam TTS (`bulbul:v4-flash`) | Avinya Normalized | **`70.7%`** (`+1.6 pp`) | `1,323 ms` | `0` |
| **C** | **Sarvam's latest TTS model** | Raw | `65.5%` | `1,766 ms` | `0` |
| **D** | **Sarvam's latest TTS model** | Avinya Normalized | **`70.7%`** (**`+5.2 pp`**) | `1,800 ms` | `0` |

- **Core Beta Finding:** Sarvam's latest expressive TTS model starts **`3.6 pp` lower on raw technical/legal Indian text** than `bulbul:v4-flash` (`65.5%` vs `69.1%`), misreading Roman numerals (`"Schedules VIX"`, `"Order of some"` for `Order VII`), dropping legal section symbols (`§`), and slipping on OOV compounds (`"quad-core"` for `quadcopter`).
- **Category Gains on Sarvam's Latest TTS Model (C → D):** Roman Numerals **`+15.8 pp`** (`73.2% → 89.0%`), Code-Switched Indic **`+5.0 pp`** (`49.5% → 54.5%`), Indian Legal Notation **`+4.7 pp`** (`56.6% → 61.3%`), Acronyms & Units **`+3.7 pp`** (`67.0% → 70.7%`), Engineering **`+1.6 pp`**, Unseen Compounds **`+0.1 pp`**.
- **Honest Case Outcomes (C → D):** `14` improved · `13` unchanged · `3` regressed (all transparently logged). Listen to live Before/After `.wav` recordings directly on **`/jury`**.

### 2. V02 — 20-Case Adversarial Emotion & Pragmatics Evaluation (`avinya/emotion.py`)
Evaluated on `evals/emotion_adversarial_eval.json` covering hyperbolic humor (`"I literally died"`), slang polarity inversion (`"pure fire"`, `"PID tune is sick"`), ironic sarcasm (`"Great, another crash"`), litotes & hazard negation (`"not bad at all"`, `"no danger here — LiPo already discharged"`), conflicting mixed emotions, and code-switched Hinglish/Marathi idioms (`"maza aa gaya"`, `"hasun hasun pot dukhla"`, `"vaat lagli"`):
- **Pre-V02 Baseline:** `10/20` (`50.0%`)
- **Post-V02 Strict Pass (Primary + Expected Mixed Secondary):** **`20/20` (`100.0%`, `+50.0 pp`)** (`evals/v02_emotion_results.json`, `storage/eval_reports/emotion_eval_report.md`).
- **Response Policy:** When a user is frustrated or sarcastic, Avinya detects `SARCASTIC` and responds calmly/empathetically — never sarcastically.
- **Implemented vs. Roadmap:** Tier 1 phrase-first overrides, negation-scope hazard scrubbing, and Tier 2 multi-cue blended scoring (`550+` cues) are **implemented today**. A Tier 3 LLM discourse pragmatics classifier and large-scale human A/B preference study remain **future roadmap work**.

### 3. Retrieval, Grounding, Security & CI Regression Summary
| Eval / Test Suite | Scope | Verified Result | File |
| :--- | :--- | :--- | :--- |
| **Live Sarvam Prism Eval** | 8 real-corpus queries across 127 OCR'd UGC + IITM + SGBAU pages | **`97.3%` avg faithfulness · `2.7%` hallucination risk · `+25.0 pp` recall vs Naive RAG** | `evals/run_live_evals.py` |
| **v3 Multi-Product & Red-Team Eval** | Multi-workspace + 3 prompt-injection probes + 5 blueprints | **`95.2%` recall (`+13.1 pp`) · `0` isolation leaks · `3/3` prompt-injection probes blocked · `5/5` blueprints (`0.38 ms`)** | `storage/eval_reports/v3_eval_report.md` |
| **Single-Clause Acoustic RSI** | 3 flagship clauses (`TTS → Saaras v4`) | **University: `65% → 94% (+29 pp)` · Legal: `32% → 41% (+9 pp)` · Drone: `59% → 65% (+6 pp)`** | `storage/eval_reports/acoustic_rsi_report.md` |
| **Automated Pytest Suite** | Isolation, bi-temporal staleness, RSI, auth, SSRF, V02 emotion, `/jury`, MCP, Voice Agent | **`26/26` PASSED** | `tests/test_avinya.py` |

---

## Architecture & Production Hardening
- **HippoRAG (PPR + RRF) + Graphiti Bi-Temporal Staleness (`avinya/graph/`):** Strict namespace filtering before scoring, Reciprocal Rank Fusion (`k=60`) + NetworkX Personalized PageRank, plus `ACTIVE` / `SUPERSEDED` / `ARCHIVED` tagging with 1-click **Mark Outdated / Restore**.
- **3 Bounded, Monotonic RSI Loops (`avinya/rsi.py`):** (1) Inference-time `Sarvam Prism` Reflexion, (2) Closed-loop `TTS → Saaras v4` SpeechLexicon promotion, (3) Knowledge-Gap Self-Healing Queue fed by abstentions and user `👎 Flag Outdated` feedback (`POST /api/saathi/feedback`).
- **3-Turn Memory + Source Quotes Drawer (`app/templates/saathi.html`):** Carries the last 3 turns of context and displays verbatim retrieved node quotes alongside `<mark>` highlights.
- **Security & Reliability Hardening (`V03`):**
  - All 11 admin mutation & credit-consuming POST endpoints require `X-Avinya-Admin-Key` in production (`VERCEL=1` or `AVINYA_REQUIRE_ADMIN_AUTH=1`), keeping `/jury`, `/hub`, `/admin` graph views, and `/api/saathi/ask` safely open for judges.
  - SSRF URL guard (`avinya/scraper.py:validate_public_url`) blocks `localhost`, RFC1918 private networks, link-local metadata (`169.254.*`), and non-HTTP schemes on `/api/admin/scrape`.
  - Sliding-window per-IP rate limiter (`30 req/min`) protects live Sarvam API credits.
  - Strict Beta Testers NDA compliance: zero unreleased TTS model IDs or preview documentation URLs in the repository or UI.
- **Optional Post-Hackathon Local TTS Adapter:** `scripts/local_chatterbox_demo.py` demonstrates applying `normalize_for_speech()` + `storage/speech_lexicon.json` offline without modifying default Sarvam TTS.

---

## Quickstart & Reproducible Verification
```bash
git clone https://github.com/pratik-mk25/avinya-saathi.git
cd avinya-saathi
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Set SARVAM_API_KEY
uvicorn app.main:app --reload --port 8055
```
- **Jury Evidence Brief:** http://localhost:8055/jury
- **Pipeline Showcase Hub:** http://localhost:8055/hub
- **Voice Portal:** http://localhost:8055/?workspace=vihang_club (or `iit_madras`, `legal_advocate`, `ssgmce_shegaon`)
- **Admin Studio:** http://localhost:8055/admin

```bash
# Run full automated test suite (offline-safe)
SARVAM_API_KEY="" PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -v

# Re-run V02 adversarial emotion evaluation (offline-safe)
PYTHONPATH=. python -m evals.run_v02_emotion_eval

# Re-run v3 multi-product & security evaluation (offline-safe)
PYTHONPATH=. python -m evals.run_v3_evals

# Re-run V01 30-case x 4-condition comparative TTS benchmark (requires live SARVAM_API_KEY)
PYTHONPATH=. python -m evals.run_v01_beta_tts_benchmark
```
