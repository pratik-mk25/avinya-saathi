# Avinya · Public Demonstration Guide (`DEMO.md`)

**Same Indian rules. Verified human voice. Can you hear the difference?**

Avinya is live 24/7 with zero sign-up at **https://avinya-saathi.vercel.app/jury** (Jury Evidence Brief) and **https://avinya-saathi.vercel.app/hub** (Front Door). Every benchmark number, audio comparison, and source citation in our demo comes directly from live production runs — zero synthetic placeholders, zero NDA leaks (never exposes any unreleased TTS model ID or preview URL).

---

## Quick Rehearsal From Repository

```bash
git clone https://github.com/pratik-mk25/avinya-saathi.git
cd avinya-saathi
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Offline-safe verification (29/29 tests + 20/20 adversarial emotion eval):
SARVAM_API_KEY="" PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -v
PYTHONPATH=. python -m evals.run_v02_emotion_eval
# Live portal (with SARVAM_API_KEY in .env):
uvicorn app.main:app --port 8055
```

Or open the live deployment directly in any browser (no setup required):
1. Start at **`/jury`** — press Play on **`ROM-01` Before** vs. **`ROM-01` After** to hear the pronunciation fix immediately.
2. Scroll **`01` (120-sample diagnostic)** and **`01B` (400-sample blind anti-cherry-picking stress test)**.
3. Scroll **`02` (20-case adversarial emotion eval: `10/20 → 20/20`)**.
4. Click **`Launch Vihang Voice Bot →`** (`/?workspace=vihang_club`) — ask a live voice/text question in English or Marathi, open **View Exact Source Quotes**, and test **`Nyaya Saathi`** (`/?workspace=legal_advocate`) to confirm zero cross-domain leakage.

---

## 90-Second Shot List & Voiceover Script (For Final Submission Video)

| Seconds | Screen | Voiceover / Subtitle Cue |
| :--- | :--- | :--- |
| **0:00–0:08** | `/jury` — `ROM-01` Before player | *"Same Indian rules. Same voice. Can you hear the difference? Listen to raw TTS reading a real university ordinance."* `[Play ROM-01 Before WAV]` |
| **0:08–0:16** | `/jury` — `ROM-01` After player | *"Now listen after Avinya's deterministic Indian Text Normalizer."* `[Play ROM-01 After WAV]` |
| **0:16–0:26** | `/jury` — Hero KPI strip | *"I'm Pratik from Team Avinya, built for the Beta Testers track. Instead of just wrapping voice APIs, Avinya detects real speech failures, fixes them, and proves the gain with Saaras v4 STT."* |
| **0:26–0:40** | `/jury` — `01` 120-sample table | *"Across 120 live samples on 30 diagnostic Indian clauses, Avinya lifted Sarvam's latest TTS model from 85.5% to 96.6% — plus 11.1 percentage points with zero regressions, hitting 100% on Indian legal notation."* |
| **0:40–0:54** | `/jury` — `01B` 400-sample blind table | *"To prove we didn't cherry-pick, we ran 400 blind live samples across 50 verbatim OCR PDF sentences and 50 unseen out-of-distribution tests: plus 4.64 percentage points overall at p = 0.0315, plus 11.31 pp where normalization triggered, and zero collateral damage on plain prose — while surfacing 4 brand-new bugs for Sarvam's voice team like 1200KV read as kilovolt and COEP read as T.O.P."* |
| **0:54–1:05** | `/jury` — `02` Emotion table | *"For human-sounding delivery, our pre-LLM emotion and pragmatics engine handles slang, sarcasm, negation, and Hinglish/Marathi idioms — jumping from 10/20 to 20/20 on adversarial cases."* |
| **1:05–1:18** | `/?workspace=vihang_club` live query | *"Here is our live Vihang Club voice mentor — 101 real nodes from official PDFs plus DGCA drone rules, speaking like a warm senior in 10 Indian languages with verbatim source quotes and strict language lock."* |
| **1:18–1:25** | `/?workspace=legal_advocate` + `/admin` | *"The exact same pipeline powers IIT Madras and Nyaya Saathi legal chambers with zero cross-tenant leakage, X-Avinya-Admin-Key write protection, SSRF guards, and 29 passing automated tests."* |
| **1:25–1:30** | `/jury` + GitHub URL | *"Avinya: grounded Indian knowledge, verified pronunciation, and actionable Beta Tester evidence — live now."* |

---

## 30-Second Elevator Pitch

> *"Same Indian rules. Verified human voice. Can you hear the difference? I'm Pratik from Team Avinya. Indian voice AI breaks on real campus, engineering, and legal text — misreading Roman numerals, legal section symbols, and technical compounds. Avinya combines 612 OCR'd PDF pages and 97.3% Sarvam Prism grounding with a closed-loop pronunciation and emotion verification engine. Across 520 live audio-plus-Saaras-v4 samples — including a 400-sample blind stress test — Avinya lifts Sarvam's latest TTS model by +4.64 pp overall (p = 0.0315) and +11.31 pp on modified clauses with zero regressions on plain prose, while delivering 4 concrete OOD bug reports back to Sarvam's team."*

---

## NDA & Privacy Pre-Upload Checklist
- Zero private/unreleased TTS model IDs or preview documentation URLs visible in browser, terminal, subtitles, or audio.
- Zero `.env` secrets, API keys, or personal cookies visible in browser chrome.
- Public read-only jury URLs verified (`https://avinya-saathi.vercel.app/jury`, `/hub`, `/?workspace=vihang_club`) with admin mutations locked (`401`).
