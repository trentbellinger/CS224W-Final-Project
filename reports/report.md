# Run metrics: IBM AML HI-Small

Generated 2026-12-04 10:52 by `report.py` at commit `daa0a24`. Val: 965,524 txns, 1,036 illicit. Test: 863,900 txns, 1,611 illicit.

**paper** = epoch with the best val F1 at 0.5, scored at 0.5 (Egressy et al.: Multi-PNA+EU 68.16 ± 2.65 test F1, 5 seeds). **ours** = epoch with the best val F1 at its val-tuned threshold, scored at that threshold. Intervals: 95% cluster bootstrap (1000 resamples, paired across runs); they cover the evaluation sample, not training randomness (see §6). Δ is against r0 under the same protocol. Val F1 is the selection metric, so it is biased upward.

## 1. Runs

| run | changes vs r0 | status | train s/epoch | total s/epoch | peak GPU GB |
|---|---|---|---:|---:|---:|
| r0 | (baseline) | done | 264 | 336 | 1.9 |
| b2 | readout txn_acc | done | 296 | 370 | 1.9 |
| c1 | recency on | done | 264 | 337 | 1.9 |
| wide | fan 100 100 | done | 493 | 658 | 3.4 |
| deep | fan 25 10 10 | training, 16/30 epochs | 1096 | 1361 | 7.7 |
| c1_notime | time off, recency on | done | 264 | 337 | 1.9 |
| wide_b2 | fan 100 100, readout txn_acc | training, 15/30 epochs | 538 | 705 | 3.4 |
| deep_b2 | fan 25 10 10, readout txn_acc | training, 0/30 epochs |  |  |  |
| b2_shared | readout txn_acc | done (round 1, paper protocol only) | 286 | 358 | 1.9 |

All runs: seed 1, 30 epochs, batch 1024, hidden 66, w_ce2 6.275, ego shared.

## 2. F1, precision, recall

**paper protocol**

| split | run | epoch | thr | F1 | 95% CI | P | R | flagged | TP | FP | FN | ΔF1 | Δ 95% CI | P(better) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| val | r0 | 19 | 0.50 | 66.89 | [62.3, 71.2] | 78.8 | 58.1 | 764 | 602 | 162 | 434 |  |  |  |
| val | b2 | 10 | 0.50 | 64.10 | [59.5, 68.4] | 81.1 | 53.0 | 677 | 549 | 128 | 487 | -2.79 | [-4.7, -1.0] | 0.00 |
| val | c1 | 24 | 0.50 | 67.71 | [62.8, 72.0] | 84.5 | 56.5 | 692 | 585 | 107 | 451 | +0.82 | [-0.8, +2.3] | 0.85 |
| val | wide | 8 | 0.50 | 64.43 | [59.7, 68.9] | 82.4 | 52.9 | 665 | 548 | 117 | 488 | -2.46 | [-4.6, -0.6] | 0.01 |
| val | c1_notime | 17 | 0.50 | 67.19 | [62.5, 71.1] | 90.7 | 53.4 | 610 | 553 | 57 | 483 | +0.30 | [-1.5, +2.0] | 0.61 |
| val | b2_shared | 21 | 0.50 | 65.88 | [61.0, 70.3] | 78.3 | 56.9 | 752 | 589 | 163 | 447 | -1.01 | [-2.4, +0.5] | 0.10 |
| test | r0 | 19 | 0.50 | 67.38 | [62.9, 71.0] | 67.9 | 66.9 | 1,586 | 1,077 | 509 | 534 |  |  |  |
| test | b2 | 10 | 0.50 | 64.69 | [59.4, 68.8] | 60.3 | 69.8 | 1,867 | 1,125 | 742 | 486 | -2.68 | [-5.0, -0.3] | 0.02 |
| test | c1 | 24 | 0.50 | 71.74 | [67.8, 75.0] | 81.4 | 64.1 | 1,269 | 1,033 | 236 | 578 | +4.36 | [+1.3, +7.5] | 1.00 |
| test | wide | 8 | 0.50 | 68.33 | [63.6, 72.4] | 68.8 | 67.8 | 1,588 | 1,093 | 495 | 518 | +0.96 | [-1.5, +3.6] | 0.77 |
| test | c1_notime | 17 | 0.50 | 76.93 | [73.0, 79.9] | 89.8 | 67.3 | 1,207 | 1,084 | 123 | 527 | +9.56 | [+7.2, +11.9] | 1.00 |
| test | b2_shared | 21 | 0.50 | 67.41 | [62.9, 71.1] | 65.9 | 69.0 | 1,688 | 1,112 | 576 | 499 | +0.04 | [-2.4, +2.2] | 0.51 |

**ours protocol**

| split | run | epoch | thr | F1 | 95% CI | P | R | flagged | TP | FP | FN | ΔF1 | Δ 95% CI | P(better) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| val | r0 | 19 | 0.72 | 68.38 | [63.9, 72.6] | 89.5 | 55.3 | 640 | 573 | 67 | 463 |  |  |  |
| val | b2 | 14 | 0.97 | 66.71 | [62.0, 70.9] | 86.1 | 54.4 | 655 | 564 | 91 | 472 | -1.67 | [-3.1, -0.3] | 0.00 |
| val | c1 | 30 | 0.80 | 68.70 | [63.9, 72.8] | 90.1 | 55.5 | 638 | 575 | 63 | 461 | +0.32 | [-1.1, +1.7] | 0.67 |
| val | wide | 15 | 0.92 | 65.35 | [60.9, 69.6] | 86.5 | 52.5 | 629 | 544 | 85 | 492 | -3.03 | [-5.0, -1.3] | 0.00 |
| val | c1_notime | 16 | 0.57 | 68.21 | [63.7, 72.2] | 88.7 | 55.4 | 647 | 574 | 73 | 462 | -0.17 | [-1.6, +1.2] | 0.40 |
| test | r0 | 19 | 0.72 | 70.83 | [66.8, 74.1] | 79.7 | 63.7 | 1,289 | 1,027 | 262 | 584 |  |  |  |
| test | b2 | 14 | 0.97 | 68.38 | [63.3, 72.5] | 63.9 | 73.6 | 1,855 | 1,185 | 670 | 426 | -2.45 | [-5.1, +0.1] | 0.03 |
| test | c1 | 30 | 0.80 | 70.03 | [66.1, 73.4] | 87.8 | 58.2 | 1,068 | 938 | 130 | 673 | -0.80 | [-4.1, +2.3] | 0.30 |
| test | wide | 15 | 0.92 | 69.33 | [64.6, 73.3] | 68.6 | 70.1 | 1,646 | 1,129 | 517 | 482 | -1.50 | [-4.2, +1.1] | 0.13 |
| test | c1_notime | 16 | 0.57 | 76.16 | [72.5, 79.1] | 89.6 | 66.2 | 1,191 | 1,067 | 124 | 544 | +5.33 | [+2.8, +7.7] | 1.00 |

## 3. Threshold-free metrics

AP = average precision (area under the precision-recall curve). R@P80 = best recall with precision ≥ 80%. Best F1 = F1 at the threshold that is best on that split (an upper bound on test).

**val**

| run | protocol | AP | 95% CI | ΔAP | Δ 95% CI | ROC-AUC | R@P70 | R@P80 | R@P90 | P@R60 | P@R70 | P@R80 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r0 | paper (ep 19) | 64.0 | [58.6, 69.1] |  |  | 0.9864 | 58.9 | 57.9 | 54.9 | 58.9 | 25.7 | 13.8 | 68.4 | 0.72 |
| r0 | ours (ep 19) | 64.0 | [58.6, 69.1] |  |  | 0.9864 | 58.9 | 57.9 | 54.9 | 58.9 | 25.7 | 13.8 | 68.4 | 0.72 |
| b2 | paper (ep 10) | 59.9 | [54.2, 65.1] | -4.1 | [-6.0, -2.2] | 0.9880 | 54.9 | 53.5 | 46.0 | 43.0 | 22.7 | 13.1 | 64.4 | 0.58 |
| b2 | ours (ep 14) | 62.0 | [55.7, 67.4] | -2.0 | [-3.5, -0.6] | 0.9888 | 57.2 | 55.7 | 51.4 | 54.9 | 23.8 | 13.7 | 66.7 | 0.97 |
| c1 | paper (ep 24) | 64.7 | [59.1, 69.6] | +0.7 | [-0.5, +1.9] | 0.9859 | 58.9 | 57.2 | 55.3 | 62.5 | 25.5 | 11.7 | 68.6 | 0.84 |
| c1 | ours (ep 30) | 64.0 | [58.4, 68.8] | -0.0 | [-1.4, +1.4] | 0.9841 | 58.1 | 56.9 | 55.5 | 54.1 | 26.1 | 11.4 | 68.7 | 0.80 |
| wide | paper (ep 8) | 59.5 | [53.5, 64.7] | -4.5 | [-6.6, -2.5] | 0.9880 | 55.4 | 53.6 | 50.7 | 38.9 | 19.8 | 11.4 | 65.2 | 0.64 |
| wide | ours (ep 15) | 60.6 | [54.9, 65.7] | -3.3 | [-5.3, -1.6] | 0.9863 | 55.2 | 53.7 | 50.7 | 42.1 | 22.9 | 11.9 | 65.3 | 0.92 |
| c1_notime | paper (ep 17) | 63.1 | [57.5, 68.0] | -0.9 | [-2.3, +0.5] | 0.9881 | 55.9 | 55.2 | 53.6 | 45.3 | 25.6 | 14.6 | 67.4 | 0.53 |
| c1_notime | ours (ep 16) | 64.5 | [58.8, 69.2] | +0.5 | [-1.0, +2.0] | 0.9892 | 57.5 | 56.6 | 54.4 | 51.8 | 27.4 | 13.7 | 68.2 | 0.57 |
| b2_shared | paper (ep 21) | 62.0 | [56.2, 67.2] | -1.9 | [-3.7, -0.3] | 0.9881 | 58.0 | 56.6 | 54.2 | 52.2 | 25.5 | 13.4 | 67.8 | 0.90 |

**test**

| run | protocol | AP | 95% CI | ΔAP | Δ 95% CI | ROC-AUC | R@P70 | R@P80 | R@P90 | P@R60 | P@R70 | P@R80 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r0 | paper (ep 19) | 68.6 | [63.6, 72.6] |  |  | 0.9839 | 66.4 | 63.6 | 56.7 | 87.3 | 47.7 | 15.9 | 71.6 | 0.83 |
| r0 | ours (ep 19) | 68.6 | [63.6, 72.6] |  |  | 0.9839 | 66.4 | 63.6 | 56.7 | 87.3 | 47.7 | 15.9 | 71.6 | 0.83 |
| b2 | paper (ep 10) | 70.3 | [64.9, 74.9] | +1.8 | [-1.4, +4.9] | 0.9893 | 66.9 | 63.9 | 55.0 | 87.0 | 58.9 | 25.7 | 71.6 | 0.83 |
| b2 | ours (ep 14) | 74.3 | [68.8, 78.5] | +5.7 | [+3.0, +8.5] | 0.9892 | 72.5 | 71.4 | 67.6 | 93.9 | 84.6 | 29.0 | 77.6 | 1.00 |
| c1 | paper (ep 24) | 71.5 | [67.0, 75.3] | +3.0 | [-0.2, +6.4] | 0.9862 | 67.2 | 64.9 | 57.4 | 87.2 | 56.8 | 28.4 | 72.0 | 0.68 |
| c1 | ours (ep 30) | 68.2 | [63.8, 72.1] | -0.3 | [-3.7, +3.5] | 0.9809 | 63.6 | 61.8 | 56.7 | 85.1 | 43.2 | 16.6 | 70.5 | 0.69 |
| wide | paper (ep 8) | 70.8 | [65.1, 75.3] | +2.3 | [-1.3, +5.4] | 0.9894 | 67.5 | 66.1 | 61.1 | 90.5 | 50.4 | 22.7 | 73.5 | 0.78 |
| wide | ours (ep 15) | 72.0 | [66.3, 76.2] | +3.5 | [+0.2, +6.4] | 0.9882 | 69.5 | 67.3 | 62.6 | 92.4 | 68.8 | 22.8 | 74.4 | 0.99 |
| c1_notime | paper (ep 17) | 77.0 | [72.4, 80.5] | +8.5 | [+6.0, +10.9] | 0.9924 | 71.4 | 70.1 | 67.2 | 96.6 | 80.7 | 38.0 | 77.4 | 0.69 |
| c1_notime | ours (ep 16) | 75.7 | [71.5, 79.0] | +7.1 | [+4.6, +9.7] | 0.9918 | 69.5 | 68.0 | 65.9 | 96.4 | 67.2 | 34.1 | 76.4 | 0.76 |
| b2_shared | paper (ep 21) | 70.5 | [65.7, 74.3] | +2.0 | [-0.7, +4.7] | 0.9872 | 68.7 | 66.7 | 62.3 | 91.8 | 59.3 | 15.2 | 74.1 | 0.85 |

## 4. Curves (our-protocol epochs)

![precision-recall](figures/pr.png)

Filled dot: the val-tuned threshold. Hollow: 0.5. Grey arcs: equal F1.

![ROC](figures/roc.png)

Log x-axis: at 0.1% illicit every linear ROC sits in the top-left corner.

![F1 vs threshold](figures/f1_threshold.png)

Dot: each run's val-tuned threshold. On test, the dot's distance below the curve's peak is what the threshold transfer costs.

![training curves](figures/training.png)

Dots: the epoch each protocol picked (ours on the tuned-threshold panels, paper on the 0.5 panels). Faded lines: still training.

![score distributions](figures/scores.png)

Black line: the val-tuned threshold. The end bins hold scores saturated at 0 or 1 in float32.

## 5. Recall per laundering pattern (our-protocol epochs)

![recall per pattern](figures/patterns.png)

Numbers: recall (%). Colour: difference from r0. Row labels: illicit txns / laundering attempts. Bottom row: every run cut at r0's precision on that split, so recall is compared at equal precision.

## 6. Rerun variation: b2 vs b2_shared (same settings and seed)

Paper protocol (b2_shared predates our protocol's saved epoch):

| run | epoch | val F1 | test F1 | test P | test R | val AP | test AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| b2_shared | 21 | 65.88 | 67.41 | 65.9 | 69.0 | 62.0 | 70.5 |
| b2 | 10 | 64.10 | 64.69 | 60.3 | 69.8 | 59.9 | 70.3 |

![rerun](figures/rerun.png)

## 7. B1 quick check: shared vs disjoint evaluation of a trained checkpoint

Same weights re-scored 3× per mode (sampling differs per pass): mean ± std over passes. Checkpoint = the paper-protocol epoch.

| run | checkpoint | split | rule | shared F1 | disjoint F1 | Δ |
|---|---|---|---|---:|---:|---:|
| r0 | best05.pt (ep 19) | val | @0.5 | 66.53 ± 0.08 | 66.31 ± 0.24 | -0.22 |
| r0 | best05.pt (ep 19) | val | tuned | 68.21 ± 0.17 | 68.28 ± 0.23 | +0.06 |
| r0 | best05.pt (ep 19) | test | @0.5 | 67.59 ± 0.15 | 68.80 ± 0.10 | +1.21 |
| r0 | best05.pt (ep 19) | test | tuned | 70.60 ± 0.33 | 72.57 ± 0.48 | +1.98 |
| b2 | best05.pt (ep 10) | val | @0.5 | 64.16 ± 0.39 | 64.76 ± 0.13 | +0.59 |
| b2 | best05.pt (ep 10) | val | tuned | 64.32 ± 0.36 | 65.29 ± 0.17 | +0.98 |
| b2 | best05.pt (ep 10) | test | @0.5 | 64.62 ± 0.13 | 64.34 ± 0.28 | -0.28 |
| b2 | best05.pt (ep 10) | test | tuned | 65.44 ± 1.47 | 66.93 ± 0.38 | +1.49 |
| c1 | best05.pt (ep 24) | val | @0.5 | 67.53 ± 0.17 | 67.84 ± 0.33 | +0.31 |
| c1 | best05.pt (ep 24) | val | tuned | 68.63 ± 0.22 | 69.27 ± 0.24 | +0.64 |
| c1 | best05.pt (ep 24) | test | @0.5 | 71.49 ± 0.43 | 74.33 ± 0.05 | +2.84 |
| c1 | best05.pt (ep 24) | test | tuned | 71.10 ± 0.28 | 74.52 ± 0.19 | +3.43 |
| wide | best05.pt (ep 8) | val | @0.5 | 64.47 ± 0.07 | 65.10 ± 0.09 | +0.63 |
| wide | best05.pt (ep 8) | val | tuned | 65.11 ± 0.05 | 66.04 ± 0.05 | +0.94 |
| wide | best05.pt (ep 8) | test | @0.5 | 68.32 ± 0.00 | 68.51 ± 0.18 | +0.19 |
| wide | best05.pt (ep 8) | test | tuned | 71.83 ± 0.04 | 73.32 ± 0.02 | +1.49 |
| c1_notime | best05.pt (ep 17) | val | @0.5 | 67.34 ± 0.26 | 68.53 ± 0.20 | +1.19 |
| c1_notime | best05.pt (ep 17) | val | tuned | 67.52 ± 0.28 | 68.79 ± 0.24 | +1.27 |
| c1_notime | best05.pt (ep 17) | test | @0.5 | 76.71 ± 0.25 | 80.19 ± 0.07 | +3.49 |
| c1_notime | best05.pt (ep 17) | test | tuned | 76.75 ± 0.12 | 80.16 ± 0.24 | +3.40 |
| b2_shared | best05.pt (ep 21) | val | @0.5 | 66.09 ± 0.31 | 66.07 ± 0.10 | -0.01 |
| b2_shared | best05.pt (ep 21) | val | tuned | 67.97 ± 0.31 | 68.15 ± 0.24 | +0.18 |
| b2_shared | best05.pt (ep 21) | test | @0.5 | 67.27 ± 0.17 | 66.80 ± 0.11 | -0.47 |
| b2_shared | best05.pt (ep 21) | test | tuned | 73.87 ± 0.60 | 73.99 ± 0.24 | +0.12 |

At 0.5, by contamination (an illicit seed is contaminated if it shares an account with another seed of its evaluation batch):

| run | split | group | illicit | recall shared | recall disjoint | Δ recall | precision shared | precision disjoint |
|---|---|---|---:|---:|---:|---:|---:|---:|
| r0 | val | contaminated | 643 | 66.1 | 65.9 | -0.2 | 88.5 | 87.8 |
| r0 | val | clean | 393 | 44.0 | 45.2 | +1.2 | 61.3 | 60.1 |
| r0 | test | contaminated | 1233 | 72.9 | 76.8 | +3.9 | 79.8 | 78.5 |
| r0 | test | clean | 378 | 46.6 | 47.9 | +1.2 | 39.6 | 39.2 |
| b2 | val | contaminated | 643 | 62.6 | 63.1 | +0.5 | 89.7 | 89.5 |
| b2 | val | clean | 393 | 37.5 | 38.7 | +1.2 | 64.2 | 65.2 |
| b2 | test | contaminated | 1233 | 77.3 | 78.1 | +0.8 | 79.3 | 77.4 |
| b2 | test | clean | 378 | 46.5 | 48.1 | +1.6 | 25.8 | 25.9 |
| c1 | val | contaminated | 643 | 66.2 | 66.5 | +0.3 | 92.3 | 93.8 |
| c1 | val | clean | 393 | 40.5 | 42.0 | +1.5 | 67.9 | 64.6 |
| c1 | test | contaminated | 1233 | 70.1 | 76.5 | +6.4 | 86.7 | 86.4 |
| c1 | test | clean | 378 | 43.7 | 45.2 | +1.6 | 60.6 | 58.0 |
| wide | val | contaminated | 643 | 64.1 | 65.2 | +1.1 | 88.0 | 87.4 |
| wide | val | clean | 393 | 34.9 | 35.9 | +1.0 | 68.8 | 68.8 |
| wide | test | contaminated | 1233 | 75.1 | 76.5 | +1.4 | 83.1 | 81.4 |
| wide | test | clean | 378 | 43.7 | 44.9 | +1.1 | 35.3 | 35.4 |
| c1_notime | val | contaminated | 643 | 64.0 | 64.2 | +0.3 | 93.1 | 97.6 |
| c1_notime | val | clean | 393 | 36.2 | 37.2 | +1.0 | 85.4 | 84.6 |
| c1_notime | test | contaminated | 1233 | 74.4 | 79.3 | +4.9 | 92.5 | 95.3 |
| c1_notime | test | clean | 378 | 42.2 | 44.1 | +1.9 | 77.6 | 76.9 |
| b2_shared | val | contaminated | 643 | 66.4 | 66.0 | -0.4 | 87.9 | 87.9 |
| b2_shared | val | clean | 393 | 42.6 | 43.0 | +0.4 | 60.4 | 60.8 |
| b2_shared | test | contaminated | 1233 | 75.4 | 76.9 | +1.5 | 80.8 | 76.9 |
| b2_shared | test | clean | 378 | 47.3 | 48.1 | +0.8 | 33.5 | 33.8 |

## 8. Data: illicit transactions per split

| split | txns | illicit | illicit % | attempts | not in a pattern % |
|---|---:|---:|---:|---:|---:|
| train | 3,248,921 | 2,530 | 0.078 | 220 | 48.1 |
| val | 965,524 | 1,036 | 0.107 | 157 | 36.6 |
| test | 863,900 | 1,611 | 0.186 | 183 | 23.0 |

| pattern | train txns / attempts | val txns / attempts | test txns / attempts |
|---|---:|---:|---:|
| Bipartite | 148 / 27 | 49 / 9 | 66 / 20 |
| Cycle | 122 / 36 | 66 / 24 | 99 / 22 |
| Fan-In | 135 / 23 | 60 / 20 | 123 / 19 |
| Fan-Out | 147 / 29 | 64 / 20 | 131 / 21 |
| Gather-Scatter | 239 / 31 | 96 / 23 | 381 / 37 |
| Random | 69 / 24 | 38 / 15 | 84 / 17 |
| Scatter-Gather | 253 / 25 | 134 / 21 | 239 / 22 |
| Stack | 199 / 25 | 150 / 25 | 117 / 25 |
| (illicit, not in a pattern) | 1218 | 379 | 371 |

## 9. Overlap between runs and ensembles (our-protocol epochs; runs: r0, b2, c1, wide, c1_notime)

![overlap](figures/overlap.png)

Illicit txns by how many runs flag them:

| caught by | val illicit | test illicit | val % | test % |
|---|---:|---:|---:|---:|
| 0 of 5 runs | 413 | 387 | 39.9 | 24.0 |
| 1 of 5 runs | 25 | 34 | 2.4 | 2.1 |
| 2 of 5 runs | 16 | 61 | 1.5 | 3.8 |
| 3 of 5 runs | 27 | 117 | 2.6 | 7.3 |
| 4 of 5 runs | 83 | 221 | 8.0 | 13.7 |
| 5 of 5 runs | 472 | 791 | 45.6 | 49.1 |

| run | val TP | val only this run | val missed, caught by another | test TP | test only this run | test missed, caught by another |
|---|---:|---:|---:|---:|---:|---:|
| r0 | 573 | 4 | 50 | 1,027 | 3 | 197 |
| b2 | 564 | 5 | 59 | 1,185 | 16 | 39 |
| c1 | 575 | 2 | 48 | 938 | 1 | 286 |
| wide | 544 | 7 | 79 | 1,129 | 10 | 95 |
| c1_notime | 574 | 7 | 49 | 1,067 | 4 | 157 |

Ensembles of the runs above, threshold tuned on val (majority vote: flagged by more than half the runs):

| ensemble | thr | val F1 | val AP | test F1 | 95% CI | test P | test R | test AP | ΔF1 test | Δ 95% CI | ΔF1 val |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r0 (single run) | 0.72 | 68.38 | 64.0 | 70.83 | [66.8, 74.1] | 79.7 | 63.7 | 68.6 |  |  |  |
| mean probability | 0.70 | 70.35 | 66.7 | 76.89 | [73.5, 79.7] | 90.4 | 66.9 | 77.4 | +6.06 | [+4.0, +8.1] | +1.97 |
| mean logit | 1.74 | 70.52 | 66.3 | 78.46 | [74.7, 81.4] | 88.2 | 70.6 | 77.5 | +7.63 | [+5.8, +9.5] | +2.14 |
| majority vote |  | 69.95 |  | 78.79 | [75.0, 81.7] | 90.0 | 70.1 |  | +7.96 | [+6.1, +9.8] | +1.57 |
