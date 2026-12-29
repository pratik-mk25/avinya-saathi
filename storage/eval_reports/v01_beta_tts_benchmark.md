# V01 — 30-Case × 4-Condition Comparative Beta TTS Benchmark
**Method:** Each of 30 practical Indian clauses was synthesized across 4 conditions (120 audio samples) and transcribed back via **Saaras v4 STT** for objective round-trip acoustic token accuracy. Model labels strictly follow Beta Testers NDA guidelines.

## Aggregate Results (30 Cases · 120 Audio Samples)
| Condition | Model | Input | Avg Acoustic Accuracy | Avg TTS Latency | API Warnings |
| :--- | :--- | :--- | ---: | ---: | ---: |
| **A** | Standard Sarvam TTS (`bulbul:v4-flash`) | Raw | 69.1% | 1334 ms | 0 |
| **B** | Standard Sarvam TTS (`bulbul:v4-flash`) | Avinya Normalized | **70.7%** (`+1.6 pp`) | 1323 ms | 0 |
| **C** | **Sarvam's latest TTS model** | Raw | 65.5% | 1766 ms | 0 |
| **D** | **Sarvam's latest TTS model** | Avinya Normalized | **70.7%** (`+5.2 pp`) | 1800 ms | 0 |

**Latest Expressive TTS Case Outcomes (C → D):** `14` improved · `13` unchanged · `3` regressed (honestly recorded below).

## Category Breakdown (6 Categories × 5 Cases)
| Category | Std Raw (A) | Std Norm (B) | Std Gain | Latest Raw (C) | Latest Norm (D) | Latest Gain |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Roman Numerals | 80.2% | 90.8% | +10.6 pp | 73.2% | **89.0%** | **+15.8 pp** |
| Indian Legal Notation | 61.3% | 59.4% | -1.9 pp | 56.6% | **61.3%** | **+4.7 pp** |
| Engineering Terminology | 83.9% | 87.3% | +3.4 pp | 81.9% | **83.5%** | **+1.6 pp** |
| Code-Switched Indic | 52.0% | 49.7% | -2.3 pp | 49.5% | **54.5%** | **+5.0 pp** |
| Acronyms & Units | 64.7% | 70.7% | +6.0 pp | 67.0% | **70.7%** | **+3.7 pp** |
| Unseen Names & Compounds | 72.5% | 66.4% | -6.1 pp | 65.0% | **65.1%** | **+0.1 pp** |

## Top Improvements & Honest Regressions (Sarvam's Latest TTS Model: Raw C vs. Normalized D)
| ID | Category | Raw C | Norm D | Delta | Raw Heard (`Saaras v4`) | Normalized Heard (`Saaras v4`) |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `ROM-01` | Roman Numerals | 75% | 100% | +25.0 pp | Internship is offered in SIV or 8th semester after clearing Sem IV. | Internship is offered in seventh or eighth semester after clearing, Remiste |
| `IND-01` | Code-Switched Indic | 19% | 44% | +25.0 pp | Sem IV के बाद, greater than or equal to 75% attendance ज़रूरी है, Sir, G Exc | अरे उस 4 के बाद at least 75% attendance ज़रूरी है। So the exam cell रोक देग |
| `ACR-01` | Acronyms & Units | 62% | 81% | +18.8 pp | Maintain greater than or equal to seventy-five percent attendance and less  | Maintain at least seventy-five percent attendance and up to four ATKT backl |
| `ROM-03` | Roman Numerals | 73% | 91% | +18.2 pp | Students in semesters three and IV must complete Module two labs. | Students in semesters third and fourth must complete module two labs. |
| `ROM-02` | Roman Numerals | 67% | 83% | +16.7 pp | Review Ordinance IV and Part Two before applying for Sem V promotion. | Review Ordinance 4 and Part 2 before applying for Remester 5th promotion. |
| `ROM-04` | Roman Numerals | 70% | 80% | +10.0 pp | Schedules VIX and Chapter IX govern the Honours Research Dissertation. | Schedule six and Chapter nine govern the Honours Research Dissertation. |
| `ENG-05` | Engineering Terminology | 80% | 90% | +10.0 pp | Tested the torqued propeller thrust stand and NRF24L01 telemetry link. | Test the toroided propeller thrust stand and NRF24L01 telemetry link. |
| `LEG-02` | Indian Legal Notation | 38% | 48% | +9.5 pp | BNSS one hundred and eighty seven Grants default bail after sixty or ninety | BNSS Section one hundred and eighty seven grants default bail after sixty o |
| `ROM-05` | Roman Numerals | 82% | 91% | +9.1 pp | Submit Annexure 3 to the Exam Cell before your IV registration. | Submit Annexure 3 to the Exam Cell before your fourth registration. |
| `LEG-01` | Indian Legal Notation | 36% | 45% | +9.1 pp | Under CPC Order of some Rule eleven and BNS three hundred and eighteen, att | Under CPC Order seven Rule eleven and BNS Section three hundred and eightee |
| `CMP-03` | Unseen Names & Compounds | 73% | 82% | +9.1 pp | Avinya software and Teseract hardware deployed Aero Vision on a quad-core. | Avinya software and Tesseract hardware deployed AeroVision on a quadcopter. |
| `ENG-04` | Engineering Terminology | 50% | 57% | +7.1 pp | Use ARI4130 chromoly tubing and verify AIS156 thermal runway alerts. | Use ARI4130 chromo-li tubing and verify AIS 156 thermal runaway alerts. |
| `ACR-04` | Acronyms & Units | 80% | 87% | +6.7 pp | Link your ABC ID on UGC DigiLocker and verify one point five rupees L schol | Link your ABC ID on UGC DigiLocker and verify one point five lakh rupees sc |
| `LEG-04` | Indian Legal Notation | 52% | 57% | +4.8 pp | File an e-FIR under BNSS one hundred and seventy-three and sign within thre | File an EFIR under BNSS Section 173 and sign within three days to avoid rej |
| `LEG-03` | Indian Legal Notation | 73% | 73% | +0.0 pp | Article twenty-one and Section three of Schedule I protect fundamental righ | Article twenty-one and Section three of Schedule one protect fundamental ri |
| `LEG-05` | Indian Legal Notation | 83% | 83% | +0.0 pp | Under clause IV of the High Court Rules, carry Part Two annexures. | Under clause four of the High Court Rules, carry part two annexures. |
| `ENG-01` | Engineering Terminology | 86% | 86% | +0.0 pp | Connect the lab smoke stopper before plugging a 4S LiPo into Speedy BF405. | Connect the lab smoke stopper before plugging a four S LiPo into Speedy B F |
| `ENG-03` | Engineering Terminology | 94% | 94% | +0.0 pp | Discharge Li-ion packs to 3.8 volt per cell and enforce ISO 10218 E-stop li | Discharge Li-ion packs to 3.8 volt per cell and enforce ISO 10218-E stop li |
| `IND-02` | Code-Switched Indic | 42% | 42% | +0.0 pp | AGSBAU NEP 2020 मध्ये ATKT साठी less than or equal to 4 backlogs चालतात आणि | SGBAUNEP 2020 मध्ये ATKT साठी up to 4 backlogs चालतात आणि HOD signature लाग |
| `IND-03` | Code-Switched Indic | 50% | 50% | +0.0 pp | 4S LiPo लगाने से पहले, smoke stopper check करो, F405 ESC जल सकता है। | 4S LiPo लगाने से पहले, smoke stopper check करो, F405 ESC जल सकता है। |
| `IND-04` | Code-Switched Indic | 67% | 67% | +0.0 pp | IIT Madras B.Tech Honours, K> or = 8.5 CGPA வேணும். | IIT Madras B.Tech Honours KG T greater than or equal to 8.5 CGPA வேணும். |
| `IND-05` | Code-Switched Indic | 70% | 70% | +0.0 pp | UGC-NEP 2020-లో 40 credits-తో UG certificate వస్తుంది. | UGC-NEP 2020-లో 40 credits-తో UG certificate వస్తుంది. |
| `ACR-03` | Acronyms & Units | 70% | 70% | +0.0 pp | DGCA allows flights up to four hundred feet AGL in green zones for less tha | DGCA allows flights up to four hundred feet AGL in green zones for up to tw |
| `ACR-05` | Acronyms & Units | 56% | 56% | +0.0 pp | HGBAU, Ordinance 6.4 Requires greater than or equal to 40 credits for UG ce | SGBAU Ordinance, Section 6.4 requires greater than or equal to forty credit |
| `CMP-01` | Unseen Names & Compounds | 64% | 64% | +0.0 pp | Register your one point eight kilogram micro quadcopter on Digital Sky befo | Register your one point eight kilogram micro quadcopter on Digital Sky befo |
| `CMP-02` | Unseen Names & Compounds | 55% | 55% | +0.0 pp | Vihang Club at SSGMC Ighe Shigao built a one six L agriculture hexacopter. | Vihang Club at SSGMC, Shigaon built a one six L agriculture hexacopter. |
| `CMP-04` | Unseen Names & Compounds | 67% | 67% | +0.0 pp | Nyaya SathiChecks Bharatiya Nagarik Suraksha Sanhita AND India Code | Nyaya SathiChecks Bharatiya Nagarik Suraksha Sanhita AND India Code |
| `ACR-02` | Acronyms & Units | 67% | 60% | -6.7 pp | Use five volt regulated power for IITM robotics sensors and check CGPA grea | Use five volt regulated power for IITM robotic sensors and check CGPA great |
| `CMP-05` | Unseen Names & Compounds | 67% | 58% | -8.3 pp | Run paperweight, STM32 bench tests with SpeedyB and quadcopters safely. | Run paperweight STM-32 bench test with speedy B and quadcopters safely. |
| `ENG-02` | Engineering Terminology | 100% | 91% | -9.1 pp | Verify XT60 polarity and ESC continuity on the STM32G070 flight controller. | Re-evaluate XT60 polarity and ESC continuity on the STM32G070 flight contro |
