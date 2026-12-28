# Emotion & Pragmatics Architecture Plan

**Status:** Engineering Blueprint (Design Only)  
**Target System:** Avinya Saathi narration & expressive TTS pipeline  
**Languages Covered:** English (EN), Hindi (HI), Marathi (MR), Tamil (TA), Telugu (TE), Bengali (BN), plus Latin-script code-switched variants (Hinglish, Minglish, Tanglish, Teluglish, Banglish).

---

## 1. Why Naive Keyword Lexicons Fail

A naive word-bag lookup (token -> single emotion label) breaks on real conversational and literary prose because **affect is compositional, pragmatic, and culturally grounded**. Below are the seven exact failure modes observed in expressive narration pipelines.

| # | Failure Mode | Example Utterance | Naive Lexicon Output | Intended Affect | Root Cause |
|---|--------------|-------------------|----------------------|-----------------|------------|
| 1 | **Literal negation** | `"Not bad at all, actually I can't wait to see it."` / `"kuch bura nahi hua"` | `negative` / `sad` (`bad`, `wait`, `bura`) | `relief` / `anticipation` | Token matcher ignores negation scope (`not`, `nahi`, `illai`, `ledu`, `na`) and clause boundaries. |
| 2 | **Figurative hyperbole** | `"I'm literally dying of laughter"` / `"has has ke pet dard ho gaya"` | `grief` / `pain` (`dying`, `dard`) | `joy` / `amusement` | Somatic/violent verbs are used as intensifiers, not literal events. |
| 3 | **Slang polarity inversion** | `"That drop was sick, she killed it!"` / `"kya bawaal performance thi"` | `disgust` / `anger` (`sick`, `killed`, `bawaal`) | `awe` / `admiration` | Colloquial praise reuses negatively valenced base tokens. |
| 4 | **Sarcasm / irony** | `"Oh brilliant, the train is cancelled again."` / `"Waah kya kismat hai"` | `joy` / `admiration` (`brilliant`, `waah`) | `frustration` / `sarcasm` | Positive surface words collide with negative event polarity or ironic discourse markers. |
| 5 | **Mixed / conflicting emotions** | `"I'm proud of her for leaving, even though the house feels empty."` | Single winner (`pride` OR `grief`) | `pride` + `melancholy` | Argmax single-label selection discards secondary affect needed for nuanced prosody. |
| 6 | **Code-switched Indic idioms** | `"chill maar yaar, tension mat le"` / `"dil garden garden ho gaya"` | `anger` (`maar`), `anxiety` (`tension`) | `reassurance` / `joy` | Word-by-word lookup misses multi-word light-verb constructions (`X maar`, `X kar`, `X le`). |
| 7 | **Speaker-vs-context mismatch** | `"'I hate this city,' he whispered, grinning as the rain fell."` | `anger` (`hate`) | `amused` / `tender` | Narrator stance diverges from quoted speech; naive lexicons treat every token as narrator affect. |

**Architectural takeaway:** No amount of flat lexicon expansion fixes modes 1–7. We need **phrase-first composition + negation scope** on the fast path, **pragmatic classification** on ambiguous turns, and **multi-label prosody mapping** at synthesis time.

---

## 2. Three-Tier Hybrid Architecture

```mermaid
flowchart LR
    A["Input Text + Context"] --> B["Tier 1: Deterministic Fast Path\n(Negation + Idiom Graph + 2,000+ Lexicon)"]
    B -->|High confidence & unambiguous| D["Tier 3: Prosody Mapping Layer\n(opening_tag, inline_cue, pacing)"]
    B -->|Ambiguous / Sarcasm / Mixed / CSW| C["Tier 2: Sarvam Prism (/v2/systemone)\nCalibrated Emotion & Sarcasm Classifier"]
    C --> D
    D --> E["Sarvam Latest TTS Model\n(Expressive Synthesis)"]
```

### Tier 1: Deterministic Fast Path (< 2 ms P99, Zero Network)

**Purpose:** Handle clear, unambiguous turns locally with zero API latency and predictable behavior.

**Components:**
1. **Normalizer & Script Detector:**
   - Unicode NFC normalization, repeated-character elongation folding (`soooo` -> `so` with `elongation_boost`), punctuation intensity features (`!`, `?!`, `...`).
   - Token-level script tagging (`Deva`, `Taml`, `Telu`, `Beng`, `Latn`) to detect code-switching density.
2. **Phrase-First Idiom Graph (Longest-Match Trie / Aho-Corasick):**
   - Evaluates multi-word idioms **before** unigrams and **consumes matched spans** so inner tokens cannot leak false polarity (e.g., `"dying of laughter"` consumes `dying`; `"tension mat le"` consumes `tension`).
   - Supports optional wildcard slots up to 2 tokens (e.g., `has * mar gaya`, `can't * enough`).
3. **Negation & Scope Resolver:**
   - Tracks language-specific negators (`not`, `never`, `hardly`, `nahi`, `mat`, `na`, `nako`, `illai`, `vendaam`, `ledu`, `kaadu`, `noi`, `naa`).
   - Scope window: up to **4 tokens** forward (English/Indic SVO) or **2 tokens** backward (Indic SOV post-verbal negation like `"bura nahi tha"`), reset at clause delimiters (`,`, `;`, `but`, `lekin`, `magar`, `pan`, `aanaal`, `kaani`, `kintu`, `—`).
   - Double negation / litotes dampening (`"not bad"` -> mild `positive`/`relief` at 0.55 weight, not strong `joy`).
4. **Weighted Multi-Emotion Lexicon (Target: 2,000+ Cues across EN/HI/MR/TA/TE/BN):**
   - Each entry stores: `(cue, lang, script, emotion_weights: dict[str, float], polarity: float, somatic_flag: bool, slang_flag: bool, min_context_gate: str | None)`.
   - **Target distribution:** ~600 EN (including slang & idioms), ~450 HI/Hinglish, ~250 MR/Minglish, ~250 TA/Tanglish, ~250 TE/Teluglish, ~250 BN/Banglish.
   - Outputs a sparse score vector over the canonical emotion taxonomy (`joy`, `amusement`, `awe`, `admiration`, `relief`, `affection`, `sadness`, `grief`, `anxiety`, `fear`, `anger`, `frustration`, `disgust`, `surprise`, `sarcasm`, `neutral`).
5. **Ambiguity Gate (Escalation Predicate to Tier 2):**
   Escalate to Tier 2 when **any** of the following hold:
   - `top1_score < 0.55` (low confidence on non-neutral utterance with affect cues)
   - `top1_score - top2_score < 0.18` (mixed / competing emotions)
   - `has_sarcasm_marker` (e.g., `"oh great"`, `"waah"`, `"brilliant"` co-occurring with negative event cue or `...` / `?!`)
   - `has_quoted_speech` and quote affect != narrator frame affect
   - `code_switch_ratio >= 0.25` with unmatched Latin-script Indic tokens

### Tier 2: `Sarvam Prism` (`/v2/systemone`) Calibrated Classifier

**Purpose:** Resolve pragmatically complex, sarcastic, mixed-emotion, and unseen code-switched utterances that Tier 1 flags as ambiguous.

**Endpoint:** `Sarvam Prism` (`/v2/systemone`)  
**Input payload:** Current utterance + up to 2 preceding turns of speaker/context (for irony and discourse continuity) + Tier 1 candidate hints.

**Exact Output Schema:**

```json
{
  "primary_emotion": "frustration",
  "secondary_emotion": "amusement",
  "is_sarcastic": true,
  "intensity": 0.72,
  "confidence": 0.86,
  "pragmatic_note": "Positive praise token ('waah') inverted by repeated negative event context."
}
```

| Field | Type | Constraints / Allowed Values | Purpose |
|-------|------|------------------------------|---------|
| `primary_emotion` | `string` (enum) | Canonical 16-label set (`joy`, `amusement`, `awe`, `admiration`, `relief`, `affection`, `sadness`, `grief`, `anxiety`, `fear`, `anger`, `frustration`, `disgust`, `surprise`, `sarcasm`, `neutral`) | Drives Tier 3 `opening_tag` and base prosody profile. |
| `secondary_emotion` | `string \| null` | Same enum or `null` when pure single-emotion | Drives Tier 3 `inline_cue` and nuanced blend (e.g., pride + grief). |
| `is_sarcastic` | `boolean` | `true` / `false` | Overrides literal positive prosody with flat/drawled ironic delivery. |
| `intensity` | `number` | `0.0` to `1.0` (calibrated) | Scales speech rate, pitch excursion, and pause duration. |
| `confidence` | `number` | `0.0` to `1.0` (optional metadata) | Used for telemetry and fallback gating (`< 0.50` -> fall back to Tier 1 / `neutral`). |
| `pragmatic_note` | `string` | Short diagnostic string (optional, non-TTS) | Logged for eval debugging and lexicon expansion loop. |

**Resilience & Cost Control:**
- Timeout budget: 400 ms hard cap with circuit breaker.
- On timeout, rate limit, or schema validation failure: gracefully fall back to Tier 1's best non-conflicting estimate (or `neutral` if polarity conflict is unresolved).
- Cache key: `(normalized_text_hash, prev_turn_hash, lang_hint)` with short TTL for repeated narration segments.

### Tier 3: Prosody Mapping Layer

**Purpose:** Translate the resolved `(primary_emotion, secondary_emotion, is_sarcastic, intensity)` tuple into structured delivery controls for **Sarvam's latest TTS model** (no unreleased model IDs or URLs are referenced here).

**Output Contract:**
- `opening_tag`: Leading emotional delivery hint applied at utterance start.
- `inline_cue`: Optional mid-sentence shift cue placed at the pivot clause (for mixed emotions or quoted speech).
- `pacing_hint`: Relative speaking rate (`slow`, `measured`, `normal`, `brisk`) and pause placement (`short_pause`, `long_pause`, `ellipsis_hold`).
- `punctuation_hint`: Light normalization preserving expressive markers (`!`, `...`, `—`) without over-amplifying.

**Representative Mapping Matrix:**

| Resolved Affect | Intensity | `opening_tag` | `inline_cue` | Pacing & Punctuation Hint |
|-----------------|-----------|---------------|--------------|---------------------------|
| `joy` | `< 0.5` | `warm` | — | `normal`, light lift on clause end |
| `joy` | `>= 0.75` | `excited` | `bright` | `brisk`, preserve single `!` |
| `amusement` | `0.4–0.8` | `playful` | `chuckle_tone` | `normal`, brief beat before punchline |
| `relief` | `>= 0.5` | `relieved` | `exhale_soft` | `measured`, short pause after opening interjection |
| `sadness` / `grief` | `>= 0.6` | `somber` | `soften` | `slow`, `long_pause` at `...` and clause breaks |
| `anxiety` / `fear` | `>= 0.6` | `tense` | `hurried` | `brisk`, tighter inter-word pauses |
| `anger` / `frustration` | `>= 0.65` | `firm` | `sharp` | `measured` (cold) or `brisk` (hot), crisp stops |
| `is_sarcastic = true` | any | `dry` | `deadpan_lift` | `measured`, flatten excitement on praise word, add `short_pause` before ironic kicker |
| Mixed: `pride` + `grief` | `>= 0.5` | `warm` | `bittersweet` (at contrast clause) | `measured`, pause before `but` / `lekin` / `even though` |

**Quoted-speech override:** When Tier 1 detects quotation boundaries, `opening_tag` reflects the narrator frame, while `inline_cue` shifts inside the quote only when the quote's emotion diverges from the narrator frame.

---

## 3. Figurative & Code-Switched Indic Pattern Catalog (12 Categories)

Below are 12 concrete pattern categories with representative multilingual examples and deterministic Tier 1 rules.

| # | Category | Representative Examples (EN / HI / MR / TA / TE / BN) | Naive Failure | Tier 1 Rule |
|---|----------|------------------------------------------------------|---------------|-------------|
| 1 | **Joy / Laughter Hyperbole** | EN: *"dying of laughter"* · HI: *"has has ke mar gaya"* · BN: *"heste heste more gelam"* | `grief` (`dying`/`mar`/`more`) | Match `[laugh_verb] * [death_verb]` -> `amusement` (0.90), suppress death token. |
| 2 | **Shock / Awe Somatic Hyperbole** | EN: *"mind blown"* · HI: *"hosh ud gaye"* · MR: *"doke firle"* · TA: *"shock aayiduchu"* | `fear` / `confusion` | Match somatic idiom in idiom graph -> `awe` / `surprise` (0.80); escalate if negative event nearby. |
| 3 | **Slang Polarity Inversion** | EN: *"sick"*, *"killed it"* · HI: *"bawaal"*, *"faadu"*, *"gajab"* · MR: *"ekdum bhaari"* | `disgust` / `anger` / `heavy` | Tag `slang_flag=true`; require neutral/positive target noun or praising intensifier (`so`, `kya`, `ekdum`) -> `admiration`. |
| 4 | **Litotes (Negated Negative)** | EN: *"not bad"*, *"can't complain"* · HI: *"kuch bura nahi"* · TE: *"em takkuva kaadu"* | `sadness` / `negative` | Negator within scope of negative adjective -> flip to dampened `relief` / `approval` (0.55). |
| 5 | **Sarcastic Praise / Honorifics** | EN: *"Oh brilliant, great job"* · HI: *"waah kya baat hai"* + negative · TA: *"super-aa panniye"* | `joy` / `admiration` | Mark `has_sarcasm_marker=true` when praise token co-occurs with delay/loss/error cue -> escalate to Tier 2. |
| 6 | **Light-Verb Reassurance Idioms** | HI/Hinglish: *"tension mat le"*, *"chill maar"* · MR: *"load nako gheu"* · BN: *"chap niyo na"* | `anxiety` (`tension`, `load`) / `anger` (`maar`) | Phrase-first span `[stress_noun] + [neg_imperative]` or `[relax_verb] + [maar]` -> `relief` / `reassurance`. |
| 7 | **Code-Switched Intensifier Chains** | Hinglish: *"ekdum next level"* · Tanglish: *"semma vibe"* · Teluglish: *"full mass"* | `neutral` (unknown tokens) | Map high-frequency CSW intensifiers (`ekdum`, `semma`, `full`, `bahut`) as multipliers (1.2×–1.4×) on head affect. |
| 8 | **Affectionate Teasing / Kinship Warmth** | HI: *"pagal hai kya"* · MR: *"veda aahes ka"* · BN: *"pagol naki"* | `anger` / `insult` | When paired with laugh/affection markers or soft punctuation (`😊`, `...`), downgrade insult to `amusement` / `affection`; else escalate. |
| 9 | **Fatalistic / Resigned Humor** | EN: *"just my luck"* · HI: *"meri hi kismat kharab hai"* · MR: *"aapla nashibach asa"* | `grief` (over-dramatic) | Phrase match -> `frustration` + `amusement` candidate, cap intensity at 0.55, escalate to Tier 2 for irony calibration. |
| 10 | **Bittersweet Contrast Clauses** | EN: *"happy for you, though I'll miss you"* · HI: *"khushi hai, par yaad aayegi"* | Single winner (`joy` OR `sadness`) | Contrast conjunction (`though`, `par`, `lekin`, `pan`, `kintu`, `aanaal`) splits clause scores into `primary` + `secondary` and flags Tier 2 if close. |
| 11 | **Fear / Anxiety Somatic Idioms** | EN: *"heart sank"*, *"butterflies"* · HI: *"dil baith gaya"* · TA: *"vayiru kalangudhu"* | `neutral` / literal body part | Consume full idiom span -> `anxiety` / `dread` (0.80) or `anticipation` (for `butterflies` in positive context). |
| 12 | **Reported / Quoted Emotion Distancing** | EN: `"'I hate this!' she laughed."` · HI: `"'chhod do,' usne muskurate hue kaha."` | `anger` (`hate`) | Detect quote delimiters + reporting verb (`laughed`, `muskurate hue`); emit dual narrator vs. quote cue and escalate if polarities oppose. |

---

## 4. Phased Rollout Plan

### Phase 1: Hackathon Day 5 (Shippable MVP)
- **Tier 1:** Core normalizer, negation scope resolver (EN + HI/Hinglish), phrase-first idiom graph (~150 highest-frequency patterns from the 12 categories), starter lexicon (~500 weighted cues focused on EN/HI/MR).
- **Tier 2:** Wire `Sarvam Prism` (`/v2/systemone`) behind the ambiguity gate using the exact 4-field schema (`primary_emotion`, `secondary_emotion`, `is_sarcastic`, `intensity`) with 400 ms timeout and Tier 1 fallback.
- **Tier 3:** Implement deterministic mapping table to `opening_tag`, `inline_cue`, and pacing/punctuation hints for Sarvam's latest TTS model.
- **Validation:** Curated 60-sentence golden eval covering all 7 failure modes (emphasis on sarcasm, Hinglish idioms, and mixed emotions).

### Phase 2: Post-Hackathon Production Hardening
- Expand Tier 1 weighted lexicon to **2,000+ cues** with full parity across EN/HI/MR/TA/TE/BN and their Latin-script code-switched variants.
- Add automated **Tier 2 -> Tier 1 flywheel**: mine high-confidence `pragmatic_note` logs to promote recurring idioms into the Tier 1 graph and drive Tier 2 escalation rate below 15%.
- Calibrate `intensity` thresholds per language via listening tests (human MOS / naturalness preference on Sarvam's latest TTS model).
- Introduce CI regression gates: macro-F1 on emotion, sarcasm F1, negation-flip accuracy, and P99 latency budget (< 2 ms Tier 1, < 400 ms Tier 2).
- Add speaker-turn memory window (up to 3 prior turns) and fine-grained quoted-speech prosody switching for long-form storytelling.

---

## 5. Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Over-escalation to Tier 2 hurts latency | Tune ambiguity margin on golden eval; cache repeat narration segments. |
| False negation flips on rhetorical questions | Exclude question-tag endings (`right?`, `hai na?`) from standard negation window. |
| Over-acted TTS delivery on mild text | Cap `intensity` at 0.55 for litotes/resigned humor and enforce smooth `measured` pacing. |
| Lexicon drift across Indic scripts | Store cues in a single versioned schema with script tags and unit tests per category. |
