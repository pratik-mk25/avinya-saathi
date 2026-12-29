# V01-Large — 100-Case × 4-Condition (400-Sample) Blind Unbiased Beta TTS Benchmark

**Anti-Cherry-Picking Design:**
- **Split 1 (`50` cases):** Deterministically sampled (`seed=20261229`) verbatim sentences directly from our real OCR'd institutional PDFs (`IIT Madras`, `SGBAU/SSGMCE`, `UGC NEP 2020`, `Vihang Club`, `DGCA`, `Robotics`, `Motorsports`).
- **Split 2 (`50` cases):** Brand-new unseen Out-of-Distribution (OOD) sentences (Indian tax/SEBI/RBI/CrPC/IBC law, robotics/embedded/CAN-FD/BLDC hardware, unseen Indian institutions, 10 plain everyday control sentences, and 6 Indic languages: `hi-IN`, `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`).
- **Primary Metric:** Exact Levenshtein **Word Accuracy (`1 - WER`)** via symmetric ITN standardization applied identically to all 4 conditions (`A`, `B`, `C`, `D`), with **Paired Bootstrap 95% CI** and **Exact Two-Sided Sign Test `p`-value**.

## Aggregate Results Across All 100 Cases (400 Live Audio+STT Samples)
| Subset | N | Std Raw (A) | Std Norm (B) | Std Δ (95% CI) | Latest Raw (C) | Latest Norm (D) | Latest Δ (95% CI) | Sign-Test `p` | C→D Outcomes |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **ALL 100 CASES (Unbiased)** | 100 | 84.0% | 87.8% | +3.76 pp `[+0.8, +6.8]` | 80.8% | **85.5%** | **+4.64 pp** `[+1.1, +8.4]` | `p=0.03154` | 29↑ / 57= / 14↓ |
| Split 1: Real OCR Corpus (50) | 50 | 91.3% | 91.1% | -0.21 pp `[-1.2, +0.9]` | 88.6% | **89.5%** | **+0.85 pp** `[-0.3, +2.1]` | `p=0.2101` | 11↑ / 34= / 5↓ |
| Split 2: Unseen OOD (50) | 50 | 76.7% | 84.5% | +7.72 pp `[+2.2, +13.7]` | 73.0% | **81.4%** | **+8.44 pp** `[+1.2, +15.6]` | `p=0.1221` | 18↑ / 23= / 9↓ |
| Subset Modified by TN | 43 | 72.6% | 83.0% | +10.38 pp `[+4.5, +16.9]` | 66.6% | **77.9%** | **+11.31 pp** `[+3.5, +19.9]` | `p=0.02945` | 22↑ / 12= / 9↓ |
| Subset Untouched by TN (Control) | 57 | 92.6% | 91.4% | -1.24 pp `[-2.3, -0.3]` | 91.6% | **91.2%** | **-0.38 pp** `[-2.3, +1.0]` | `p=0.7744` | 7↑ / 45= / 5↓ |

## Top 10 Unseen OOD Failures Still Remaining (Actionable Product Research for Sarvam)
| ID | Category | Lang | D Word Acc | Raw Input | Saaras v4 Heard (Condition D) |
| :--- | :--- | :--- | ---: | :--- | :--- |
| `OOD-47` | OOD Indic Multilingual | `te-IN` | 11.1% | B.Tech Honours kosam ≥8.0 CGPA maintain cheyali. | బీటెక్ ఆనర్ కోసం అట్లీస్ట్ 8.0 సీజీపీఏ మెయింటైన్ చేయాలి. |
| `OOD-49` | OOD Indic Multilingual | `bn-IN` | 20.0% | Scholarship pabar jonno ≥75% attendance thaka darkar. | স্কলারশিপ পাওয়ার জন্য অ্যাটলিস্ট 75% অ্যাটেন্ডেন্স থাকা দরকার |
| `OOD-13` | OOD Hardware & Robotics | `en-IN` | 23.1% | Mount the 1200KV BLDC motor with a 3500mAh Li-Ion pack rated a | Mount the one thousand two hundred kilovolt BLDC motor with a  |
| `CORP-48` | Corpus: DGCA_DRONE_FED | `en-IN` | 29.6% | Nano <=250g, Micro >250g-2kg, Small >2-25kg. All non-Nano dron | Nano up to two hundred and fifty gram, Micro greater than two  |
| `OOD-43` | OOD Indic Multilingual | `mr-IN` | 33.3% | College library ratri 10 paryant chalu rahate ani ID card comp | कॉलेज लायब्ररी रात्री 10 पर्यंत चालू राहते आणि आयडी कार्ड कंपल |
| `OOD-41` | OOD Indic Multilingual | `hi-IN` | 41.2% | Hostel fees bharne ki last date 15 January hai aur ₹5L loan fa | हॉस्टल फीस भरने की लास्ट डेट 15 जनवरी है और 5 लाख रुपये लोन फै |
| `OOD-21` | OOD Indian Entities | `en-IN` | 45.5% | COEP Pune and VNIT Nagpur signed an MoU for SmartIndiaHackatho | T.O.P. Pune and VNIT Nagpur signed an MOU for Smart India Hack |
| `OOD-29` | OOD Indian Entities | `en-IN` | 50.0% | Deploy DeepSight EdgeVision on Jetson Orin Nano for crop monit | Deployed Deep Sight Edge Vision on Jetson Orin Nano for crop m |
| `OOD-11` | OOD Hardware & Robotics | `en-IN` | 57.1% | Configure CAN-FD at 500kbps and verify 12.6V cutoff on the 3S  | Configure in Canon FD at 500 KBPS and verify 12.6 volt cut-off |
| `CORP-09` | Corpus: IIT_MADRAS | `en-IN` | 64.7% | Quiz-II G is scheduled on 08-09-2022 with an interchange of F  | QuizzJet G is scheduled on eighth September twenty twenty-two  |

## Honest Regressions Logged (C → D Word Acc Drop > 0.5 pp)
| ID | Category | Modified? | Raw C | Norm D | Delta | Raw Heard | Norm Heard |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `OOD-41` | OOD Indic Multilingual | True | 94.1% | 41.2% | -52.9 pp | Hostel fees भरने की last date 15 January है, और  | हॉस्टल फीस भरने की लास्ट डेट 15 जनवरी है और 5 ला |
| `OOD-43` | OOD Indic Multilingual | False | 75.0% | 33.3% | -41.7 pp | College library रात्री 10:00 पर्यंत चालू राहते आ | कॉलेज लायब्ररी रात्री 10 पर्यंत चालू राहते आणि आ |
| `OOD-02` | OOD Legal & Finance | True | 100.0% | 76.9% | -23.1 pp | Article nineteen one A protects freedom of speec | Article 191A protects freedom of speech, subject |
| `OOD-18` | OOD Hardware & Robotics | True | 100.0% | 81.8% | -18.2 pp | Keep LifePO4 cells balanced within 0.02 volt dur | Keep LIFEPO 4 cells balanced within 0.02 volt du |
| `OOD-19` | OOD Hardware & Robotics | True | 90.9% | 72.7% | -18.2 pp | Autopilot failover switches to RTR mode if GPS H | Autopilot fails over switches to RTR mode if GPS |
| `OOD-21` | OOD Indian Entities | True | 63.6% | 45.5% | -18.2 pp | KEEP, Pune, and VNIT Nagpur signed an MOU for Sm | T.O.P. Pune and VNIT Nagpur signed an MOU for Sm |
| `OOD-13` | OOD Hardware & Robotics | True | 38.5% | 23.1% | -15.4 pp | Mount the one thousand two hundred kilovolt BLDC | Mount the one thousand two hundred kilovolt BLDC |
| `CORP-05` | Corpus: IIT_MADRAS | False | 100.0% | 87.5% | -12.5 pp | The deadline by which medical leave must be cert | The deadline by which medical leave must be cert |
| `OOD-49` | OOD Indic Multilingual | True | 30.0% | 20.0% | -10.0 pp | Scholarship পাবার জন্য, greater than or equal to | স্কলারশিপ পাওয়ার জন্য অ্যাটলিস্ট 75% অ্যাটেন্ডে |
| `CORP-50` | Corpus: MOTORSPORTS_CLUB | True | 87.5% | 79.2% | -8.3 pp | Bleed dual brake circuits with fresh DOT 4 fluid | Bleed dual brake circuits with fresh DOT-4 fluid |
