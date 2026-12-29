# V01 — 30-Case × 4-Condition Comparative Beta TTS Benchmark
**Method:** Each of 30 practical Indian clauses was synthesized across 4 conditions (120 audio samples) and transcribed back via **Saaras v4 STT**. Both **Standardized Accuracy** (Whisper/NeMo-ITN/Indic-NLP symmetric normalization applied identically to A, B, C, D) and **Legacy Strict Token Accuracy** are reported side by side. Model labels strictly follow Beta Testers NDA guidelines.

## Aggregate Results (30 Cases · 120 Audio Samples)
| Condition | Model | Input | Standardized Accuracy (Primary) | Strict Literal Accuracy | Avg TTS Latency | API Warnings |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| **A** | Standard Sarvam TTS (`bulbul:v4-flash`) | Raw | 90.1% | 69.2% | 1321 ms | 0 |
| **B** | Standard Sarvam TTS (`bulbul:v4-flash`) | Avinya Normalized | **94.4%** (`+4.4 pp`) | 72.2% (`+2.9 pp`) | 1299 ms | 0 |
| **C** | **Sarvam's latest TTS model** | Raw | 85.5% | 67.3% | 2939 ms | 0 |
| **D** | **Sarvam's latest TTS model** | Avinya Normalized | **96.6%** (`+11.1 pp`) | 73.0% (`+5.7 pp`) | 1738 ms | 0 |

**Latest Expressive TTS Case Outcomes (C → D, Standardized):** `23` improved · `7` unchanged · `0` regressed (Strict literal: `13` improved · `15` unchanged · `2` regressed).

## Category Breakdown (6 Categories × 5 Cases — Standardized Accuracy)
| Category | Std Raw (A) | Std Norm (B) | Std Gain | Latest Raw (C) | Latest Norm (D) | Latest Gain |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Roman Numerals | 95.0% | 98.2% | +3.2 pp | 82.4% | **98.3%** | **+16.0 pp** |
| Indian Legal Notation | 91.8% | 96.2% | +4.4 pp | 87.7% | **100.0%** | **+12.3 pp** |
| Engineering Terminology | 88.8% | 90.7% | +1.9 pp | 89.8% | **93.0%** | **+3.2 pp** |
| Code-Switched Indic | 86.9% | 91.9% | +5.0 pp | 85.1% | **97.5%** | **+12.4 pp** |
| Acronyms & Units | 85.3% | 100.0% | +14.7 pp | 83.6% | **98.7%** | **+15.1 pp** |
| Unseen Names & Compounds | 92.5% | 89.5% | -3.0 pp | 84.3% | **91.9%** | **+7.6 pp** |

## Top Improvements & Honest Regressions (Sarvam's Latest TTS Model: Raw C vs. Normalized D)
| ID | Category | Raw C | Norm D | Delta | Strict C→D | Raw Heard (`Saaras v4`) | Normalized Heard (`Saaras v4`) |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| `ACR-05` | Acronyms & Units | 69% | 100% | +30.8 pp | 50%→67% | HSCBAU Ordinance 6.4 requires greater than or equal to forty credits for UG | SGBAU Ordinance, Section 6.4 requires at least forty credits for UG certifi |
| `IND-04` | Code-Switched Indic | 70% | 100% | +30.0 pp | 58%→83% | IT Madras B.Tech Honours-க்கு greater than or equal to 8.5 CGPA வேணும். | IIT Madras B.Tech Honours-க்கு, at least 8.5 CGPA வேணும். |
| `ROM-01` | Roman Numerals | 75% | 100% | +25.0 pp | 83%→100% | Internship is offered in SIV or eighth semester after clearing Sem IV. | Internship is offered in seventh or eighth semester after clearing semester |
| `LEG-01` | Indian Legal Notation | 75% | 100% | +25.0 pp | 36%→45% | Under CPC Order, OSIV Rule eleven and BNS three hundred and eighteen, attac | Under CPC Order seven Rule eleven and BNS Section three hundred and eightee |
| `ROM-04` | Roman Numerals | 80% | 100% | +20.0 pp | 80%→80% | Schedule V and Chapter IX govern the Honours Research Dissertation. | Schedule six and Chapter nine govern the Honours Research Dissertation. |
| `IND-01` | Code-Switched Indic | 69% | 88% | +18.8 pp | 25%→44% | Sem IV के बाद greater than or equal to 75% attendance ज़रूरी है। Sir का exa | Remis 4 के बाद at least 75% attendance ज़रूरी है। Condonation exam cell रोक |
| `ACR-01` | Acronyms & Units | 81% | 100% | +18.8 pp | 62%→81% | Maintain greater than or equal to seventy-five percent attendance and less  | Maintain at least seventy-five percent attendance and up to four eighty-fiv |
| `CMP-02` | Unseen Names & Compounds | 64% | 82% | +18.2 pp | 55%→55% | Vihang Club at SSGMCJA, Shigao, built a one six L agriculture hexactor. | Vihank Club at SSGMC, E-Shegaon built a sixteen litre agriculture hexacopte |
| `ROM-02` | Roman Numerals | 75% | 92% | +16.7 pp | 67%→83% | Review Ordinance IV and Part Two before applying for same V promotion. | Review Ordinance 4 and Part 2 before applying for Remister 5th promotion. |
| `IND-02` | Code-Switched Indic | 87% | 100% | +13.3 pp | 37%→47% | SGBAU-NEP 2020 मध्ये ATKT साठी less than or equal to 4 backlog चालतात आणि H | SGBAU, NEP 2020 मध्ये ATKT साठी up to 4 backlogs चालतात आणि HOD signature ल |
| `ACR-02` | Acronyms & Units | 80% | 93% | +13.3 pp | 60%→73% | Use five volt regulated power for IITM robotic sensors and check CGPA great | Use five volt regulated power for IITM robotic sensors and check CGPA at le |
| `LEG-02` | Indian Legal Notation | 88% | 100% | +12.5 pp | 43%→48% | BNSS 187 grants default bail after sixty or ninety days. Check BNS three hu | BNSS Section one hundred and eighty seven grants default bail after sixty o |
| `CMP-03` | Unseen Names & Compounds | 90% | 100% | +10.0 pp | 82%→82% | Avinya software and Tesseract hardware deployed Aero Vision on a Quad-core. | Avinya software and Tesseract hardware deployed AeroVision on a quadcopter. |
| `CMP-05` | Unseen Names & Compounds | 90% | 100% | +10.0 pp | 67%→75% | Run paperweight STM, three tube bench tests with Speedy B and quadcopters s | Run paperweight STM32 bench tests with speedy B and quadcopters safely. |
| `ROM-03` | Roman Numerals | 91% | 100% | +9.1 pp | 82%→100% | Students in semesters 3 and IV must complete Module 2 Labs. | Students in semesters third and fourth must complete Module 2 labs. |
| `ROM-05` | Roman Numerals | 91% | 100% | +9.1 pp | 91%→91% | Submit Annexure 3 to the Exam Cell before year of registration. | Submit Annexure 3 to the Exam Cell before Year 4th registration. |
| `LEG-03` | Indian Legal Notation | 91% | 100% | +9.1 pp | 73%→73% | Article twenty-one and Section three of Schedule I protect fundamental righ | Article twenty-one and Section three of Schedule one protect fundamental ri |
| `LEG-05` | Indian Legal Notation | 92% | 100% | +8.3 pp | 83%→83% | Under clause IV of the High Court Rules, carry Part Two annexures. | Under clause four of the High Court Rules, carry Part Two annexures. |
| `ENG-04` | Engineering Terminology | 67% | 75% | +8.3 pp | 57%→50% | Use ARI4130 chromoly tubing and verify AIS156 thermal runaway alerts. | Use AISI4130 chromoly tubing and verify AIS one hundred and fifty six therm |
| `ENG-01` | Engineering Terminology | 92% | 100% | +7.7 pp | 86%→86% | Connect the lab smoke stopper before plugging a 4S LiPo into PDDB F405. | Connect the lab smoke stopper before plugging a four S LiPo into Speedy B F |
| `ACR-04` | Acronyms & Units | 93% | 100% | +7.1 pp | 80%→87% | Link your ABC ID on UGC DigiLocker and verify one point five rupees L schol | Link your ABC ID on UGC DigiLocker and verify one point five lakh rupees sc |
| `LEG-04` | Indian Legal Notation | 93% | 100% | +6.7 pp | 57%→52% | File an e-FIR under BNSS 173 and sign within three days to avoid rejection. | File an EFIR under BNSS Section one hundred and seventy-three and sign with |
| `ACR-03` | Acronyms & Units | 94% | 100% | +5.6 pp | 70%→70% | DGCA allows flights up to four hundred feet AGL in green zones for less tha | DGCA allows flights up to four hundred feet AGL in green zones for up to tw |
| `ENG-02` | Engineering Terminology | 100% | 100% | +0.0 pp | 100%→100% | Verify XT60 polarity and ESC continuity on the STM32G070 flight controller. | Re-verify XT60 polarity and ESC continuity on the STM32G070 flight controll |
| `ENG-03` | Engineering Terminology | 100% | 100% | +0.0 pp | 94%→94% | Discharge Li-ion packs to 3.8 volt per cell and enforce ISO 10218-E stop li | Discharge Li-ion packs to 3.8 volt per cell and enforce ISO 10218-E stop li |
| `ENG-05` | Engineering Terminology | 90% | 90% | +0.0 pp | 90%→90% | Test the Tomoid Propeller Thrust Stand and NRF24L01 telemetry link. | Test the Toronid propeller thrust stand and NRF24L01 telemetry link. |
| `IND-03` | Code-Switched Indic | 100% | 100% | +0.0 pp | 50%→50% | 4S, LiPo लगाने से पहले smoke stopper check करो, F405 ESC जल सकता है। | 4S LiPo लगाने से पहले smoke stopper check करो, F405 ESC जल सकता है। |
| `IND-05` | Code-Switched Indic | 100% | 100% | +0.0 pp | 70%→70% | UGC-NEP 2020-లో 40 credits-తో UG certificate వస్తుంది. | UGC-NEP 2020-లో 40 credits-తో UG certificate వస్తుంది. |
| `CMP-01` | Unseen Names & Compounds | 100% | 100% | +0.0 pp | 64%→64% | Register your one point eight kilogram micro quadcopter on Digital Sky befo | Register your one point eight kilogram micro quadcopter on Digital Sky befo |
| `CMP-04` | Unseen Names & Compounds | 78% | 78% | +0.0 pp | 67%→67% | Nyaya SathiChecks Bharatiya Nagarik Suraksha Sanhita AND India Code | Nyaya SathiChecks Bharatiya Nagarik Suraksha Sanhita AND India Code |
