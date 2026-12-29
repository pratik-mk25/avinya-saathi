# V02 — 20-Case Adversarial Emotion & Pragmatics Evaluation

- **Pre-V02 Baseline:** `10/20` (`50%`)
- **Post-V02 Strict Pass (Primary + Mixed Secondary):** **`20/20` (`100%`, `+50.0 pp`)**
- **Mixed-Emotion Secondary Recognition:** `2/2`
- **Active Lexicon Cues + Phrase Overrides:** `586`

> **Honest Architecture Boundary:** Implemented today are Tier 1 Phrase-First Overrides (hyperbolic humor, slang inversion, sarcasm, litotes), Negation-Scope Hazard Scrubbing, and Tier 2 Blended Multi-Cue Scoring. When a user is frustrated/sarcastic, Avinya flags `SARCASTIC` and responds calmly/empathetically rather than sarcastically. A full Tier 3 LLM pragmatics classifier remains future roadmap work.

## Category Breakdown
| Category | Passed | Total | Accuracy |
| :--- | ---: | ---: | ---: |
| `hyperbolic_humor` | 3 | 3 | **100%** |
| `slang_polarity_inversion` | 3 | 3 | **100%** |
| `sarcasm_ironic_praise` | 3 | 3 | **100%** |
| `negation_flip` | 3 | 3 | **100%** |
| `mixed_conflicting` | 2 | 2 | **100%** |
| `code_switched_hinglish_marathi` | 4 | 4 | **100%** |
| `domain_safety_legal_academic` | 2 | 2 | **100%** |

## Per-Case Results (All 20 Adversarial Cases)
| ID | Input Snippet | Expected | Predicted (Tag) | Secondary | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `HYP-01` | Bro I literally died when the prof asked if we tested the  | `HUMOUR` | `HUMOUR` (`<happy>`) | — | **PASS** |
| `HYP-02` | You're killing me with that viva story, I'm dead! | `HUMOUR` | `HUMOUR` (`<happy>`) | — | **PASS** |
| `HYP-03` | Our team demoed the inverted hover and the judges were lau | `HUMOUR` | `HUMOUR` (`<happy>`) | — | **PASS** |
| `SLANG-01` | That new carbon-fiber drone frame is pure fire! | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | — | **PASS** |
| `SLANG-02` | Our SpeedyBee F405 PID tune is sick, locked in like rails. | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | — | **PASS** |
| `SLANG-03` | The hackathon pitch went crazy good, insanely good Q&A! | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | — | **PASS** |
| `SARC-01` | Great, another crash on the telemetry server right before  | `SARCASTIC` | `SARCASTIC` (`<confused>`) | — | **PASS** |
| `SARC-02` | Oh wonderful, the exam portal is postponed again! Just lov | `SARCASTIC` | `SARCASTIC` (`<confused>`) | — | **PASS** |
| `SARC-03` | Thanks for nothing, the handbook didn't even list the room | `SARCASTIC` | `SARCASTIC` (`<confused>`) | — | **PASS** |
| `NEG-01` | Honestly the mock interview was not bad at all, pretty con | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | — | **PASS** |
| `NEG-02` | My attendance is 62%, am I eligible for the end-sem exam? | `EMPATHETIC` | `EMPATHETIC` (`<sad>`) | — | **PASS** |
| `NEG-03` | Relax, there is no danger here — the LiPo pack is already  | `WARM_HELPER` | `WARM_HELPER` (`<happy>`) | — | **PASS** |
| `MIX-01` | We won 1st prize at the drone expo, but we lost the protot | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | EMPATHETIC (exp: EMPATHETIC) | **PASS** |
| `MIX-02` | My DigitalSky permit was approved conditionally, but there | `URGENT_WARNING` | `URGENT_WARNING` (`<fear>`) | CELEBRATORY (exp: CELEBRATORY) | **PASS** |
| `CODE-01` | Yaar aaj ke robotics workshop mein maza aa gaya! | `CELEBRATORY` | `CELEBRATORY` (`<happy>`) | — | **PASS** |
| `CODE-02` | Exam paper dekhte hi kaam tamam ho gaya, kuch samajh nahi  | `EMPATHETIC` | `EMPATHETIC` (`<sad>`) | UNCERTAIN | **PASS** |
| `CODE-03` | Are mitra, hasun hasun pot dukhla re tujhya demo mule! | `HUMOUR` | `HUMOUR` (`<happy>`) | — | **PASS** |
| `CODE-04` | Arey boss, deadline chya aadhi ESC jalyamule vaat lagli, p | `EMPATHETIC` | `EMPATHETIC` (`<sad>`) | CELEBRATORY | **PASS** |
| `DOM-01` | Before plugging in the 4S LiPo, should I use a smoke stopp | `URGENT_WARNING` | `URGENT_WARNING` (`<fear>`) | — | **PASS** |
| `DOM-02` | What is the exact scholarship cutoff for Mars campus stude | `UNCERTAIN` | `UNCERTAIN` (`<confused>`) | — | **PASS** |
