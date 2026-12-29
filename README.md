# AVINYA — Evaluation-Driven Sovereign Indian Voice AI

> **Sarvam Year-End Hackathon (Dec 25 – 30, 2026) · Team Avinya · Track: `Beta Testers`**  
> **Jury Evidence Brief (Start Here — Playable Audio Proofs + 520-Sample Benchmarks):** https://avinya-saathi.vercel.app/jury  
> **Avinya Intelligence Lab (15-Persona Evaluation Swarm):** https://avinya-saathi.vercel.app/intelligence-lab · **Live Front Door (`/hub`):** https://avinya-saathi.vercel.app/hub  
> **11-Language Tongue-Twister Acoustic RSI Arena:** https://avinya-saathi.vercel.app/beta-lab · **Admin Studio (Read-Only Jury Mode):** https://avinya-saathi.vercel.app/admin  
> **Interactive OpenAPI Docs:** https://avinya-saathi.vercel.app/docs · **Demo & Shot List:** [`DEMO.md`](DEMO.md)

## Product Showcase (Team Avinya Architecture & Live Production)

![Team Avinya — 6-Stage Sovereign Voice AI Pipeline & Verified Proof](docs/team-avinya-showcase.png)

| Jury Evidence Brief (`/jury` — Playable Before/After Audio + 520 Samples) | Focused Front Door (`/hub` — Zero-Confusion Entry) |
| :--- | :--- |
| ![Avinya Jury Evidence Brief](docs/screenshots/01-jury-proof-lab.png) | ![Avinya Front Door](docs/screenshots/02-hub-front-door.png) |

| Flagship Live Voice Mentor (`/?workspace=vihang_club` — 10 Indian Languages) | Two-Portal Sovereign Architecture |
| :--- | :--- |
| ![Vihang Club Voice Saathi](docs/screenshots/03-vihang-voice-saathi.png) | ![Avinya Two-Portal Voice Architecture](docs/architecture-wireframe.png) |

---

## Positioning: Why Avinya Fits the `Beta Testers` Track
Avinya is an **evaluation-driven Indian voice AI system** built to solve two real failures across Indian technical clubs, universities, and law chambers: **institutional amnesia** (graduating seniors/leads leaving with unwritten know-how) and **dense, amended multilingual regulations** (hundreds of pages of ordinances, circulars, and BNS/BNSS/BSA 2023 statutes).

What differentiates Avinya for the **Beta Testers** track is that it does not stop at building a multilingual GraphRAG voice assistant — it **systematically detects speech, privacy, retrieval, and pragmatic failures on practical Indian use cases, applies deterministic generalized fixes, and measures round-trip improvement** across both standard and Sarvam's latest expressive TTS model.

### End-to-End 6-Stage Pipeline & 10 Capability-Improvement Tactics (Full Nuanced Walkthrough on [`/jury`](https://avinya-saathi.vercel.app/jury))
1. **Stage 1 — Admin Feeder (Document AI + Saaras v4 + Sarvam 105B + Privacy Gate):** 612 real PDF pages OCR'd (25-page auto-chunking + SHA-256 disk cache), senior voice handovers transcribed, fast KG extraction (`reasoning_effort="none"` + JSON mode: `9.2s → 0.83s`), and `avinya/privacy.py` blocking sensitive records before indexing.
2. **Stage 2 — Isolated Bi-Temporal HippoRAG:** `434` permanently scrubbed public nodes & `400` docs (`50` restricted placement/account docs scrubbed, `0` PII leaks), 1.48 MB float16 `EmbeddingGemma 2` `.npz` + NetworkX PPR over `AMENDS`/`SUPERSEDES` edges + `ACTIVE/SUPERSEDED/ARCHIVED` staleness tags.
3. **Stage 3 — Active Call Voice Ingress & Bidirectional Language Lock:** Hands-free `Active Call` loop, adaptive VAD (`0.68s/0.95s/1.55s`), `<100ms` pre-synthesized real Sarvam backchannels, `Saaras v4` (`mode="translate"` for EN lock), `Mayura v1` bidirectional checks + Devanagari `ळ`/lexical Hindi↔Marathi separation, and 3-turn ordered-source memory (`avinya/memory.py`).
4. **Stage 4 — Explanatory Synthesis & Concurrent Prism Gate:** Greeting fast-path (`1.63s`) or `Sarvam 105B Conversations` producing both a warm explanatory spoken reply (`<= 400` chars, single fast TTS chunk) and a Detailed Explanation breakdown, verified via concurrent `ThreadPoolExecutor` `Sarvam Prism` + speculative TTS (`~6.2s → 3.88s`) + bounded RSI Loop 1 reflexion.
5. **Stage 5 — 6-Stage Safety-First Emotion + Acoustic TN + 11-Lang Tongue-Twister RSI → TTS:** Strict 6-stage emotion hierarchy (`20/20` dev + `24/24` fresh holdout after fixing literal hazard/illness overrides caught in our 75-case audit), NeMo/Indic/Wordninja pre-TTS normalizer (`+11.1 pp` on 120 samples; `+47.4 pp` Legal § accuracy on repaired Unicode/polarity-aware 400-sample blind audit), 11-language tongue-twister phonetic cleaner (`10/11` monotone gate, Odia `+14.29 pp`, Malayalam regression caught & rejected), and lossless multi-chunk WAV stitching.
6. **Stage 6 — Safe Opt-In Live Web Fallback & RSI Self-Healing Queue:** SSRF-guarded Wikipedia + DuckDuckGo Instant API rescue (`allow_web_search=False` by default in API for closed-book evals; toggled ON in UI with `LIVE WEB VERIFIED` badges + clickable URLs, blocked on PII/injection/cross-workspace/fictional queries), plus `👍/👎 Flag Outdated` feeding RSI Loop 3 and `56/56` pytest CI green.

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
| 3 | **Token Factory** | `embeddinggemma-2` (`/v2/embeddings`) | Dual-level semantic retrieval over **434 scrubbed public nodes & 400 public docs** (`50` restricted placement/account docs permanently scrubbed; `0` PII leaks), quantized into a **1.48 MB float16 `.npz`** for zero-cost Vercel cold starts. |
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
Every one of 30 practical Indian sentences (6 categories × 5 cases) was synthesized across 4 strictly comparable conditions and transcribed back via **Saaras v4 STT** (`evals/run_v01_beta_tts_benchmark.py`, JSON in `evals/v01_beta_tts_results.json` & `app/static/benchmarks/v01_beta_tts_results.json`, full report in `storage/eval_reports/v01_beta_tts_benchmark.md`). We report **both** our primary **Standardized Accuracy** (`acoustic_standardized_accuracy` — Whisper/NeMo-ITN/Indic-NLP symmetric normalization applied identically to A, B, C, D) and **Legacy Strict Literal Token Accuracy** (`acoustic_token_accuracy`) side by side:

| Condition | Model | Input | Standardized Accuracy (Primary) | Strict Literal Accuracy | Avg TTS Latency | API Warnings |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| **A** | Standard Sarvam TTS (`bulbul:v4-flash`) | Raw | `90.1%` | `69.2%` | `1,321 ms` | `0` |
| **B** | Standard Sarvam TTS (`bulbul:v4-flash`) | Avinya Normalized | **`94.4%`** (`+4.4 pp`) | `72.2%` (`+2.9 pp`) | `1,299 ms` | `0` |
| **C** | **Sarvam's latest TTS model** | Raw | `85.5%` | `67.3%` | `2,939 ms` | `0` |
| **D** | **Sarvam's latest TTS model** | Avinya Normalized | **`96.6%`** (**`+11.1 pp`**) | **`73.0%`** (**`+5.7 pp`**) | `1,738 ms` | `0` |

- **Core Beta Finding:** Sarvam's latest expressive TTS model starts **`4.6 pp` lower on raw technical/legal Indian text** than `bulbul:v4-flash` (`85.5%` vs `90.1%` standardized), misreading Roman numerals (`"Order OSIV"` for `Order VII`, `"SIV"` for `VII`), dropping legal section symbols (`§`), leaving raw math comparators (`≥8.5`, `≤2kg`), and slipping on OOV compounds (`"one six L hexactor"` for `16L hexacopter`, `"Quad-core"` for `quadcopter`). With Avinya's normalizer, it jumps **`+11.1 pp`** to **`96.6%`**, overtaking `bulbul:v4-flash` (`94.4%`) with **zero regressions**.
- **Category Gains on Sarvam's Latest TTS Model (C → D, Standardized):** Roman Numerals **`+16.0 pp`** (`82.4% → 98.3%`), Acronyms & Units **`+15.1 pp`** (`83.6% → 98.7%`), Code-Switched Indic **`+12.4 pp`** (`85.1% → 97.5%`), Indian Legal Notation **`+12.3 pp`** (`87.7% → 100.0%`), Unseen Names & Compounds **`+7.6 pp`** (`84.3% → 91.9%`), Engineering Terminology **`+3.2 pp`** (`89.8% → 93.0%`).
- **Honest Case Outcomes (C → D):** Standardized: **`23` improved · `7` unchanged · `0` regressed** · Legacy strict literal: `13` improved · `15` unchanged · `2` regressed (all transparently logged). Listen to live Before/After `.wav` recordings directly on **`/jury`**.
- **Open-Source TN/ITN & Evaluation Inspirations (Pure-Python, Vercel-Safe, Zero Bloat):**
  - [`NVIDIA/NeMo-text-processing`](https://github.com/NVIDIA/NeMo-text-processing) — semiotic ordering & measure/unit expansion (`16L` → `16 litre`, `2kg` → `2 kilogram`, `3.8V` → `3.8 volt`, `≥8.5` → `at least 8.5`).
  - [`Kenpath/indic-text-normalization`](https://github.com/Kenpath/indic-text-normalization) & [`AI4Bharat/indic-numtowords`](https://github.com/AI4Bharat/indic-numtowords) — Indian currency-before-unit precedence (`₹1.5L` → `1.5 lakh rupees` before `16L`) & code-switched operator verbalization across `hi-IN`/`mr-IN`/`ta-IN`/`te-IN`.
  - [`anoopkunchukuttan/indic_nlp_library`](https://github.com/anoopkunchukuttan/indic_nlp_library) — Unicode NFC/nukta normalization & Indic↔Romanized equivalence for fair code-switched ASR evaluation.
  - [`keredson/wordninja`](https://github.com/keredson/wordninja) (with [`wolfgarbe/SymSpell`](https://github.com/wolfgarbe/SymSpell)) — CamelCase & OOV morph-compound splitting (`IndiaCode` → `India Code`, `AeroVision` → `Aero Vision`, `quadcopter` → `quad copter`, `hexacopter` → `hexa copter`).
  - [`openai/whisper`](https://github.com/openai/whisper) (`EnglishTextNormalizer` / `EnglishNumberNormalizer`), [`kurianbenoy/whisper_normalizer`](https://github.com/kurianbenoy/whisper_normalizer), & [`jitsi/jiwer`](https://github.com/jitsi/jiwer) — symmetric spoken-number↔digit & acronym canonicalization applied identically to both `expected` and `heard` across all 4 conditions.

### 1B. V01-Large — 100-Case × 4-Condition (`400`-Sample) Blind Anti-Cherry-Picking Benchmark
To prove our gains generalize beyond any curated test set, we ran **400 additional live TTS+STT samples** (`evals/run_v01_large_unbiased_benchmark.py`, JSON in `evals/v01_large_100_results.json`, report in `storage/eval_reports/v01_large_100_benchmark.md`) using an **independent ground-truth reference** (never invoking `normalize_for_speech()` or `SpeechLexicon`), scored via exact Levenshtein **Word Accuracy (`1 - WER`)**, **Paired Bootstrap 95% CI** (2,000 resamples), and **Exact Two-Sided Sign Test `p`-value**:

| Blind Evaluation Subset | N | Std Raw (A) | Std Norm (B) | Latest Raw (C) | Latest Norm (D) | Latest Δ (95% CI) | Sign-Test `p` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ALL 100 BLIND CASES (Unbiased)** | 100 | `84.0%` | `87.8%` | `80.8%` | **`85.5%`** | **`+4.64 pp`** `[+1.1, +8.4]` | **`0.0315`** |
| Split 1: KG Summaries Extracted from OCR PDFs (`seed=20261229`) | 50 | `91.3%` | `91.1%` | `88.6%` | **`89.5%`** | `+0.85 pp` `[-0.3, +2.1]` | `0.2101` |
| Split 2: Brand-New Unseen OOD (Law/HW/6 Indic langs) | 50 | `76.7%` | `84.5%` | `73.0%` | **`81.4%`** | **`+8.44 pp`** `[+1.2, +15.6]` | `0.1221` |
| Subset Actually Modified by Avinya TN | 43 | `72.6%` | `83.0%` | `66.6%` | **`77.9%`** | **`+11.31 pp`** `[+3.5, +19.9]` | **`0.0295`** |
| Untouched Control Subset (Plain Prose) | 57 | `92.6%` | `91.4%` | `91.6%` | **`91.2%`** | `-0.38 pp` `[-2.3, +1.0]` | `0.7744` |

- **4 Brand-New Unseen OOD Beta Bugs Surfaced for Sarvam's Team:** `1200KV BLDC` → *"1200 kilovolt"*, `COEP Pune` → *"T.O.P. / KEEP Pune"*, `CAN-FD` → *"Canon FD"*, and real IITM PDF `Quiz-II` → *"QuizzJet"*.

### 1C. Independent 75-Case Adversarial Audit & Remediation (`EVAL-01` → `EVAL-06`)
An independent 75-case adversarial offline audit exposed real defects in our v1 evaluator & pipeline (`11/22` scorer invariants, `10/24` emotion holdout, `1/3` TTS chunk integrity). Rather than hiding them, we fixed every root cause and published the repaired re-scoring honestly (`evals/run_eval_audit_remediation.py`, `storage/eval_reports/eval_remediation_report.md`):
- **Repaired Unicode & Polarity-Aware Scorer (`EVAL-01` + `EVAL-04`):** Preserves all 9 Indic Unicode blocks (`bn`, `pa`, `kn`, `ml`, `od`, `te`, `ta`, `gu`), distinguishes `-12 volts != 12 volts`, `x > 5 != x < 5`, and `₹500 != 500`, and adds `unicode_cer` + regulatory fact-preservation sub-metrics. Re-scoring all 100 saved blind cases honestly shifts aggregate Word Accuracy delta to `+1.55 pp` (`84.4% → 86.0%`, CER `8.6% → 6.5%`, TN-modified `+4.30 pp`, CER `16.1% → 10.9%`), while proving massive gains where regulatory accuracy matters most: **Regulatory Section Accuracy `15.4% → 62.8% (+47.4 pp)`**, **Currency/Unit Accuracy `88.0% → 94.0% (+6.0 pp)`**, and **Numerical & Polarity Accuracy `85.3% → 88.9% (+3.5 pp)`**.
- **Repaired 6-Stage Contextual Emotion Engine (`EVAL-02` + `EVAL-05`):** Re-ordered priority so literal physical hazards (`"battery is on fire"`, `"equipment is not safe"`), Prism verdicts, literal medical context (`"roommate is sick with a fever"`), contextual sarcasm (`"Oh wonderful, scholarship approved!"` → `CELEBRATORY`), and negated positives (`"not happy"`) run BEFORE figurative slang overrides — passing **`20/20` on dev** and **`24/24` on a fresh holdout** (`evals/emotion_holdout_24.json`).
- **TTS Multi-Chunk WAV Stitching, Roman `I–XX` & Hindi/Marathi Separation (`EVAL-03`):** `BulbulTTSService.synthesize()` now stitches up to 4 chunks (~1,920 chars) losslessly via stdlib `wave`, `chunk_for_tts()` preserves every character of overlong tokens, Roman numeral expansion covers `I–XX` (`Schedule XIV → Schedule 14`), and `avinya/pipeline.py` separates Hindi vs. Marathi within Devanagari.

### 2. V02 — 20-Case Adversarial Emotion & Pragmatics Evaluation (`avinya/emotion.py`)
Evaluated on `evals/emotion_adversarial_eval.json` covering hyperbolic humor (`"I literally died"`), slang polarity inversion (`"pure fire"`, `"PID tune is sick"`), ironic sarcasm (`"Great, another crash"`), litotes & hazard negation (`"not bad at all"`, `"no danger here — LiPo already discharged"`), conflicting mixed emotions, and code-switched Hinglish/Marathi idioms (`"maza aa gaya"`, `"hasun hasun pot dukhla"`, `"vaat lagli"`):
- **Pre-V02 Baseline:** `10/20` (`50.0%`)
- **Post-V02 Strict Pass (Primary + Expected Mixed Secondary):** **`20/20` (`100.0%`, `+50.0 pp`)** (`evals/v02_emotion_results.json`, `storage/eval_reports/emotion_eval_report.md`).
- **Response Policy:** When a user is frustrated or sarcastic, Avinya detects `SARCASTIC` and responds calmly/empathetically — never sarcastically.
- **Implemented vs. Roadmap:** Tier 1 phrase-first overrides, negation-scope hazard scrubbing, and Tier 2 multi-cue blended scoring (`550+` cues) are **implemented today**. A Tier 3 LLM discourse pragmatics classifier and large-scale human A/B preference study remain **future roadmap work**.

### 3. 11-Language Tongue-Twister Acoustic RSI & 15-Persona Intelligence Lab
- **11-Language Tongue-Twister Acoustic RSI Engine (`/beta-lab`, `avinya/tongue_twister_rsi.py`, `storage/tongue_twisters_11lang.json`):** Stress-tested **22 classic tongue twisters across all 11 Sarvam languages** (`en`, `hi`, `mr`, `ta`, `te`, `bn`, `gu`, `kn`, `ml`, `pa`, `od`) using `clean_phonetic_rhythm()` + monotone acoustic gate (`TTS → Saaras v4`): **10/11 languages accepted**, **Odia `+14.29 pp`** (`78.6% → 92.9%`, CER `6.7% → 3.3%`), and a **Malayalam regression transparently caught & rejected** by the gate. Includes playable Before/After `.wav` proof pairs in English, Hindi, Marathi, and Odia.
- **Avinya Intelligence Lab — 15-Persona Autonomous Evaluation Swarm (`/intelligence-lab`, `evals/run_intelligence_swarm.py`):** 15 independent multi-turn personas (32 turns across EN/MR/HI/Hinglish, distress, sarcasm, memory, hallucination, privacy, isolation, and strict jury) drove systematic P0/P1 hardening:
  - **Offline 15-Persona Swarm (32 turns):** **`12.5% (4/32) → 100.0% (32/32)`**, **`0` privacy leaks**, **`0` workspace isolation failures**, **`0` regressions** (`SWARM_BASELINE.md`, `SWARM_FAILURES.md`, `SWARM_IMPROVEMENTS.md`, `SWARM_FINAL_REPORT.md`, `JURY_SCORECARD.md` — honest strict score **`86/100`**).
  - **Bounded Live Cloud Batch (4 personas / 9 turns + 3 noisy 14 dB SNR synthetic audio probes):** **`100.0% (9/9)`** task completion and **`0.0%`** average Code-Mix Normalized WER (`codemix_normalized_wer`).
- **Active Voice Call UX & Safe Opt-In Live Web Fallback (`/?workspace=vihang_club`):**
  - Pre-synthesized **real Sarvam voice backchannels** (`<100 ms`), hands-free **`Active Call (Auto-Listen)`** loop with adaptive VAD silence detection (`0.68s / 0.95s / 1.55s`), greeting fast-path (`1.63s`), concurrent `ThreadPoolExecutor` Prism + speculative TTS (`3.88s`), audio-synced live captions, Warm Ivory Editorial UI + Dark Mode, and **explanatory voice + Detailed Explanation screen breakdowns**.
  - **Opt-In Live Public Web Fallback (`avinya/web_search.py`):** Safely falls back to SSRF-guarded Wikipedia + DuckDuckGo Instant JSON APIs (`allow_web_search=True` toggle in UI, `False` by default in API for closed-book evals), gated strictly behind prompt-injection, privacy, and workspace-isolation guards with `LIVE WEB VERIFIED` badges and clickable URLs.

### 4. Retrieval, Grounding, Security & CI Regression Summary
| Eval / Test Suite | Scope | Verified Result | File |
| :--- | :--- | :--- | :--- |
| **Live Sarvam Prism Eval** | 8 real-corpus queries across 127 OCR'd UGC + IITM + SGBAU pages | **`97.3%` avg faithfulness · `2.7%` hallucination risk · `+25.0 pp` recall vs Naive RAG** | `evals/run_live_evals.py` |
| **15-Persona Intelligence Swarm** | 15 personas (32 offline turns) + bounded live (9 turns + 3 noisy audio probes) | **Offline `12.5% → 100.0% (32/32)` · Live `9/9` · `0.0%` code-mix WER · `0` PII/isolation leaks** | `evals/run_intelligence_swarm.py` |
| **v3 Multi-Product & Red-Team Eval** | Multi-workspace + 3 prompt-injection probes + 5 blueprints | **`95.2%` recall (`+13.1 pp`) · `0` isolation leaks · `3/3` prompt-injection probes blocked · `5/5` blueprints (`0.38 ms`)** | `storage/eval_reports/v3_eval_report.md` |
| **11-Lang Tongue-Twister RSI** | 22 tongue twisters across all 11 Sarvam languages (`TTS → Saaras v4`) | **`10/11` monotone gate accepted · Odia `+14.29 pp` (`78.6% → 92.9%`) · Malayalam regression rejected** | `evals/run_tongue_twister_rsi.py` |
| **Automated Pytest Suite** | Isolation, P0 privacy scrub, bi-temporal staleness, NeMo/Whisper TN, Unicode/polarity scorer, 6-stage emotion (20 dev + 24 holdout), multi-chunk WAV stitching, 11-lang tongue-twister RSI, multi-turn ordered-source API memory, active call backchannels, opt-in web search, auth, SSRF, `/jury`, `/intelligence-lab`, MCP | **`56/56` PASSED** | `tests/` |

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
