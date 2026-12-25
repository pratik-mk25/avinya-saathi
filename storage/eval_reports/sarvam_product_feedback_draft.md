# Sarvam AI Product Feedback Draft (+10 Leaderboard Points)
Submit at: https://tally.so/r/EqK2bo  
Registered Email: `pkhadse253@gmail.com` · Project: **Avinya (`github.com/pratik-mk25/avinya-saathi`)**

---

### 1. Sarvam's Latest Expressive TTS Model — Real Pronunciation Bug Found + Before/After Fix!
- **Major real-world pronunciation bug observed:** Indian university ordinances, NEP circulars, and legal documents heavily use **Roman numerals** (`Sem IV`, `Semester V`, `VII or VIII semester`, `Section III`, `Part II`, `Schedule VI`). When sent directly to Sarvam's TTS models, they spell Roman numerals literally as alphabet letters (`"I-V"`, `"V"`, `"V-I-I"`) instead of speaking ordinals (`"fourth"`, `"fifth"`, `"seventh"`, `"eighth"`).
- **How we improved it in Avinya:** We built a context-aware pre-TTS normalizer (`normalize_for_speech()` in `avinya/sarvam/tts.py`) that converts regulatory Roman numerals (`Sem IV` → `Semester fourth`, `VII or VIII semester` → `seventh or eighth semester`, `§6.4` → `Section 6.4`, `≥75%` → `at least 75 percent`) without touching real acronyms (`IIT`, `UGC`, `ATKT`, `5V`). We recorded side-by-side Before/After `.wav` samples proving the jump in listening clarity!
- **Suggestion for Sarvam TTS team:** Add built-in domain-aware Roman-numeral normalization (triggered after academic/legal labels like `Semester`, `Sem`, `Section`, `Part`, `Schedule`, `Article`, `Chapter`, `Ordinance`) inside the TTS text front-end — huge win for India's education, legal, and governance voice apps!
- **What worked great across 6 Indian languages:** Outstanding vocal expressiveness and natural code-mixed pronunciation across English (`<happy>` + `[LAUGH]`), Marathi (`<whisper>` + `SGBAU`, `ATKT`, `HOD`), Hindi (`<fear>` + `4S LiPo`, `F405`, `ESC`), Tamil (`<confused>`), and Bengali (`<happy>`). Average latency was **1,794 ms** vs. **1,384 ms** on `bulbul:v4-flash` (+410 ms overhead), with zero warnings on 5/6 languages.
- **Telugu edge case observed:** On Telugu (`te-IN`) with `<happy>` + code-mixed English acronyms (`UGC NEP 2020`, `UG`) and numerals (`40`, `160`), the API returned: `"Some of the audio could not be quality-checked, so it may contain mistakes."`
- **Tag hygiene suggestion:** Auto-strip XML closing tags (e.g. `</happy>`) server-side, since LLMs occasionally emit closing tags alongside opening emotion tags.

### 2. Sarvam 105B (`sarvam-105b`) Structured JSON Extraction & Reasoning Token Budget
- **Concrete finding:** On structured Knowledge Graph JSON extraction with `max_tokens=2048` and `reasoning_effort="low"`, `sarvam-105b` consumed `2,047` of `2,048` completion tokens in `reasoning_content`, returning `content=None` and `finish_reason="length"` (~9.2s latency).
- **Fix that worked:** Checking `/v2/models` revealed `disable_with: {"reasoning_effort": "none"}`. Combining `reasoning_effort="none"` + `response_format={"type": "json_object"}` dropped KG extraction latency **11×** (9.2s → 0.83s–2.1s) with 0 parse failures across 27 regulatory PDF sections.
- **Suggestion:** Highlight `reasoning_effort="none"` prominently on the Chat Completions structured-output docs page so developers building RAG/extraction pipelines don't accidentally burn credits in reasoning tokens.

### 3. Document AI Parse (`/doc-ai/v1`) & Sarvam Prism (`sarvam-prism`)
- **Document AI Parse:** Blazing fast and accurate — parsed **127 real official pages** (UGC NEP 2020, IIT Madras B.Tech Ordinance 2024, SGBAU/SSGMCE Marathi+English B.E. Gazettes = 559,280 chars) in **~32s total** (~₹63.50), preserving Marathi Devanagari government resolution numbers (`एनइपी-२०२२/प्र.क्र.१०५`) and complex credit tables cleanly.
- **Sarvam Prism (`sarvam-prism`):** 277 ms calibrated multi-question decisions (`choice` + `noul`) were a game-changer for our real-time hallucination gate (achieved **97.3% Faithfulness / 2.7% hallucination risk** in our live eval suite). One small DX note: the `422` error when using `options` instead of `criteria` for `choice` questions was very clear — adding a quick Python `choice` snippet right next to the `noul` snippet at the top of `decisions-api` docs would make onboarding even smoother.
