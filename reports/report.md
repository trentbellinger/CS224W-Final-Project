# Run metrics: IBM AML HI-Small

Generated 2026-12-04 16:59 by `report.py` at commit `765dc02`: 18 finished runs in 12 variants, plus 1 unfinished: deep_b2 (stopped at 14/30 epochs). Val: 965,524 txns, 1,036 illicit. Test: 863,900 txns, 1,611 illicit.

**How to read this report**

- A **variant** is a set of runs with identical settings except the seed; it is named after its seed-1 run, and *runs* counts them. Most variants have one run; r0 and c1_notime have three.
- Numbers are the **mean over a variant's runs**; **±** is the standard deviation across them (training randomness).
- **Δ** = variant mean − r0 mean (r0 = the baseline, 3 seeds), with a 95% interval from the paired cluster bootstrap (1000 resamples). That interval covers the evaluation sample only, so read it next to the ± spread.
- **paper** protocol: epoch with the best val F1 at threshold 0.5, scored at 0.5 (Egressy et al.: Multi-PNA+EU 68.16 ± 2.65 test F1, 5 seeds). **ours**: epoch with the best val F1 at its val-tuned threshold, scored at that threshold.
- Choose on **val**; test is shown for reference (val F1 is also the selection metric, so it is biased upward).

## 1. Leaderboard

**ours protocol** (sorted by val F1, our protocol)

| variant | change vs r0 | runs | val F1 | Δ val | test F1 | Δ test | val AP | test AP | time/epoch |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | + recency features (C1) | 2 | 68.34 ± 0.51 | +2.42 [+1.1, +3.8] | 72.24 ± 3.13 | +3.09 [+1.2, +5.1] | 64.0 ± 0.0 | 71.8 ± 5.0 | 1.0× |
| deep | 3 account hops (fan 25,10,10) | 1 | 67.93 | +2.02 [+0.6, +3.4] | 74.90 | +5.75 [+4.2, +7.5] | 64.3 | 75.3 | 4.1× |
| c1_notime_dj | + recency features (C1), disjoint training (B1), − timestamp | 1 | 67.81 | +1.90 [-0.2, +3.8] | 79.70 | +10.55 [+8.5, +12.8] | 64.0 | 79.2 | 1.3× |
| c1_notime | + recency features (C1), − timestamp | 3 | 67.55 ± 0.63 | +1.63 [+0.3, +3.1] | 77.50 ± 1.24 | +8.35 [+6.7, +10.3] | 63.4 ± 1.1 | 77.3 ± 1.5 | 1.0× |
| b2 | + account readout (B2) | 1 | 66.71 | +0.79 [-0.7, +2.2] | 68.38 | -0.77 [-2.7, +1.4] | 62.0 | 74.3 | 1.1× |
| c2 | + entity nodes (C2) | 1 | 65.95 | +0.04 [-1.3, +1.2] | 69.70 | +0.55 [-1.9, +2.9] | 63.1 | 71.0 | 1.3× |
| **r0** | baseline | 3 | 65.91 ± 2.48 |  | 69.15 ± 1.56 |  | 61.7 ± 2.0 | 69.0 ± 1.0 | 1.0× |
| wide | wider sampling (fan 100,100) | 1 | 65.35 | -0.57 [-2.0, +1.0] | 69.33 | +0.18 [-1.6, +2.0] | 60.6 | 72.0 | 2.0× |
| dj | disjoint training (B1) | 1 | 65.30 | -0.61 [-1.8, +0.7] | 68.88 | -0.27 [-2.2, +1.6] | 61.0 | 74.1 | 1.3× |
| notime | − timestamp | 1 | 65.17 | -0.75 [-2.3, +0.7] | 71.85 | +2.70 [+0.5, +4.8] | 60.6 | 70.2 | 1.0× |
| wide_b2 | wider sampling (fan 100,100), + account readout (B2) | 1 | 64.92 | -1.00 [-2.6, +0.7] | 71.08 | +1.93 [+0.2, +3.6] | 60.4 | 71.4 | 2.1× |
| nometa | − account metadata | 1 | 54.31 | -11.61 [-15.7, -7.8] | 55.17 | -13.98 [-17.7, -10.7] | 51.9 | 53.5 | 1.0× |

**paper protocol** (sorted by val F1, our protocol)

| variant | change vs r0 | runs | val F1 | Δ val | test F1 | Δ test |
|---|---|---:|---:|---:|---:|---:|
| c1 | + recency features (C1) | 2 | 66.89 ± 1.16 | +3.13 [+1.8, +4.5] | 70.13 ± 2.28 | +4.48 [+2.8, +6.4] |
| deep | 3 account hops (fan 25,10,10) | 1 | 65.41 | +1.65 [+0.4, +3.0] | 71.49 | +5.84 [+4.2, +7.6] |
| c1_notime_dj | + recency features (C1), disjoint training (B1), − timestamp | 1 | 67.18 | +3.42 [+1.3, +5.4] | 78.69 | +13.05 [+11.2, +15.2] |
| c1_notime | + recency features (C1), − timestamp | 3 | 66.90 ± 0.38 | +3.14 [+1.6, +4.6] | 77.25 ± 0.46 | +11.60 [+10.0, +13.5] |
| b2 | + account readout (B2) | 2 | 64.99 ± 1.26 | +1.23 [-0.1, +2.5] | 66.05 ± 1.92 | +0.41 [-1.0, +1.9] |
| c2 | + entity nodes (C2) | 1 | 63.41 | -0.35 [-1.9, +1.0] | 63.95 | -1.70 [-3.9, +0.5] |
| **r0** | baseline | 3 | 63.76 ± 2.71 |  | 65.65 ± 1.51 |  |
| wide | wider sampling (fan 100,100) | 1 | 64.43 | +0.67 [-0.6, +2.2] | 68.33 | +2.69 [+1.0, +4.2] |
| dj | disjoint training (B1) | 1 | 61.65 | -2.11 [-3.8, -0.4] | 67.14 | +1.49 [-0.4, +3.6] |
| notime | − timestamp | 1 | 64.36 | +0.60 [-0.8, +2.0] | 72.75 | +7.11 [+5.3, +9.1] |
| wide_b2 | wider sampling (fan 100,100), + account readout (B2) | 1 | 60.10 | -3.66 [-6.6, -0.9] | 63.00 | -2.65 [-4.6, -0.6] |
| nometa | − account metadata | 1 | 52.96 | -10.81 [-15.0, -6.9] | 55.04 | -10.61 [-14.0, -7.1] |

Not in the tables (unfinished): deep_b2 (stopped at 14/30 epochs).

![leaderboard](figures/leaderboard.png)

Dots: single runs. Black bar: the variant's mean. Grey line: r0's mean. Labels give the number of runs (b2's second run, b2_shared, predates our protocol, so it appears in the paper rows only).

## 2. Precision, recall and thresholds (shortlist: r0, c1, deep, c1_notime_dj, c1_notime; our-protocol epochs)

![precision-recall](figures/pr.png)

One line per run, coloured by variant. Dot: the run's val-tuned threshold. Grey arcs: equal F1.

![ROC](figures/roc.png)

Log x-axis: at 0.1% illicit every linear ROC sits in the top-left corner. AUC: mean over the variant's runs.

![F1 vs threshold](figures/f1_threshold.png)

Dot: each run's val-tuned threshold. On test, its distance below the curve's peak is what the threshold transfer costs.

![score distributions](figures/scores.png)

One run per shortlisted variant (its seed-1 run). Black line: the val-tuned threshold. End bins: scores saturated at 0 or 1.

## 3. Training curves

![training curves, val](figures/training_val.png)

![training curves, test](figures/training_test.png)

One panel per variant, in leaderboard order (unfinished runs last). Grey: r0's three seeds. Dot: the epoch our protocol picked.

## 4. Recall per laundering pattern (our-protocol epochs, mean over each variant's runs)

![recall per pattern](figures/patterns.png)

Numbers: recall (%), mean over the variant's runs; columns in leaderboard order. Colour: difference from r0's mean. Row labels: illicit txns / laundering attempts. Bottom row: every run cut at r0's mean precision on that split.

## 5. B1 quick check: disjoint minus shared evaluation of the same weights

Each run's paper-protocol checkpoint re-scored 3× per mode; the table gives disjoint − shared (mean over passes), averaged over the variant's runs (range across runs in brackets).

F1 difference (points):

| variant | runs | val @0.5 | val tuned | test @0.5 | test tuned |
|---|---:|---:|---:|---:|---:|
| c1 | 2 | +0.29 (+0.3 to +0.3) | +1.06 (+0.6 to +1.5) | +0.91 (-1.0 to +2.8) | +3.25 (+3.1 to +3.4) |
| deep | 1 | +0.14 | +0.23 | -0.67 | +0.28 |
| c1_notime_dj | 1 | +1.50 | +1.70 | +2.78 | +3.06 |
| c1_notime | 3 | +1.20 (+1.2 to +1.2) | +1.25 (+1.2 to +1.3) | +2.62 (+1.9 to +3.5) | +2.58 (+1.9 to +3.4) |
| b2 | 2 | +0.29 (-0.0 to +0.6) | +0.58 (+0.2 to +1.0) | -0.38 (-0.5 to -0.3) | +0.80 (+0.1 to +1.5) |
| c2 | 1 | -0.36 | -0.01 | +2.51 | +3.14 |
| r0 | 3 | -0.35 (-0.6 to -0.2) | +0.08 (+0.1 to +0.1) | +0.12 (-0.9 to +1.2) | +1.08 (+0.6 to +2.0) |
| wide | 1 | +0.63 | +0.94 | +0.19 | +1.49 |
| dj | 1 | -0.17 | +0.09 | -0.48 | -1.31 |
| notime | 1 | +0.08 | +0.28 | +1.15 | +1.20 |
| wide_b2 | 1 | +1.36 | +1.05 | -4.32 | -5.19 |

Recall difference at 0.5 (points), split by whether an illicit seed shares an account with another seed of its evaluation batch:

| variant | runs | val contaminated | val clean | test contaminated | test clean |
|---|---:|---:|---:|---:|---:|
| c1 | 2 | +0.29 (+0.3 to +0.3) | +1.91 (+1.5 to +2.3) | +3.43 (+0.5 to +6.4) | +2.29 (+1.6 to +3.0) |
| deep | 1 | +0.16 | +0.85 | +0.89 | +0.97 |
| c1_notime_dj | 1 | +0.21 | +1.53 | +1.89 | +1.68 |
| c1_notime | 3 | +0.09 (-0.1 to +0.3) | +0.57 (+0.3 to +1.0) | +2.43 (+0.6 to +4.9) | +1.29 (+0.7 to +1.9) |
| b2 | 2 | +0.05 (-0.4 to +0.5) | +0.81 (+0.4 to +1.2) | +1.14 (+0.8 to +1.5) | +1.19 (+0.8 to +1.6) |
| c2 | 1 | +0.21 | +0.51 | +7.00 | +0.97 |
| r0 | 3 | +0.16 (-0.2 to +0.4) | +0.65 (-0.6 to +1.4) | +2.76 (+1.0 to +3.9) | +1.26 (+0.4 to +2.2) |
| wide | 1 | +1.09 | +1.02 | +1.43 | +1.15 |
| dj | 1 | +0.21 | +0.42 | +0.30 | +1.32 |
| notime | 1 | -0.16 | +0.68 | +1.57 | +0.79 |
| wide_b2 | 1 | +2.70 | +0.17 | +1.70 | +1.32 |

## 6. Seed ensembles and overlap between runs

Seed ensemble: the mean of a variant's run probabilities (our-protocol epochs), thresholded at the value best on val.

| variant | runs | val F1, single runs | val F1, ensemble | test F1, single runs | test F1, ensemble | test AP, ensemble | Δ test vs r0 ensemble |
|---|---:|---:|---:|---:|---:|---:|---:|
| c1 | 2 | 68.34 ± 0.51 | 68.83 | 72.24 ± 3.13 | 72.64 [68.5, 75.9] | 75.8 | +1.60 [-1.0, +4.7] |
| c1_notime | 3 | 67.55 ± 0.63 | 68.63 | 77.50 ± 1.24 | 79.24 [75.3, 82.5] | 80.0 | +8.20 [+6.1, +11.0] |
| r0 | 3 | 65.91 ± 2.48 | 67.90 | 69.15 ± 1.56 | 71.04 [66.8, 74.4] | 72.5 |  |

![overlap](figures/overlap.png)

Shortlisted runs (our-protocol epochs, own thresholds), grouped by variant: the blocks along the diagonal compare seeds of one variant.

Illicit txns by how many of the shortlisted runs flag them:

| caught by | val illicit | test illicit | val % | test % |
|---|---:|---:|---:|---:|
| 0 of 10 runs | 407 | 372 | 39.3 | 23.1 |
| 1 of 10 runs | 19 | 30 | 1.8 | 1.9 |
| 2 of 10 runs | 13 | 16 | 1.3 | 1.0 |
| 3 of 10 runs | 14 | 18 | 1.4 | 1.1 |
| 4 of 10 runs | 8 | 18 | 0.8 | 1.1 |
| 5 of 10 runs | 6 | 37 | 0.6 | 2.3 |
| 6 of 10 runs | 11 | 41 | 1.1 | 2.5 |
| 7 of 10 runs | 22 | 74 | 2.1 | 4.6 |
| 8 of 10 runs | 39 | 85 | 3.8 | 5.3 |
| 9 of 10 runs | 48 | 205 | 4.6 | 12.7 |
| 10 of 10 runs | 449 | 715 | 43.3 | 44.4 |

## 7. Data: illicit transactions per split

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

## Appendix A. Runs

| run | variant | seed | status | train s/epoch | total s/epoch | peak GPU GB |
|---|---|---|---|---:|---:|---:|
| c1 | c1 | 1 | done | 264 | 337 | 1.9 |
| c1_s2 | c1 | 2 | done | 260 | 336 | 1.9 |
| deep | deep | 1 | done | 1096 | 1362 | 7.7 |
| c1_notime_dj | c1_notime_dj | 1 | done | 329 | 449 | 2.7 |
| c1_notime | c1_notime | 1 | done | 264 | 337 | 1.9 |
| c1_notime_s2 | c1_notime | 2 | done | 258 | 333 | 1.9 |
| c1_notime_s3 | c1_notime | 3 | done | 269 | 346 | 1.9 |
| b2 | b2 | 1 | done | 296 | 370 | 1.9 |
| b2_shared | b2 | 1 (rerun) | done (round 1, paper protocol only) | 286 | 358 | 1.9 |
| c2 | c2 | 1 | done | 327 | 419 | 2.4 |
| r0 | r0 | 1 | done | 264 | 336 | 1.9 |
| r0_s2 | r0 | 2 | done | 261 | 336 | 1.9 |
| r0_s3 | r0 | 3 | done | 258 | 332 | 1.9 |
| wide | wide | 1 | done | 493 | 658 | 3.4 |
| dj | dj | 1 | done | 332 | 452 | 2.7 |
| notime | notime | 1 | done | 269 | 342 | 1.9 |
| wide_b2 | wide_b2 | 1 | done | 538 | 705 | 3.4 |
| nometa | nometa | 1 | done | 269 | 341 | 1.9 |
| deep_b2 | deep_b2 | 1 | stopped at 14/30 epochs | 1159 | 1425 | 7.9 |

Shared settings: 30 epochs, batch 1024, hidden 66, lr 0.006213, w_ce2 6.275, fan [25, 10], ego shared. Times are per epoch on the GPU each run used (RTX 6000 or V100), so compare them only roughly.

## Appendix B. Per-run metrics

**val: thresholded**

| run | variant | protocol | epoch | thr | F1 | 95% CI | P | R | flagged | TP | FP | FN |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | c1 | ours | 30 | 0.80 | 68.70 | [63.4, 73.0] | 90.1 | 55.5 | 638 | 575 | 63 | 461 |
| c1_s2 | c1 | ours | 20 | 0.91 | 67.98 | [62.8, 72.4] | 88.7 | 55.1 | 644 | 571 | 73 | 465 |
| deep | deep | ours | 18 | 0.79 | 67.93 | [62.8, 72.4] | 87.8 | 55.4 | 654 | 574 | 80 | 462 |
| c1_notime_dj | c1_notime_dj | ours | 19 | 0.69 | 67.81 | [62.8, 71.9] | 93.2 | 53.3 | 592 | 552 | 40 | 484 |
| c1_notime | c1_notime | ours | 16 | 0.57 | 68.21 | [62.9, 72.6] | 88.7 | 55.4 | 647 | 574 | 73 | 462 |
| c1_notime_s2 | c1_notime | ours | 19 | 0.57 | 66.95 | [61.9, 71.5] | 89.5 | 53.5 | 619 | 554 | 65 | 482 |
| c1_notime_s3 | c1_notime | ours | 21 | 0.91 | 67.48 | [62.3, 71.8] | 91.4 | 53.5 | 606 | 554 | 52 | 482 |
| b2 | b2 | ours | 14 | 0.97 | 66.71 | [61.3, 71.2] | 86.1 | 54.4 | 655 | 564 | 91 | 472 |
| c2 | c2 | ours | 16 | 0.75 | 65.95 | [60.8, 70.3] | 86.5 | 53.3 | 638 | 552 | 86 | 484 |
| r0 | r0 | ours | 19 | 0.72 | 68.38 | [63.2, 72.6] | 89.5 | 55.3 | 640 | 573 | 67 | 463 |
| r0_s2 | r0 | ours | 14 | 0.95 | 63.41 | [58.1, 67.7] | 86.4 | 50.1 | 601 | 519 | 82 | 517 |
| r0_s3 | r0 | ours | 22 | 0.78 | 65.96 | [61.0, 70.1] | 85.3 | 53.8 | 653 | 557 | 96 | 479 |
| wide | wide | ours | 15 | 0.92 | 65.35 | [60.2, 69.6] | 86.5 | 52.5 | 629 | 544 | 85 | 492 |
| dj | dj | ours | 18 | 0.78 | 65.30 | [60.2, 69.4] | 86.6 | 52.4 | 627 | 543 | 84 | 493 |
| notime | notime | ours | 26 | 0.73 | 65.17 | [60.1, 69.3] | 88.0 | 51.7 | 609 | 536 | 73 | 500 |
| wide_b2 | wide_b2 | ours | 18 | 0.97 | 64.92 | [59.8, 69.0] | 88.2 | 51.4 | 603 | 532 | 71 | 504 |
| nometa | nometa | ours | 25 | 0.62 | 54.31 | [48.1, 59.2] | 70.6 | 44.1 | 647 | 457 | 190 | 579 |
| c1 | c1 | paper | 24 | 0.50 | 67.71 | [62.3, 72.0] | 84.5 | 56.5 | 692 | 585 | 107 | 451 |
| c1_s2 | c1 | paper | 10 | 0.50 | 66.07 | [60.8, 70.7] | 79.2 | 56.7 | 741 | 587 | 154 | 449 |
| deep | deep | paper | 15 | 0.50 | 65.41 | [60.2, 69.9] | 77.2 | 56.8 | 762 | 588 | 174 | 448 |
| c1_notime_dj | c1_notime_dj | paper | 19 | 0.50 | 67.18 | [62.2, 71.5] | 87.0 | 54.7 | 652 | 567 | 85 | 469 |
| c1_notime | c1_notime | paper | 17 | 0.50 | 67.19 | [62.0, 71.4] | 90.7 | 53.4 | 610 | 553 | 57 | 483 |
| c1_notime_s2 | c1_notime | paper | 19 | 0.50 | 66.47 | [61.1, 71.1] | 86.5 | 54.0 | 646 | 559 | 87 | 477 |
| c1_notime_s3 | c1_notime | paper | 16 | 0.50 | 67.02 | [61.5, 71.5] | 87.7 | 54.2 | 641 | 562 | 79 | 474 |
| b2 | b2 | paper | 10 | 0.50 | 64.10 | [58.8, 68.4] | 81.1 | 53.0 | 677 | 549 | 128 | 487 |
| b2_shared | b2 | paper | 21 | 0.50 | 65.88 | [60.6, 70.4] | 78.3 | 56.9 | 752 | 589 | 163 | 447 |
| c2 | c2 | paper | 16 | 0.50 | 63.41 | [58.2, 67.7] | 71.4 | 57.0 | 828 | 591 | 237 | 445 |
| r0 | r0 | paper | 19 | 0.50 | 66.89 | [61.7, 71.2] | 78.8 | 58.1 | 764 | 602 | 162 | 434 |
| r0_s2 | r0 | paper | 9 | 0.50 | 62.12 | [57.0, 66.6] | 77.5 | 51.8 | 693 | 537 | 156 | 499 |
| r0_s3 | r0 | paper | 13 | 0.50 | 62.27 | [57.1, 66.5] | 74.7 | 53.4 | 740 | 553 | 187 | 483 |
| wide | wide | paper | 8 | 0.50 | 64.43 | [59.1, 68.7] | 82.4 | 52.9 | 665 | 548 | 117 | 488 |
| dj | dj | paper | 8 | 0.50 | 61.65 | [56.6, 66.3] | 80.9 | 49.8 | 638 | 516 | 122 | 520 |
| notime | notime | paper | 20 | 0.50 | 64.36 | [59.3, 68.5] | 84.4 | 52.0 | 639 | 539 | 100 | 497 |
| wide_b2 | wide_b2 | paper | 10 | 0.50 | 60.10 | [54.9, 64.7] | 85.8 | 46.2 | 558 | 479 | 79 | 557 |
| nometa | nometa | paper | 21 | 0.50 | 52.96 | [46.9, 57.9] | 68.3 | 43.2 | 656 | 448 | 208 | 588 |

**val: threshold-free** (AP = average precision; R@P80 = best recall with precision ≥ 80%; best F1 = at the threshold best on this split, an upper bound on test)

| run | variant | AP (ours epoch) | 95% CI | AP (paper epoch) | ROC-AUC | R@P80 | P@R70 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | c1 | 64.0 | [58.4, 68.8] | 64.7 | 0.9841 | 56.9 | 26.1 | 68.7 | 0.80 |
| c1_s2 | c1 | 64.0 | [58.1, 69.0] | 64.0 | 0.9893 | 56.4 | 26.8 | 68.0 | 0.91 |
| deep | deep | 64.3 | [58.6, 69.4] | 64.2 | 0.9873 | 56.9 | 28.4 | 67.9 | 0.79 |
| c1_notime_dj | c1_notime_dj | 64.0 | [58.1, 68.9] | 64.0 | 0.9883 | 56.1 | 25.4 | 67.8 | 0.69 |
| c1_notime | c1_notime | 64.5 | [58.8, 69.2] | 63.1 | 0.9892 | 56.6 | 27.4 | 68.2 | 0.57 |
| c1_notime_s2 | c1_notime | 62.4 | [56.5, 67.5] | 62.4 | 0.9868 | 54.3 | 23.8 | 66.9 | 0.57 |
| c1_notime_s3 | c1_notime | 63.4 | [57.9, 68.4] | 62.6 | 0.9868 | 56.2 | 26.4 | 67.5 | 0.91 |
| b2 | b2 | 62.0 | [55.7, 67.4] | 59.9 | 0.9888 | 55.7 | 23.8 | 66.7 | 0.97 |
| c2 | c2 | 63.1 | [57.4, 68.4] | 63.1 | 0.9888 | 54.3 | 26.9 | 65.9 | 0.75 |
| r0 | r0 | 64.0 | [58.6, 69.1] | 64.0 | 0.9864 | 57.9 | 25.7 | 68.4 | 0.72 |
| r0_s2 | r0 | 60.1 | [54.1, 65.5] | 58.8 | 0.9880 | 51.9 | 21.0 | 63.4 | 0.95 |
| r0_s3 | r0 | 61.1 | [55.3, 66.4] | 59.1 | 0.9875 | 54.1 | 23.3 | 66.0 | 0.78 |
| wide | wide | 60.6 | [54.9, 65.7] | 59.5 | 0.9863 | 53.7 | 22.9 | 65.3 | 0.92 |
| dj | dj | 61.0 | [55.3, 66.0] | 57.6 | 0.9878 | 53.8 | 21.7 | 65.3 | 0.78 |
| notime | notime | 60.6 | [55.2, 65.3] | 60.6 | 0.9838 | 52.6 | 21.8 | 65.2 | 0.73 |
| wide_b2 | wide_b2 | 60.4 | [54.7, 65.6] | 57.0 | 0.9882 | 53.6 | 18.8 | 64.9 | 0.97 |
| nometa | nometa | 51.9 | [45.9, 57.8] | 52.0 | 0.9833 | 39.8 | 18.2 | 54.3 | 0.62 |

**test: thresholded**

| run | variant | protocol | epoch | thr | F1 | 95% CI | P | R | flagged | TP | FP | FN |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | c1 | ours | 30 | 0.80 | 70.03 | [65.7, 73.3] | 87.8 | 58.2 | 1,068 | 938 | 130 | 673 |
| c1_s2 | c1 | ours | 20 | 0.91 | 74.45 | [70.0, 78.2] | 77.7 | 71.4 | 1,481 | 1,151 | 330 | 460 |
| deep | deep | ours | 18 | 0.79 | 74.90 | [70.7, 78.2] | 78.9 | 71.3 | 1,457 | 1,149 | 308 | 462 |
| c1_notime_dj | c1_notime_dj | ours | 19 | 0.69 | 79.70 | [75.6, 83.1] | 92.4 | 70.1 | 1,222 | 1,129 | 93 | 482 |
| c1_notime | c1_notime | ours | 16 | 0.57 | 76.16 | [72.5, 79.2] | 89.6 | 66.2 | 1,191 | 1,067 | 124 | 544 |
| c1_notime_s2 | c1_notime | ours | 19 | 0.57 | 77.75 | [73.5, 81.2] | 86.4 | 70.7 | 1,319 | 1,139 | 180 | 472 |
| c1_notime_s3 | c1_notime | ours | 21 | 0.91 | 78.60 | [74.5, 81.8] | 91.6 | 68.8 | 1,211 | 1,109 | 102 | 502 |
| b2 | b2 | ours | 14 | 0.97 | 68.38 | [63.6, 72.5] | 63.9 | 73.6 | 1,855 | 1,185 | 670 | 426 |
| c2 | c2 | ours | 16 | 0.75 | 69.70 | [65.6, 73.2] | 75.6 | 64.7 | 1,379 | 1,042 | 337 | 569 |
| r0 | r0 | ours | 19 | 0.72 | 70.83 | [66.7, 74.2] | 79.7 | 63.7 | 1,289 | 1,027 | 262 | 584 |
| r0_s2 | r0 | ours | 14 | 0.95 | 68.89 | [64.2, 72.7] | 72.1 | 65.9 | 1,472 | 1,062 | 410 | 549 |
| r0_s3 | r0 | ours | 22 | 0.78 | 67.73 | [63.1, 71.4] | 71.2 | 64.6 | 1,463 | 1,041 | 422 | 570 |
| wide | wide | ours | 15 | 0.92 | 69.33 | [64.8, 73.2] | 68.6 | 70.1 | 1,646 | 1,129 | 517 | 482 |
| dj | dj | ours | 18 | 0.78 | 68.88 | [63.9, 72.9] | 67.0 | 70.9 | 1,705 | 1,142 | 563 | 469 |
| notime | notime | ours | 26 | 0.73 | 71.85 | [68.0, 75.2] | 85.5 | 61.9 | 1,167 | 998 | 169 | 613 |
| wide_b2 | wide_b2 | ours | 18 | 0.97 | 71.08 | [66.5, 74.9] | 75.2 | 67.3 | 1,442 | 1,085 | 357 | 526 |
| nometa | nometa | ours | 25 | 0.62 | 55.17 | [49.8, 59.7] | 63.0 | 49.0 | 1,253 | 790 | 463 | 821 |
| c1 | c1 | paper | 24 | 0.50 | 71.74 | [67.3, 75.2] | 81.4 | 64.1 | 1,269 | 1,033 | 236 | 578 |
| c1_s2 | c1 | paper | 10 | 0.50 | 68.52 | [63.6, 72.5] | 63.0 | 75.1 | 1,921 | 1,210 | 711 | 401 |
| deep | deep | paper | 15 | 0.50 | 71.49 | [66.7, 75.4] | 70.6 | 72.4 | 1,654 | 1,167 | 487 | 444 |
| c1_notime_dj | c1_notime_dj | paper | 19 | 0.50 | 78.69 | [74.6, 82.0] | 87.1 | 71.8 | 1,327 | 1,156 | 171 | 455 |
| c1_notime | c1_notime | paper | 17 | 0.50 | 76.93 | [73.1, 80.0] | 89.8 | 67.3 | 1,207 | 1,084 | 123 | 527 |
| c1_notime_s2 | c1_notime | paper | 19 | 0.50 | 77.04 | [72.7, 80.4] | 83.2 | 71.8 | 1,390 | 1,156 | 234 | 455 |
| c1_notime_s3 | c1_notime | paper | 16 | 0.50 | 77.77 | [73.6, 81.0] | 87.1 | 70.3 | 1,300 | 1,132 | 168 | 479 |
| b2 | b2 | paper | 10 | 0.50 | 64.69 | [59.5, 68.9] | 60.3 | 69.8 | 1,867 | 1,125 | 742 | 486 |
| b2_shared | b2 | paper | 21 | 0.50 | 67.41 | [62.8, 71.2] | 65.9 | 69.0 | 1,688 | 1,112 | 576 | 499 |
| c2 | c2 | paper | 16 | 0.50 | 63.95 | [59.2, 67.7] | 59.9 | 68.6 | 1,845 | 1,105 | 740 | 506 |
| r0 | r0 | paper | 19 | 0.50 | 67.38 | [63.0, 71.0] | 67.9 | 66.9 | 1,586 | 1,077 | 509 | 534 |
| r0_s2 | r0 | paper | 9 | 0.50 | 64.60 | [59.3, 68.9] | 60.1 | 69.8 | 1,869 | 1,124 | 745 | 487 |
| r0_s3 | r0 | paper | 13 | 0.50 | 64.96 | [60.0, 69.0] | 62.3 | 67.8 | 1,754 | 1,093 | 661 | 518 |
| wide | wide | paper | 8 | 0.50 | 68.33 | [63.3, 72.4] | 68.8 | 67.8 | 1,588 | 1,093 | 495 | 518 |
| dj | dj | paper | 8 | 0.50 | 67.14 | [62.0, 71.3] | 69.4 | 65.1 | 1,511 | 1,048 | 463 | 563 |
| notime | notime | paper | 20 | 0.50 | 72.75 | [68.6, 76.1] | 82.9 | 64.8 | 1,259 | 1,044 | 215 | 567 |
| wide_b2 | wide_b2 | paper | 10 | 0.50 | 63.00 | [57.9, 67.4] | 60.8 | 65.4 | 1,732 | 1,053 | 679 | 558 |
| nometa | nometa | paper | 21 | 0.50 | 55.04 | [50.1, 59.5] | 62.8 | 49.0 | 1,256 | 789 | 467 | 822 |

**test: threshold-free** (AP = average precision; R@P80 = best recall with precision ≥ 80%; best F1 = at the threshold best on this split, an upper bound on test)

| run | variant | AP (ours epoch) | 95% CI | AP (paper epoch) | ROC-AUC | R@P80 | P@R70 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | c1 | 68.2 | [63.8, 72.1] | 71.5 | 0.9809 | 61.8 | 43.2 | 70.5 | 0.69 |
| c1_s2 | c1 | 75.4 | [70.1, 79.5] | 76.6 | 0.9896 | 70.9 | 82.8 | 76.2 | 1.00 |
| deep | deep | 75.3 | [70.0, 79.2] | 76.7 | 0.9892 | 70.8 | 82.0 | 76.3 | 0.91 |
| c1_notime_dj | c1_notime_dj | 79.2 | [74.4, 82.7] | 79.2 | 0.9928 | 72.8 | 92.7 | 80.0 | 0.80 |
| c1_notime | c1_notime | 75.7 | [71.5, 79.0] | 77.0 | 0.9918 | 68.0 | 67.2 | 76.4 | 0.76 |
| c1_notime_s2 | c1_notime | 78.1 | [73.3, 81.8] | 78.1 | 0.9916 | 72.9 | 90.0 | 79.0 | 0.80 |
| c1_notime_s3 | c1_notime | 78.3 | [73.6, 82.0] | 78.0 | 0.9907 | 72.7 | 89.4 | 78.8 | 0.90 |
| b2 | b2 | 74.3 | [68.8, 78.5] | 70.3 | 0.9892 | 71.4 | 84.6 | 77.6 | 1.00 |
| c2 | c2 | 71.0 | [66.0, 74.9] | 71.0 | 0.9919 | 62.1 | 52.3 | 70.1 | 0.78 |
| r0 | r0 | 68.6 | [63.6, 72.6] | 68.6 | 0.9839 | 63.6 | 47.7 | 71.6 | 0.83 |
| r0_s2 | r0 | 70.2 | [65.1, 74.5] | 71.3 | 0.9895 | 63.3 | 55.5 | 70.9 | 0.97 |
| r0_s3 | r0 | 68.3 | [63.1, 72.6] | 68.1 | 0.9871 | 62.4 | 43.9 | 70.7 | 0.94 |
| wide | wide | 72.0 | [66.3, 76.2] | 70.8 | 0.9882 | 67.3 | 68.8 | 74.4 | 0.99 |
| dj | dj | 74.1 | [68.6, 78.0] | 68.2 | 0.9907 | 66.9 | 70.2 | 74.3 | 0.96 |
| notime | notime | 70.2 | [65.0, 74.1] | 72.5 | 0.9877 | 64.0 | 47.0 | 72.3 | 0.79 |
| wide_b2 | wide_b2 | 71.4 | [66.0, 75.4] | 65.6 | 0.9882 | 66.4 | 61.3 | 73.6 | 0.99 |
| nometa | nometa | 53.5 | [47.9, 58.5] | 54.0 | 0.9636 | 43.2 | 14.0 | 56.6 | 0.75 |
