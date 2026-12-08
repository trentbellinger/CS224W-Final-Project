# Run metrics: IBM AML HI-Small

Generated 2026-12-07 22:22 by `report.py` at commit `52cc726`: 62 finished runs in 28 variants, plus 1 unfinished: deep_b2 (stopped at 14/30 epochs). Val: 965,524 txns, 1,036 illicit. Test: 863,900 txns, 1,611 illicit.

**How to read this report**

- A **variant** is a set of runs with identical settings except the seed; it is named after its seed-1 run, and *runs* counts them. Most variants have one run; c1_notime_pair_win_c2 5, c1_notime_pair_win 5, c1_notime_pair_win_dir 3, c1_notime_pair_c2 2, c1_notime_pair 5, c1_notime_c2v2 5, c1 2, c1_notime_dj 3, c1_notime 5, c1_notime_cal 2, c1_notime_dir 3, r0 5.
- Numbers are the **mean over a variant's runs**; **±** is the standard deviation across them (training randomness).
- **Δ** = variant mean − r0 mean (r0 = the baseline, 5 seeds), with a 95% interval from the paired cluster bootstrap (1000 resamples). That interval covers the evaluation sample only, so read it next to the ± spread.
- **paper** protocol: epoch with the best val F1 at threshold 0.5, scored at 0.5 (Egressy et al.: Multi-PNA+EU 68.16 ± 2.65 test F1, 5 seeds). **ours**: epoch with the best val F1 at its val-tuned threshold, scored at that threshold.
- Choose on **val**; test is shown for reference (val F1 is also the selection metric, so it is biased upward).
- **Evaluation mode differs**: runs with disjoint training (B1) are also *evaluated* disjoint during training, all others shared. Disjoint evaluation alone adds about 1 point to models with ego flags, so compare B1 with the rest in §5, where every checkpoint is scored both ways.
- **C2 caveat**: c2 and c1_notime_c2 count an owner's accounts among those that ever transact, val and test included (a small leak: the counts differ for 2% of owners). The runs marked *fixed owner counts* count them from the accounts file instead, which is static customer data like the account metadata.

## Ablation ladder

Each rung adds one change to the rung above it. **Test set**, mean ± sd over each rung's runs (individual models, no ensembles); **Δ test F1** = change from the rung above, mean over runs, with a 95% paired cluster-bootstrap interval over the test sample. Val F1 is shown because epochs (and the changes kept) were chosen on it. Egressy et al., Multi-PNA+EU: 68.16 ± 2.65 test F1 (paper protocol, 5 seeds).

**ours protocol**

| variant | adds | runs | test F1 | Δ test F1 | test precision | test recall | test AP | val F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **r0** | baseline | 5 | 69.47 ± 1.58 |  | 72.9 ± 4.9 | 66.6 ± 2.7 | 70.3 ± 1.9 | 66.39 ± 1.95 |
| c1_notime | + recency features (C1), − timestamp | 5 | 77.18 ± 1.20 | +7.70 [+6.3, +9.3] | 88.4 ± 2.7 | 68.6 ± 1.6 | 77.0 ± 1.4 | 67.73 ± 0.52 |
| c1_notime_pair | + pair history | 5 | 77.25 ± 0.63 | +0.07 [-0.6, +0.8] | 87.0 ± 3.2 | 69.6 ± 2.3 | 76.8 ± 1.2 | 68.74 ± 0.26 |
| c1_notime_pair_win | + account windows | 5 | 78.58 ± 0.51 | +1.33 [+0.1, +2.5] | 92.5 ± 0.9 | 68.3 ± 0.9 | 77.4 ± 0.6 | 69.51 ± 0.29 |
| c1_notime_pair_win_c2 | + entity nodes (C2), fixed owner counts | 5 | 78.47 ± 0.68 | -0.12 [-1.4, +1.0] | 92.3 ± 1.4 | 68.3 ± 1.5 | 78.1 ± 0.6 | 70.11 ± 0.56 |

**paper protocol**

| variant | adds | runs | test F1 | Δ test F1 | test precision | test recall | test AP | val F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **r0** | baseline | 5 | 65.49 ± 1.51 |  | 62.5 ± 5.3 | 69.3 ± 3.8 | 70.5 ± 3.2 | 63.71 ± 1.92 |
| c1_notime | + recency features (C1), − timestamp | 5 | 77.00 ± 0.48 | +11.51 [+10.0, +13.1] | 85.6 ± 2.9 | 70.1 ± 1.8 | 77.6 ± 0.6 | 67.05 ± 0.44 |
| c1_notime_pair | + pair history | 5 | 76.85 ± 0.41 | -0.15 [-0.8, +0.6] | 84.4 ± 4.4 | 70.7 ± 2.4 | 77.1 ± 0.9 | 68.08 ± 0.53 |
| c1_notime_pair_win | + account windows | 5 | 79.07 ± 0.86 | +2.22 [+1.1, +3.3] | 89.1 ± 1.2 | 71.1 ± 1.0 | 78.0 ± 0.7 | 68.40 ± 1.06 |
| c1_notime_pair_win_c2 | + entity nodes (C2), fixed owner counts | 5 | 77.98 ± 0.78 | -1.09 [-1.9, -0.3] | 89.1 ± 3.3 | 69.4 ± 1.5 | 77.6 ± 1.4 | 69.08 ± 0.63 |

![ablation ladder](figures/ladder.png)

Dots: single runs (test F1). Black bar: the rung's mean. Each label gives the change from the rung above.

## 1. Leaderboard

**ours protocol** (sorted by val F1, our protocol)

| variant | change vs r0 | runs | val F1 | Δ val | test F1 | Δ test | val AP | test AP | time/epoch |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, + account windows, − timestamp | 5 | 70.11 ± 0.56 | +3.72 [+2.5, +5.0] | 78.47 ± 0.68 | +8.99 [+7.3, +10.8] | 66.0 ± 0.3 | 78.1 ± 0.6 | 1.3× |
| c1_notime_pair_win | + recency features (C1), + pair history, + account windows, − timestamp | 5 | 69.51 ± 0.29 | +3.12 [+1.9, +4.4] | 78.58 ± 0.51 | +9.11 [+7.6, +10.7] | 64.9 ± 0.7 | 77.4 ± 0.6 | 1.0× |
| c1_notime_pair_win_dir | + recency features (C1), + pair history, + account windows, + parent links, + direction-aware messages, − timestamp | 3 | 69.19 ± 0.36 | +2.80 [+1.7, +4.1] | 72.73 ± 2.99 | +3.25 [+1.0, +5.7] | 63.9 ± 0.7 | 71.8 ± 3.0 | 1.3× |
| c1_notime_pair_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, − timestamp | 2 | 69.15 ± 0.33 | +2.76 [+1.5, +4.0] | 78.80 ± 1.31 | +9.33 [+8.0, +10.9] | 64.6 ± 0.7 | 79.2 ± 1.3 | 1.3× |
| c1_notime_win | + recency features (C1), + account windows, − timestamp | 1 | 68.81 | +2.42 [+1.1, +3.8] | 76.70 | +7.23 [+5.7, +8.9] | 63.7 | 76.2 | 1.0× |
| c1_notime_pair | + recency features (C1), + pair history, − timestamp | 5 | 68.74 ± 0.26 | +2.35 [+1.2, +3.6] | 77.25 ± 0.63 | +7.77 [+6.3, +9.4] | 63.8 ± 0.8 | 76.8 ± 1.2 | 1.0× |
| c1_notime_3c | + recency features (C1), 3 classes (in / out of pattern), − timestamp | 1 | 68.71 | +2.32 [+0.8, +3.9] | 76.11 | +6.64 [+4.5, +8.9] | 64.0 | 74.5 | 1.0× |
| c1_notime_c2v2 | + recency features (C1), + entity nodes (C2), fixed owner counts, − timestamp | 5 | 68.59 ± 0.44 | +2.20 [+1.1, +3.3] | 76.64 ± 0.38 | +7.16 [+5.6, +8.9] | 65.2 ± 0.3 | 77.2 ± 0.3 | 1.3× |
| c1 | + recency features (C1) | 2 | 68.34 ± 0.51 | +1.95 [+0.7, +3.1] | 72.24 ± 3.13 | +2.76 [+1.2, +4.7] | 64.0 ± 0.0 | 71.8 ± 5.0 | 1.0× |
| c1_notime_c2 | + recency features (C1), + entity nodes (C2), owner counts v1 (see caveat), − timestamp | 1 | 68.28 | +1.89 [+0.6, +3.2] | 77.79 | +8.32 [+6.6, +10.0] | 64.1 | 78.3 | 1.3× |
| c1_notime_noego | + recency features (C1), no ego flags, − timestamp | 1 | 67.97 | +1.58 [+0.2, +2.9] | 78.00 | +8.53 [+6.8, +10.3] | 63.7 | 77.4 | 1.0× |
| deep | 3 account hops (fan 25,10,10) | 1 | 67.93 | +1.54 [+0.3, +2.8] | 74.90 | +5.43 [+4.2, +6.7] | 64.3 | 75.3 | 4.1× |
| c1_notime_dj | + recency features (C1), disjoint training (B1), − timestamp | 3 | 67.83 ± 0.23 | +1.44 [-0.1, +3.0] | 79.25 ± 0.68 | +9.78 [+8.3, +11.4] | 63.7 ± 0.4 | 78.7 ± 0.4 | 1.3× |
| c1_notime_lr3 | + recency features (C1), − timestamp, lr 0.003 | 1 | 67.83 | +1.44 [-0.2, +3.1] | 78.66 | +9.18 [+7.6, +10.8] | 63.3 | 77.9 | 1.0× |
| c1_notime_b2 | + recency features (C1), + account readout (B2), − timestamp | 1 | 67.82 | +1.43 [-0.1, +3.0] | 78.24 | +8.77 [+7.0, +10.3] | 64.7 | 77.8 | 1.1× |
| c1_notime | + recency features (C1), − timestamp | 5 | 67.73 ± 0.52 | +1.34 [+0.2, +2.5] | 77.18 ± 1.20 | +7.70 [+6.3, +9.3] | 63.8 ± 0.9 | 77.0 ± 1.4 | 1.0× |
| c1_notime_deep_lite | 3 account hops (fan 10,5,5), + recency features (C1), − timestamp | 1 | 67.69 | +1.30 [-0.0, +2.7] | 75.99 | +6.52 [+4.9, +8.3] | 60.7 | 72.1 | 1.9× |
| c1_notime_cal | + recency features (C1), + hour and weekday, − timestamp | 2 | 67.47 ± 0.56 | +1.08 [-0.4, +2.4] | 76.83 ± 0.85 | +7.35 [+5.7, +9.3] | 63.3 ± 0.2 | 76.4 ± 0.7 | 1.0× |
| b2 | + account readout (B2) | 1 | 66.71 | +0.32 [-0.9, +1.5] | 68.38 | -1.10 [-2.8, +0.5] | 62.0 | 74.3 | 1.1× |
| c1_notime_dir | + recency features (C1), + parent links, + direction-aware messages, − timestamp | 3 | 66.41 ± 1.55 | +0.02 [-1.2, +1.2] | 71.37 ± 5.01 | +1.90 [+0.1, +3.9] | 60.7 ± 2.6 | 70.3 ± 6.2 | 1.3× |
| c1_notime_deep | 3 account hops (fan 25,10,10), + recency features (C1), − timestamp | 1 | 66.40 | +0.01 [-1.4, +1.5] | 73.57 | +4.09 [+2.0, +6.6] | 63.1 | 74.4 | 3.9× |
| **r0** | baseline | 5 | 66.39 ± 1.95 |  | 69.47 ± 1.58 |  | 62.2 ± 1.6 | 70.3 ± 1.9 | 1.0× |
| c2 | + entity nodes (C2), owner counts v1 (see caveat) | 1 | 65.95 | -0.44 [-1.8, +0.9] | 69.70 | +0.22 [-2.0, +2.5] | 63.1 | 71.0 | 1.2× |
| wide | wider sampling (fan 100,100) | 1 | 65.35 | -1.04 [-2.6, +0.5] | 69.33 | -0.15 [-1.7, +1.3] | 60.6 | 72.0 | 2.0× |
| dj | disjoint training (B1) | 1 | 65.30 | -1.09 [-2.3, +0.2] | 68.88 | -0.60 [-2.3, +0.9] | 61.0 | 74.1 | 1.3× |
| notime | − timestamp | 1 | 65.17 | -1.22 [-2.7, +0.2] | 71.85 | +2.38 [+0.1, +4.5] | 60.6 | 70.2 | 1.0× |
| wide_b2 | wider sampling (fan 100,100), + account readout (B2) | 1 | 64.92 | -1.47 [-3.1, +0.1] | 71.08 | +1.60 [+0.1, +3.1] | 60.4 | 71.4 | 2.1× |
| nometa | − account metadata | 1 | 54.31 | -12.08 [-15.8, -8.3] | 55.17 | -14.31 [-17.7, -10.9] | 51.9 | 53.5 | 1.0× |

**paper protocol** (sorted by val F1, our protocol)

| variant | change vs r0 | runs | val F1 | Δ val | test F1 | Δ test |
|---|---|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, + account windows, − timestamp | 5 | 69.08 ± 0.63 | +5.37 [+4.2, +6.8] | 77.98 ± 0.78 | +12.49 [+10.8, +14.4] |
| c1_notime_pair_win | + recency features (C1), + pair history, + account windows, − timestamp | 5 | 68.40 ± 1.06 | +4.69 [+3.5, +6.0] | 79.07 ± 0.86 | +13.58 [+12.1, +15.3] |
| c1_notime_pair_win_dir | + recency features (C1), + pair history, + account windows, + parent links, + direction-aware messages, − timestamp | 3 | 68.63 ± 0.38 | +4.92 [+3.7, +6.4] | 74.08 ± 2.58 | +8.59 [+6.3, +11.2] |
| c1_notime_pair_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, − timestamp | 2 | 68.39 ± 1.17 | +4.68 [+3.3, +6.1] | 78.19 ± 2.21 | +12.70 [+11.1, +14.5] |
| c1_notime_win | + recency features (C1), + account windows, − timestamp | 1 | 67.61 | +3.90 [+2.3, +5.5] | 76.46 | +10.98 [+8.9, +13.2] |
| c1_notime_pair | + recency features (C1), + pair history, − timestamp | 5 | 68.08 ± 0.53 | +4.37 [+3.2, +5.8] | 76.85 ± 0.41 | +11.36 [+9.9, +13.0] |
| c1_notime_3c | + recency features (C1), 3 classes (in / out of pattern), − timestamp | 1 | 68.29 | +4.57 [+3.1, +6.3] | 76.73 | +11.24 [+9.0, +13.4] |
| c1_notime_c2v2 | + recency features (C1), + entity nodes (C2), fixed owner counts, − timestamp | 5 | 68.21 ± 0.50 | +4.50 [+3.3, +5.8] | 76.81 ± 0.81 | +11.32 [+9.4, +13.4] |
| c1 | + recency features (C1) | 2 | 66.89 ± 1.16 | +3.18 [+2.0, +4.4] | 70.13 ± 2.28 | +4.64 [+3.2, +6.3] |
| c1_notime_c2 | + recency features (C1), + entity nodes (C2), owner counts v1 (see caveat), − timestamp | 1 | 68.13 | +4.42 [+3.0, +5.8] | 77.74 | +12.25 [+10.4, +14.1] |
| c1_notime_noego | + recency features (C1), no ego flags, − timestamp | 1 | 67.34 | +3.63 [+2.1, +5.2] | 77.99 | +12.50 [+10.8, +14.3] |
| deep | 3 account hops (fan 25,10,10) | 1 | 65.41 | +1.69 [+0.4, +3.1] | 71.49 | +6.00 [+4.6, +7.3] |
| c1_notime_dj | + recency features (C1), disjoint training (B1), − timestamp | 3 | 67.42 ± 0.38 | +3.71 [+2.0, +5.6] | 78.88 ± 0.17 | +13.40 [+11.8, +15.0] |
| c1_notime_lr3 | + recency features (C1), − timestamp, lr 0.003 | 1 | 66.86 | +3.14 [+1.6, +4.7] | 75.95 | +10.46 [+9.0, +12.2] |
| c1_notime_b2 | + recency features (C1), + account readout (B2), − timestamp | 1 | 66.86 | +3.14 [+1.6, +4.7] | 75.91 | +10.42 [+8.6, +12.2] |
| c1_notime | + recency features (C1), − timestamp | 5 | 67.05 ± 0.44 | +3.34 [+2.1, +4.7] | 77.00 ± 0.48 | +11.51 [+10.0, +13.1] |
| c1_notime_deep_lite | 3 account hops (fan 10,5,5), + recency features (C1), − timestamp | 1 | 67.09 | +3.38 [+1.9, +5.0] | 75.38 | +9.89 [+8.2, +11.9] |
| c1_notime_cal | + recency features (C1), + hour and weekday, − timestamp | 2 | 66.78 ± 0.22 | +3.07 [+1.6, +4.7] | 76.24 ± 1.15 | +10.76 [+9.1, +12.6] |
| b2 | + account readout (B2) | 2 | 64.99 ± 1.26 | +1.28 [+0.1, +2.5] | 66.05 ± 1.92 | +0.57 [-0.7, +1.8] |
| c1_notime_dir | + recency features (C1), + parent links, + direction-aware messages, − timestamp | 3 | 65.86 ± 1.54 | +2.15 [+0.8, +3.6] | 71.14 ± 4.58 | +5.65 [+3.7, +7.9] |
| c1_notime_deep | 3 account hops (fan 25,10,10), + recency features (C1), − timestamp | 1 | 65.89 | +2.18 [+0.5, +4.1] | 73.96 | +8.47 [+6.3, +11.0] |
| **r0** | baseline | 5 | 63.71 ± 1.92 |  | 65.49 ± 1.51 |  |
| c2 | + entity nodes (C2), owner counts v1 (see caveat) | 1 | 63.41 | -0.30 [-1.6, +1.0] | 63.95 | -1.54 [-3.5, +0.3] |
| wide | wider sampling (fan 100,100) | 1 | 64.43 | +0.72 [-0.9, +2.3] | 68.33 | +2.85 [+1.2, +4.4] |
| dj | disjoint training (B1) | 1 | 61.65 | -2.06 [-4.0, -0.2] | 67.14 | +1.65 [-0.4, +3.6] |
| notime | − timestamp | 1 | 64.36 | +0.65 [-0.7, +2.2] | 72.75 | +7.26 [+5.4, +9.1] |
| wide_b2 | wider sampling (fan 100,100), + account readout (B2) | 1 | 60.10 | -3.61 [-6.6, -0.6] | 63.00 | -2.49 [-4.6, -0.4] |
| nometa | − account metadata | 1 | 52.96 | -10.76 [-14.5, -7.1] | 55.04 | -10.45 [-13.8, -6.9] |

Not in the tables (unfinished): deep_b2 (stopped at 14/30 epochs).

**Unfinished runs so far**: best val F1 up to the run's latest epoch *k*, against the best of c1_notime's seeds (mean ± sd) and r0's seeds up to the same epoch *k*.

| run | change vs r0 | status | val F1 tuned | c1_notime tuned | Δ c1_notime tuned | Δ r0 tuned | val F1 @0.5 | c1_notime @0.5 | Δ c1_notime @0.5 | Δ r0 @0.5 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deep_b2 | 3 account hops (fan 25,10,10), + account readout (B2) | stopped at 14/30 epochs | 66.08 | 67.14 ± 0.67 | -1.05 | +1.35 | 65.49 | 66.71 ± 0.69 | -1.21 | +3.22 |

![leaderboard](figures/leaderboard.png)

Dots: single runs. Black bar: the variant's mean. Grey line: r0's mean. Labels give the number of runs (b2's second run, b2_shared, predates our protocol, so it appears in the paper rows only).

## 2. Precision, recall and thresholds (shortlist: r0, c1_notime, c1_notime_c2v2, c1_notime_pair, c1_notime_pair_win, c1_notime_pair_c2, c1_notime_pair_win_c2; our-protocol epochs)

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

Each run's paper-protocol checkpoint re-scored 3× per mode; the table gives disjoint − shared (mean over passes), averaged over the variant's runs (range across runs in brackets). For variants trained disjoint (B1), the shared pass scores a model in a setting it never trained in, so their large differences are not a gain from disjoint evaluation; compare them in the disjoint-evaluation table below.

F1 difference (points):

| variant | runs | val @0.5 | val tuned | test @0.5 | test tuned |
|---|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | 5 | +0.62 (+0.1 to +1.6) | +0.62 (+0.0 to +1.6) | +1.10 (+0.0 to +2.3) | +1.25 (-0.2 to +2.5) |
| c1_notime_pair_win | 5 | +0.31 (-0.0 to +1.0) | +0.26 (+0.0 to +0.9) | +0.28 (-0.5 to +1.3) | +0.30 (-0.7 to +1.2) |
| c1_notime_pair_win_dir | 3 | +2.31 (+1.9 to +2.7) | +2.40 (+1.9 to +2.9) | +8.27 (+7.2 to +9.7) | +8.81 (+7.5 to +10.1) |
| c1_notime_pair_c2 | 2 | +1.15 (+0.4 to +1.9) | +1.28 (+0.3 to +2.2) | +2.10 (+0.7 to +3.5) | +2.34 (+0.6 to +4.1) |
| c1_notime_win | 1 | +1.01 | +0.94 | +2.31 | +2.29 |
| c1_notime_pair | 5 | +0.66 (-0.1 to +1.3) | +0.92 (+0.1 to +1.8) | +1.58 (+0.9 to +2.4) | +1.62 (+0.6 to +2.4) |
| c1_notime_3c | 1 | +1.12 | +1.28 | +3.35 | +3.18 |
| c1_notime_c2v2 | 5 | +1.11 (+0.9 to +1.6) | +1.26 (+1.0 to +2.0) | +3.30 (+2.6 to +3.8) | +3.50 (+2.9 to +4.2) |
| c1 | 2 | +0.29 (+0.3 to +0.3) | +1.06 (+0.6 to +1.5) | +0.91 (-1.0 to +2.8) | +3.25 (+3.1 to +3.4) |
| c1_notime_c2 | 1 | +1.49 | +1.44 | +2.59 | +2.81 |
| deep | 1 | +0.14 | +0.23 | -0.67 | +0.28 |
| c1_notime_dj | 3 | +6.59 (+1.5 to +16.2) | +3.95 (+1.7 to +8.3) | +14.03 (+2.2 to +37.1) | +9.72 (+2.7 to +23.4) |
| c1_notime_lr3 | 1 | +0.58 | +0.62 | +1.66 | +1.81 |
| c1_notime_b2 | 1 | +1.01 | +1.15 | +2.54 | +3.58 |
| c1_notime | 5 | +0.62 (-1.7 to +1.2) | +0.93 (-0.9 to +1.8) | +1.90 (-0.2 to +3.5) | +2.44 (+1.3 to +3.4) |
| c1_notime_deep_lite | 1 | +0.54 | +0.68 | +1.91 | +1.77 |
| c1_notime_cal | 2 | +1.10 (+1.1 to +1.1) | +1.12 (+1.1 to +1.1) | +2.77 (+2.8 to +2.8) | +3.10 (+2.9 to +3.3) |
| b2 | 2 | +0.29 (-0.0 to +0.6) | +0.58 (+0.2 to +1.0) | -0.38 (-0.5 to -0.3) | +0.80 (+0.1 to +1.5) |
| c1_notime_dir | 3 | +3.16 (+2.1 to +3.8) | +3.10 (+2.2 to +3.9) | +9.34 (+5.1 to +14.4) | +9.35 (+5.0 to +15.0) |
| c1_notime_deep | 1 | +1.55 | +1.99 | +3.97 | +4.53 |
| r0 | 5 | -0.29 (-0.6 to -0.1) | +0.18 (+0.1 to +0.5) | +0.31 (-0.9 to +1.6) | +1.66 (+0.6 to +2.6) |
| c2 | 1 | -0.36 | -0.01 | +2.51 | +3.14 |
| wide | 1 | +0.63 | +0.94 | +0.19 | +1.49 |
| dj | 1 | -0.17 | +0.09 | -0.48 | -1.31 |
| notime | 1 | +0.08 | +0.28 | +1.15 | +1.20 |
| wide_b2 | 1 | +1.36 | +1.05 | -4.32 | -5.19 |
| nometa | 1 | +0.47 | +2.43 | +0.16 | +7.11 |

Recall difference at 0.5 (points), split by whether an illicit seed shares an account with another seed of its evaluation batch:

| variant | runs | val contaminated | val clean | test contaminated | test clean |
|---|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | 5 | +0.28 (+0.1 to +0.6) | +0.24 (-0.1 to +0.5) | +1.63 (+0.2 to +3.3) | +0.28 (+0.1 to +0.5) |
| c1_notime_pair_win | 5 | +0.17 (-0.1 to +0.5) | +0.12 (-0.1 to +0.6) | +0.38 (-1.1 to +1.2) | -0.09 (-0.2 to +0.2) |
| c1_notime_pair_win_dir | 3 | +1.09 (+0.6 to +1.6) | +0.40 (+0.2 to +0.8) | +11.73 (+9.7 to +14.5) | +0.26 (-0.0 to +0.6) |
| c1_notime_pair_c2 | 2 | +0.23 (+0.0 to +0.5) | +0.30 (-0.2 to +0.8) | +1.89 (+0.9 to +2.9) | +0.93 (+0.7 to +1.1) |
| c1_notime_win | 1 | +0.47 | +1.10 | +3.54 | +0.79 |
| c1_notime_pair | 5 | +0.23 (-0.3 to +0.7) | +0.73 (-0.2 to +1.9) | +2.67 (+0.1 to +4.7) | +0.55 (-0.2 to +1.4) |
| c1_notime_3c | 1 | -0.31 | +0.34 | +4.84 | +0.88 |
| c1_notime_c2v2 | 5 | +0.13 (-0.6 to +0.7) | +1.03 (+0.3 to +2.0) | +4.99 (+4.1 to +6.3) | +1.11 (-0.4 to +2.6) |
| c1 | 2 | +0.29 (+0.3 to +0.3) | +1.91 (+1.5 to +2.3) | +3.43 (+0.5 to +6.4) | +2.29 (+1.6 to +3.0) |
| c1_notime_c2 | 1 | +0.10 | +1.02 | +3.14 | +0.97 |
| deep | 1 | +0.16 | +0.85 | +0.89 | +0.97 |
| c1_notime_dj | 3 | +0.41 (+0.1 to +1.0) | +0.99 (+0.4 to +1.5) | +1.40 (+0.7 to +1.9) | +1.35 (+1.1 to +1.7) |
| c1_notime_lr3 | 1 | -0.05 | +0.17 | +0.41 | +1.41 |
| c1_notime_b2 | 1 | -0.41 | +0.59 | +3.00 | +1.50 |
| c1_notime | 5 | +0.04 (-0.2 to +0.3) | +1.24 (+0.3 to +2.3) | +3.02 (+0.6 to +4.9) | +1.46 (+0.7 to +2.5) |
| c1_notime_deep_lite | 1 | +0.31 | +0.51 | +4.06 | +1.32 |
| c1_notime_cal | 2 | +0.05 (-0.2 to +0.3) | +1.10 (+0.6 to +1.6) | +4.12 (+3.5 to +4.7) | +0.97 (+0.9 to +1.1) |
| b2 | 2 | +0.05 (-0.4 to +0.5) | +0.81 (+0.4 to +1.2) | +1.14 (+0.8 to +1.5) | +1.19 (+0.8 to +1.6) |
| c1_notime_dir | 3 | +2.97 (+1.1 to +4.2) | +0.71 (+0.3 to +1.0) | +12.56 (+3.1 to +20.9) | +0.68 (+0.3 to +1.1) |
| c1_notime_deep | 1 | +0.00 | +1.87 | +5.68 | +1.06 |
| r0 | 5 | +0.03 (-0.2 to +0.4) | +0.39 (-0.6 to +1.4) | +2.88 (+0.7 to +5.4) | +0.90 (+0.4 to +2.2) |
| c2 | 1 | +0.21 | +0.51 | +7.00 | +0.97 |
| wide | 1 | +1.09 | +1.02 | +1.43 | +1.15 |
| dj | 1 | +0.21 | +0.42 | +0.30 | +1.32 |
| notime | 1 | -0.16 | +0.68 | +1.57 | +0.79 |
| wide_b2 | 1 | +2.70 | +0.17 | +1.70 | +1.32 |
| nometa | 1 | +19.23 | +4.92 | +19.14 | +4.41 |

**Scores with disjoint evaluation**, so B1 and the rest are compared on the same footing. Paper-protocol checkpoints; each run's probabilities averaged over its disjoint passes, thresholded at the value best on val. Ensemble: the mean over the variant's runs. Δ (val): mean over runs minus c1_notime's mean, and ensemble minus c1_notime's ensemble, with paired bootstrap intervals.

| variant | change vs r0 | runs | val F1, runs | Δ vs c1_notime, runs | val F1, ensemble | Δ vs c1_notime, ensembles | test F1, runs | test F1, ensemble |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, + account windows, − timestamp | 5 | 70.21 ± 0.97 | +1.70 [+0.6, +2.9] | 71.65 | +1.01 [-0.2, +2.4] | 79.37 ± 1.50 | 81.47 |
| c1_notime_pair_win | + recency features (C1), + pair history, + account windows, − timestamp | 5 | 69.28 ± 1.12 | +0.77 [-0.2, +1.7] | 70.33 | -0.31 [-1.4, +0.7] | 79.38 ± 1.41 | 81.13 |
| c1_notime_pair_win_dir | + recency features (C1), + pair history, + account windows, + parent links, + direction-aware messages, − timestamp | 3 | 71.55 ± 0.71 | +3.04 [+2.1, +4.1] | 72.29 | +1.65 [+0.6, +2.7] | 82.01 ± 1.06 | 83.11 |
| c1_notime_pair_c2 | + recency features (C1), + entity nodes (C2), fixed owner counts, + pair history, − timestamp | 2 | 69.96 ± 0.35 | +1.45 [+0.7, +2.3] | 70.86 | +0.23 [-0.7, +1.1] | 80.85 ± 0.31 | 81.70 |
| c1_notime_win | + recency features (C1), + account windows, − timestamp | 1 | 68.76 | +0.25 [-0.9, +1.4] |  |  | 79.15 |  |
| c1_notime_pair | + recency features (C1), + pair history, − timestamp | 5 | 69.45 ± 1.17 | +0.94 [+0.3, +1.7] | 70.76 | +0.12 [-0.8, +1.0] | 79.12 ± 0.86 | 80.79 |
| c1_notime_3c | + recency features (C1), 3 classes (in / out of pattern), − timestamp | 1 | 69.49 | +0.98 [-0.1, +2.1] |  |  | 80.18 |  |
| c1_notime_c2v2 | + recency features (C1), + entity nodes (C2), fixed owner counts, − timestamp | 5 | 69.78 ± 0.34 | +1.27 [+0.5, +2.1] | 71.17 | +0.53 [-0.5, +1.5] | 80.41 ± 0.51 | 81.96 |
| c1 | + recency features (C1) | 2 | 69.19 ± 0.15 | +0.68 [-0.2, +1.5] | 70.35 | -0.29 [-1.3, +0.6] | 75.34 ± 1.99 | 77.33 |
| c1_notime_c2 | + recency features (C1), + entity nodes (C2), owner counts v1 (see caveat), − timestamp | 1 | 69.58 | +1.07 [+0.1, +2.1] |  |  | 80.26 |  |
| deep | 3 account hops (fan 25,10,10) | 1 | 67.71 | -0.81 [-2.2, +0.5] |  |  | 76.87 |  |
| c1_notime_dj | + recency features (C1), disjoint training (B1), − timestamp | 3 | 68.21 ± 0.62 | -0.30 [-0.9, +0.3] | 69.79 | -0.85 [-1.8, +0.1] | 79.44 ± 0.33 | 80.29 |
| c1_notime_lr3 | + recency features (C1), − timestamp, lr 0.003 | 1 | 68.65 | +0.14 [-0.8, +1.1] |  |  | 80.27 |  |
| c1_notime_b2 | + recency features (C1), + account readout (B2), − timestamp | 1 | 68.68 | +0.17 [-1.0, +1.4] |  |  | 79.41 |  |
| c1_notime | + recency features (C1), − timestamp | 5 | 68.51 ± 0.99 |  | 70.64 |  | 80.07 ± 0.78 | 81.61 |
| c1_notime_deep_lite | 3 account hops (fan 10,5,5), + recency features (C1), − timestamp | 1 | 68.15 | -0.36 [-1.5, +0.9] |  |  | 77.93 |  |
| c1_notime_cal | + recency features (C1), + hour and weekday, − timestamp | 2 | 68.53 ± 0.53 | +0.02 [-0.9, +0.9] | 69.68 | -0.96 [-2.2, +0.1] | 79.80 ± 0.20 | 81.13 |
| b2 | + account readout (B2) | 2 | 67.29 ± 0.88 | -1.22 [-2.5, +0.0] | 69.24 | -1.39 [-2.6, -0.2] | 71.42 ± 3.07 | 73.37 |
| c1_notime_dir | + recency features (C1), + parent links, + direction-aware messages, − timestamp | 3 | 69.48 ± 1.08 | +0.97 [+0.3, +1.7] | 70.07 | -0.57 [-1.6, +0.4] | 80.36 ± 0.34 | 81.77 |
| c1_notime_deep | 3 account hops (fan 25,10,10), + recency features (C1), − timestamp | 1 | 68.41 | -0.11 [-1.5, +1.1] |  |  | 78.70 |  |
| r0 | baseline | 5 | 65.86 ± 2.06 | -2.65 [-3.9, -1.5] | 67.98 | -2.66 [-4.0, -1.5] | 71.89 ± 2.53 | 74.42 |
| c2 | + entity nodes (C2), owner counts v1 (see caveat) | 1 | 66.03 | -2.48 [-4.4, -0.7] |  |  | 73.59 |  |
| wide | wider sampling (fan 100,100) | 1 | 66.02 | -2.49 [-4.7, -0.4] |  |  | 73.56 |  |
| dj | disjoint training (B1) | 1 | 62.68 | -5.83 [-8.3, -3.9] |  |  | 70.20 |  |
| notime | − timestamp | 1 | 65.37 | -3.14 [-4.7, -1.6] |  |  | 75.52 |  |
| wide_b2 | wider sampling (fan 100,100), + account readout (B2) | 1 | 63.17 | -5.34 [-8.5, -2.5] |  |  | 55.39 |  |
| nometa | − account metadata | 1 | 57.90 | -10.61 [-12.8, -8.5] |  |  | 63.55 |  |

## 6. Seed ensembles and overlap between runs

Seed ensemble: the mean of a variant's run probabilities (our-protocol epochs), thresholded at the value best on val.

| variant | runs | val F1, single runs | val F1, ensemble | test F1, single runs | test F1, ensemble | test AP, ensemble | Δ test vs r0 ensemble |
|---|---:|---:|---:|---:|---:|---:|---:|
| c1 | 2 | 68.34 ± 0.51 | 68.83 | 72.24 ± 3.13 | 72.64 [68.7, 76.0] | 75.8 | -1.66 [-3.6, +0.7] |
| c1_notime | 5 | 67.73 ± 0.52 | 69.14 | 77.18 ± 1.20 | 79.28 [75.5, 82.3] | 80.3 | +4.98 [+3.4, +6.8] |
| c1_notime_c2v2 | 5 | 68.59 ± 0.44 | 69.78 | 76.64 ± 0.38 | 77.43 [73.7, 80.4] | 79.5 | +3.13 [+1.2, +5.1] |
| c1_notime_cal | 2 | 67.47 ± 0.56 | 67.83 | 76.83 ± 0.85 | 77.49 [73.6, 80.6] | 78.0 | +3.18 [+1.2, +5.2] |
| c1_notime_dir | 3 | 66.41 ± 1.55 | 68.09 | 71.37 ± 5.01 | 76.57 [72.8, 79.8] | 76.4 | +2.27 [+0.6, +4.0] |
| c1_notime_dj | 3 | 67.83 ± 0.23 | 69.66 | 79.25 ± 0.68 | 80.16 [76.1, 83.1] | 80.8 | +5.86 [+4.2, +7.5] |
| c1_notime_pair | 5 | 68.74 ± 0.26 | 70.58 | 77.25 ± 0.63 | 78.64 [74.5, 81.8] | 79.6 | +4.34 [+2.7, +6.0] |
| c1_notime_pair_c2 | 2 | 69.15 ± 0.33 | 69.76 | 78.80 ± 1.31 | 79.35 [75.5, 82.3] | 81.0 | +5.05 [+3.3, +6.8] |
| c1_notime_pair_win | 5 | 69.51 ± 0.29 | 70.40 | 78.58 ± 0.51 | 79.94 [76.1, 83.0] | 80.5 | +5.64 [+3.8, +7.6] |
| c1_notime_pair_win_c2 | 5 | 70.11 ± 0.56 | 71.16 | 78.47 ± 0.68 | 79.30 [75.9, 82.2] | 81.0 | +5.00 [+2.7, +7.5] |
| c1_notime_pair_win_dir | 3 | 69.19 ± 0.36 | 70.02 | 72.73 ± 2.99 | 75.31 [71.6, 78.2] | 74.9 | +1.01 [-1.4, +3.5] |
| r0 | 5 | 66.39 ± 1.95 | 68.94 | 69.47 ± 1.58 | 74.30 [70.3, 77.5] | 74.9 |  |

![overlap](figures/overlap.png)

Shortlisted runs (our-protocol epochs, own thresholds), grouped by variant: the blocks along the diagonal compare seeds of one variant.

Illicit txns by how many of the shortlisted runs flag them:

| caught by | val illicit | test illicit | val % | test % |
|---|---:|---:|---:|---:|
| 0 of 32 runs | 371 | 352 | 35.8 | 21.8 |
| 1 of 32 runs | 19 | 18 | 1.8 | 1.1 |
| 2 of 32 runs | 11 | 12 | 1.1 | 0.7 |
| 3 of 32 runs | 7 | 8 | 0.7 | 0.5 |
| 4 of 32 runs | 0 | 6 | 0.0 | 0.4 |
| 5 of 32 runs | 5 | 3 | 0.5 | 0.2 |
| 6 of 32 runs | 4 | 7 | 0.4 | 0.4 |
| 7 of 32 runs | 4 | 3 | 0.4 | 0.2 |
| 8 of 32 runs | 5 | 6 | 0.5 | 0.4 |
| 9 of 32 runs | 3 | 5 | 0.3 | 0.3 |
| 10 of 32 runs | 1 | 4 | 0.1 | 0.2 |
| 11 of 32 runs | 5 | 6 | 0.5 | 0.4 |
| 12 of 32 runs | 4 | 10 | 0.4 | 0.6 |
| 13 of 32 runs | 3 | 3 | 0.3 | 0.2 |
| 14 of 32 runs | 1 | 9 | 0.1 | 0.6 |
| 15 of 32 runs | 2 | 6 | 0.2 | 0.4 |
| 16 of 32 runs | 2 | 5 | 0.2 | 0.3 |
| 17 of 32 runs | 5 | 9 | 0.5 | 0.6 |
| 18 of 32 runs | 3 | 14 | 0.3 | 0.9 |
| 19 of 32 runs | 6 | 13 | 0.6 | 0.8 |
| 20 of 32 runs | 6 | 13 | 0.6 | 0.8 |
| 21 of 32 runs | 6 | 14 | 0.6 | 0.9 |
| 22 of 32 runs | 3 | 19 | 0.3 | 1.2 |
| 23 of 32 runs | 5 | 18 | 0.5 | 1.1 |
| 24 of 32 runs | 5 | 15 | 0.5 | 0.9 |
| 25 of 32 runs | 10 | 21 | 1.0 | 1.3 |
| 26 of 32 runs | 4 | 25 | 0.4 | 1.6 |
| 27 of 32 runs | 7 | 19 | 0.7 | 1.2 |
| 28 of 32 runs | 12 | 31 | 1.2 | 1.9 |
| 29 of 32 runs | 20 | 54 | 1.9 | 3.4 |
| 30 of 32 runs | 26 | 90 | 2.5 | 5.6 |
| 31 of 32 runs | 56 | 136 | 5.4 | 8.4 |
| 32 of 32 runs | 415 | 657 | 40.1 | 40.8 |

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
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | 1 | done | 333 | 429 | 2.4 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | 2 | done | 340 | 438 | 2.5 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | 3 | done | 337 | 434 | 2.4 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | 4 | done | 334 | 432 | 2.5 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | 5 | done | 349 | 449 | 2.4 |
| c1_notime_pair_win | c1_notime_pair_win | 1 | done | 267 | 346 | 1.9 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | 2 | done | 265 | 343 | 1.9 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | 3 | done | 266 | 344 | 1.9 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | 4 | done | 279 | 360 | 1.9 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | 5 | done | 271 | 351 | 1.9 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | 1 | done | 343 | 449 | 2.0 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | 2 | done | 338 | 443 | 2.0 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | 3 | done | 336 | 441 | 2.0 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | 1 | done | 341 | 438 | 2.4 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | 2 | done | 332 | 427 | 2.4 |
| c1_notime_win | c1_notime_win | 1 | done | 264 | 342 | 1.9 |
| c1_notime_pair | c1_notime_pair | 1 | done | 264 | 341 | 1.9 |
| c1_notime_pair_s2 | c1_notime_pair | 2 | done | 263 | 339 | 1.9 |
| c1_notime_pair_s3 | c1_notime_pair | 3 | done | 260 | 335 | 1.9 |
| c1_notime_pair_s4 | c1_notime_pair | 4 | done | 260 | 335 | 1.9 |
| c1_notime_pair_s5 | c1_notime_pair | 5 | done | 258 | 333 | 1.9 |
| c1_notime_3c | c1_notime_3c | 1 | done | 269 | 347 | 1.9 |
| c1_notime_c2v2 | c1_notime_c2v2 | 1 | done | 334 | 428 | 2.4 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | 2 | done | 331 | 424 | 2.4 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | 3 | done | 326 | 418 | 2.4 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | 4 | done | 332 | 427 | 2.4 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | 5 | done | 329 | 422 | 2.4 |
| c1 | c1 | 1 | done | 264 | 337 | 1.9 |
| c1_s2 | c1 | 2 | done | 260 | 336 | 1.9 |
| c1_notime_c2 | c1_notime_c2 | 1 | done | 328 | 420 | 2.4 |
| c1_notime_noego | c1_notime_noego | 1 | done | 261 | 336 | 1.9 |
| deep | deep | 1 | done | 1096 | 1362 | 7.7 |
| c1_notime_dj | c1_notime_dj | 1 | done | 329 | 449 | 2.7 |
| c1_notime_dj_s2 | c1_notime_dj | 2 | done | 326 | 445 | 2.6 |
| c1_notime_dj_s3 | c1_notime_dj | 3 | done | 342 | 466 | 2.6 |
| c1_notime_lr3 | c1_notime_lr3 | 1 | done | 259 | 333 | 1.9 |
| c1_notime_b2 | c1_notime_b2 | 1 | done | 283 | 358 | 1.9 |
| c1_notime | c1_notime | 1 | done | 264 | 337 | 1.9 |
| c1_notime_s2 | c1_notime | 2 | done | 258 | 333 | 1.9 |
| c1_notime_s3 | c1_notime | 3 | done | 269 | 346 | 1.9 |
| c1_notime_s4 | c1_notime | 4 | done | 258 | 333 | 1.9 |
| c1_notime_s5 | c1_notime | 5 | done | 259 | 334 | 1.9 |
| c1_notime_deep_lite | c1_notime_deep_lite | 1 | done | 519 | 648 | 4.0 |
| c1_notime_cal | c1_notime_cal | 1 | done | 260 | 335 | 1.9 |
| c1_notime_cal_s2 | c1_notime_cal | 2 | done | 264 | 340 | 1.9 |
| b2 | b2 | 1 | done | 296 | 370 | 1.9 |
| b2_shared | b2 | 1 (rerun) | done (round 1, paper protocol only) | 286 | 358 | 1.9 |
| c1_notime_dir | c1_notime_dir | 1 | done | 332 | 434 | 2.0 |
| c1_notime_dir_s2 | c1_notime_dir | 2 | done | 336 | 438 | 2.0 |
| c1_notime_dir_s3 | c1_notime_dir | 3 | done | 333 | 434 | 2.0 |
| c1_notime_deep | c1_notime_deep | 1 | done | 1031 | 1310 | 7.7 |
| r0 | r0 | 1 | done | 264 | 336 | 1.9 |
| r0_s2 | r0 | 2 | done | 261 | 336 | 1.9 |
| r0_s3 | r0 | 3 | done | 258 | 332 | 1.9 |
| r0_s4 | r0 | 4 | done | 261 | 336 | 1.9 |
| r0_s5 | r0 | 5 | done | 264 | 340 | 1.9 |
| c2 | c2 | 1 | done | 327 | 419 | 2.4 |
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
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | ours | 17 | 0.76 | 70.23 | [65.3, 74.1] | 88.3 | 58.3 | 684 | 604 | 80 | 432 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | ours | 19 | 0.64 | 70.89 | [66.3, 74.7] | 93.1 | 57.2 | 637 | 593 | 44 | 443 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | ours | 26 | 0.65 | 69.47 | [64.4, 73.3] | 87.9 | 57.4 | 677 | 595 | 82 | 441 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | ours | 19 | 0.87 | 69.69 | [64.8, 73.6] | 89.3 | 57.1 | 663 | 592 | 71 | 444 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | ours | 24 | 0.79 | 70.25 | [65.5, 73.9] | 92.2 | 56.8 | 638 | 588 | 50 | 448 |
| c1_notime_pair_win | c1_notime_pair_win | ours | 25 | 0.76 | 69.90 | [65.0, 73.8] | 90.2 | 57.0 | 655 | 591 | 64 | 445 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | ours | 26 | 0.84 | 69.24 | [64.3, 73.2] | 90.0 | 56.3 | 648 | 583 | 65 | 453 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | ours | 19 | 0.92 | 69.72 | [64.8, 73.4] | 92.9 | 55.8 | 622 | 578 | 44 | 458 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | ours | 24 | 0.95 | 69.42 | [64.6, 73.4] | 93.8 | 55.1 | 609 | 571 | 38 | 465 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | ours | 21 | 0.88 | 69.25 | [64.3, 73.1] | 90.5 | 56.1 | 642 | 581 | 61 | 455 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | ours | 22 | 0.70 | 69.30 | [64.1, 73.3] | 90.9 | 56.0 | 638 | 580 | 58 | 456 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | ours | 17 | 0.58 | 69.47 | [64.6, 73.4] | 90.0 | 56.6 | 651 | 586 | 65 | 450 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | ours | 20 | 0.81 | 68.79 | [63.8, 72.6] | 91.0 | 55.3 | 630 | 573 | 57 | 463 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | ours | 24 | 0.70 | 68.92 | [63.7, 72.8] | 89.1 | 56.2 | 653 | 582 | 71 | 454 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | ours | 20 | 0.52 | 69.38 | [64.3, 73.3] | 91.5 | 55.9 | 633 | 579 | 54 | 457 |
| c1_notime_win | c1_notime_win | ours | 24 | 0.75 | 68.81 | [63.8, 72.7] | 89.8 | 55.8 | 644 | 578 | 66 | 458 |
| c1_notime_pair | c1_notime_pair | ours | 19 | 0.63 | 68.42 | [63.6, 72.4] | 89.9 | 55.2 | 636 | 572 | 64 | 464 |
| c1_notime_pair_s2 | c1_notime_pair | ours | 20 | 0.66 | 68.56 | [63.5, 72.6] | 88.4 | 56.0 | 656 | 580 | 76 | 456 |
| c1_notime_pair_s3 | c1_notime_pair | ours | 19 | 0.73 | 68.80 | [63.7, 72.9] | 91.8 | 55.0 | 621 | 570 | 51 | 466 |
| c1_notime_pair_s4 | c1_notime_pair | ours | 22 | 0.54 | 69.11 | [64.1, 73.1] | 89.0 | 56.5 | 657 | 585 | 72 | 451 |
| c1_notime_pair_s5 | c1_notime_pair | ours | 21 | 0.78 | 68.81 | [63.8, 72.8] | 87.4 | 56.8 | 673 | 588 | 85 | 448 |
| c1_notime_3c | c1_notime_3c | ours | 30 | 0.81 | 68.71 | [63.5, 72.6] | 91.2 | 55.1 | 626 | 571 | 55 | 465 |
| c1_notime_c2v2 | c1_notime_c2v2 | ours | 16 | 0.49 | 69.16 | [64.1, 73.2] | 89.7 | 56.3 | 650 | 583 | 67 | 453 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | ours | 16 | 0.94 | 68.39 | [63.2, 72.4] | 87.4 | 56.2 | 666 | 582 | 84 | 454 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | ours | 22 | 0.63 | 68.67 | [63.6, 72.6] | 88.3 | 56.2 | 659 | 582 | 77 | 454 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | ours | 18 | 0.72 | 67.98 | [63.0, 71.9] | 84.9 | 56.7 | 691 | 587 | 104 | 449 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | ours | 25 | 0.75 | 68.74 | [63.9, 72.6] | 90.5 | 55.4 | 634 | 574 | 60 | 462 |
| c1 | c1 | ours | 30 | 0.80 | 68.70 | [63.7, 72.7] | 90.1 | 55.5 | 638 | 575 | 63 | 461 |
| c1_s2 | c1 | ours | 20 | 0.91 | 67.98 | [62.7, 72.1] | 88.7 | 55.1 | 644 | 571 | 73 | 465 |
| c1_notime_c2 | c1_notime_c2 | ours | 18 | 0.54 | 68.28 | [63.2, 72.2] | 88.0 | 55.8 | 657 | 578 | 79 | 458 |
| c1_notime_noego | c1_notime_noego | ours | 18 | 0.70 | 67.97 | [62.7, 72.1] | 93.0 | 53.6 | 597 | 555 | 42 | 481 |
| deep | deep | ours | 18 | 0.79 | 67.93 | [62.7, 71.9] | 87.8 | 55.4 | 654 | 574 | 80 | 462 |
| c1_notime_dj | c1_notime_dj | ours | 19 | 0.69 | 67.81 | [62.6, 71.9] | 93.2 | 53.3 | 592 | 552 | 40 | 484 |
| c1_notime_dj_s2 | c1_notime_dj | ours | 19 | 0.69 | 67.60 | [62.6, 71.6] | 92.2 | 53.4 | 600 | 553 | 47 | 483 |
| c1_notime_dj_s3 | c1_notime_dj | ours | 19 | 0.42 | 68.07 | [63.1, 71.9] | 90.0 | 54.7 | 630 | 567 | 63 | 469 |
| c1_notime_lr3 | c1_notime_lr3 | ours | 19 | 0.67 | 67.83 | [62.6, 71.9] | 89.4 | 54.6 | 633 | 566 | 67 | 470 |
| c1_notime_b2 | c1_notime_b2 | ours | 22 | 0.81 | 67.82 | [62.6, 71.9] | 89.2 | 54.7 | 636 | 567 | 69 | 469 |
| c1_notime | c1_notime | ours | 16 | 0.57 | 68.21 | [63.2, 72.2] | 88.7 | 55.4 | 647 | 574 | 73 | 462 |
| c1_notime_s2 | c1_notime | ours | 19 | 0.57 | 66.95 | [61.7, 71.1] | 89.5 | 53.5 | 619 | 554 | 65 | 482 |
| c1_notime_s3 | c1_notime | ours | 21 | 0.91 | 67.48 | [62.3, 71.6] | 91.4 | 53.5 | 606 | 554 | 52 | 482 |
| c1_notime_s4 | c1_notime | ours | 19 | 0.54 | 68.13 | [63.2, 72.2] | 84.8 | 56.9 | 696 | 590 | 106 | 446 |
| c1_notime_s5 | c1_notime | ours | 17 | 0.74 | 67.87 | [63.0, 72.0] | 90.4 | 54.3 | 623 | 563 | 60 | 473 |
| c1_notime_deep_lite | c1_notime_deep_lite | ours | 19 | 0.58 | 67.69 | [62.7, 71.6] | 86.5 | 55.6 | 666 | 576 | 90 | 460 |
| c1_notime_cal | c1_notime_cal | ours | 23 | 0.76 | 67.87 | [62.5, 71.9] | 90.4 | 54.3 | 623 | 563 | 60 | 473 |
| c1_notime_cal_s2 | c1_notime_cal | ours | 24 | 0.90 | 67.08 | [62.1, 71.1] | 92.5 | 52.6 | 589 | 545 | 44 | 491 |
| b2 | b2 | ours | 14 | 0.97 | 66.71 | [61.4, 70.7] | 86.1 | 54.4 | 655 | 564 | 91 | 472 |
| c1_notime_dir | c1_notime_dir | ours | 21 | 0.65 | 67.63 | [62.5, 71.6] | 89.2 | 54.4 | 632 | 564 | 68 | 472 |
| c1_notime_dir_s2 | c1_notime_dir | ours | 18 | 0.66 | 64.66 | [59.4, 68.8] | 88.7 | 50.9 | 594 | 527 | 67 | 509 |
| c1_notime_dir_s3 | c1_notime_dir | ours | 24 | 0.61 | 66.94 | [61.9, 71.0] | 86.7 | 54.5 | 652 | 565 | 87 | 471 |
| c1_notime_deep | c1_notime_deep | ours | 13 | 0.40 | 66.40 | [61.2, 70.6] | 81.8 | 55.9 | 708 | 579 | 129 | 457 |
| r0 | r0 | ours | 19 | 0.72 | 68.38 | [63.3, 72.2] | 89.5 | 55.3 | 640 | 573 | 67 | 463 |
| r0_s2 | r0 | ours | 14 | 0.95 | 63.41 | [58.2, 67.4] | 86.4 | 50.1 | 601 | 519 | 82 | 517 |
| r0_s3 | r0 | ours | 22 | 0.78 | 65.96 | [61.0, 69.9] | 85.3 | 53.8 | 653 | 557 | 96 | 479 |
| r0_s4 | r0 | ours | 21 | 0.78 | 67.84 | [62.6, 72.0] | 86.8 | 55.7 | 665 | 577 | 88 | 459 |
| r0_s5 | r0 | ours | 24 | 0.72 | 66.37 | [61.1, 70.5] | 79.9 | 56.8 | 736 | 588 | 148 | 448 |
| c2 | c2 | ours | 16 | 0.75 | 65.95 | [60.9, 70.0] | 86.5 | 53.3 | 638 | 552 | 86 | 484 |
| wide | wide | ours | 15 | 0.92 | 65.35 | [60.2, 69.4] | 86.5 | 52.5 | 629 | 544 | 85 | 492 |
| dj | dj | ours | 18 | 0.78 | 65.30 | [60.4, 69.3] | 86.6 | 52.4 | 627 | 543 | 84 | 493 |
| notime | notime | ours | 26 | 0.73 | 65.17 | [60.1, 69.1] | 88.0 | 51.7 | 609 | 536 | 73 | 500 |
| wide_b2 | wide_b2 | ours | 18 | 0.97 | 64.92 | [59.7, 69.0] | 88.2 | 51.4 | 603 | 532 | 71 | 504 |
| nometa | nometa | ours | 25 | 0.62 | 54.31 | [48.8, 59.3] | 70.6 | 44.1 | 647 | 457 | 190 | 579 |
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | paper | 23 | 0.50 | 69.47 | [64.5, 73.4] | 84.3 | 59.1 | 726 | 612 | 114 | 424 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | paper | 20 | 0.50 | 69.98 | [65.1, 73.9] | 88.6 | 57.8 | 676 | 599 | 77 | 437 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | paper | 15 | 0.50 | 68.49 | [63.4, 72.4] | 85.9 | 56.9 | 687 | 590 | 97 | 446 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | paper | 23 | 0.50 | 68.58 | [63.6, 72.3] | 84.5 | 57.7 | 708 | 598 | 110 | 438 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | paper | 27 | 0.50 | 68.88 | [64.1, 72.8] | 84.8 | 58.0 | 709 | 601 | 108 | 435 |
| c1_notime_pair_win | c1_notime_pair_win | paper | 21 | 0.50 | 69.49 | [64.6, 73.3] | 87.3 | 57.7 | 685 | 598 | 87 | 438 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | paper | 21 | 0.50 | 67.13 | [61.9, 71.2] | 83.8 | 56.0 | 692 | 580 | 112 | 456 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | paper | 16 | 0.50 | 69.46 | [64.4, 73.4] | 87.6 | 57.5 | 680 | 596 | 84 | 440 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | paper | 22 | 0.50 | 67.66 | [62.6, 71.6] | 83.8 | 56.8 | 702 | 588 | 114 | 448 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | paper | 13 | 0.50 | 68.25 | [63.3, 72.2] | 85.6 | 56.8 | 687 | 588 | 99 | 448 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | paper | 23 | 0.50 | 68.73 | [63.6, 72.7] | 86.9 | 56.9 | 678 | 589 | 89 | 447 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | paper | 17 | 0.50 | 68.96 | [64.1, 72.9] | 86.9 | 57.1 | 681 | 592 | 89 | 444 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | paper | 20 | 0.50 | 68.21 | [63.1, 72.2] | 85.0 | 56.9 | 694 | 590 | 104 | 446 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | paper | 25 | 0.50 | 67.56 | [62.3, 71.7] | 85.9 | 55.7 | 672 | 577 | 95 | 459 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | paper | 20 | 0.50 | 69.21 | [63.9, 73.2] | 90.6 | 56.0 | 640 | 580 | 60 | 456 |
| c1_notime_win | c1_notime_win | paper | 18 | 0.50 | 67.61 | [62.6, 71.5] | 86.5 | 55.5 | 665 | 575 | 90 | 461 |
| c1_notime_pair | c1_notime_pair | paper | 9 | 0.50 | 68.00 | [62.9, 71.9] | 91.1 | 54.2 | 617 | 562 | 55 | 474 |
| c1_notime_pair_s2 | c1_notime_pair | paper | 20 | 0.50 | 67.42 | [62.5, 71.4] | 82.0 | 57.2 | 723 | 593 | 130 | 443 |
| c1_notime_pair_s3 | c1_notime_pair | paper | 15 | 0.50 | 68.59 | [63.4, 72.6] | 91.1 | 55.0 | 626 | 570 | 56 | 466 |
| c1_notime_pair_s4 | c1_notime_pair | paper | 22 | 0.50 | 68.65 | [63.4, 72.6] | 86.9 | 56.8 | 677 | 588 | 89 | 448 |
| c1_notime_pair_s5 | c1_notime_pair | paper | 11 | 0.50 | 67.76 | [62.8, 71.8] | 85.6 | 56.1 | 679 | 581 | 98 | 455 |
| c1_notime_3c | c1_notime_3c | paper | 22 | 0.50 | 68.29 | [63.2, 72.1] | 88.5 | 55.6 | 651 | 576 | 75 | 460 |
| c1_notime_c2v2 | c1_notime_c2v2 | paper | 16 | 0.50 | 69.08 | [64.1, 73.1] | 89.9 | 56.1 | 646 | 581 | 65 | 455 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | paper | 21 | 0.50 | 68.03 | [62.8, 72.3] | 86.5 | 56.1 | 672 | 581 | 91 | 455 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | paper | 19 | 0.50 | 68.00 | [62.8, 72.0] | 87.0 | 55.8 | 664 | 578 | 86 | 458 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | paper | 23 | 0.50 | 67.79 | [62.5, 71.8] | 85.5 | 56.2 | 681 | 582 | 99 | 454 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | paper | 22 | 0.50 | 68.14 | [63.0, 72.2] | 89.0 | 55.2 | 643 | 572 | 71 | 464 |
| c1 | c1 | paper | 24 | 0.50 | 67.71 | [62.6, 71.8] | 84.5 | 56.5 | 692 | 585 | 107 | 451 |
| c1_s2 | c1 | paper | 10 | 0.50 | 66.07 | [60.5, 70.3] | 79.2 | 56.7 | 741 | 587 | 154 | 449 |
| c1_notime_c2 | c1_notime_c2 | paper | 15 | 0.50 | 68.13 | [63.0, 72.2] | 88.4 | 55.4 | 649 | 574 | 75 | 462 |
| c1_notime_noego | c1_notime_noego | paper | 18 | 0.50 | 67.34 | [61.9, 71.5] | 88.0 | 54.5 | 642 | 565 | 77 | 471 |
| deep | deep | paper | 15 | 0.50 | 65.41 | [60.1, 69.6] | 77.2 | 56.8 | 762 | 588 | 174 | 448 |
| c1_notime_dj | c1_notime_dj | paper | 19 | 0.50 | 67.18 | [61.9, 71.2] | 87.0 | 54.7 | 652 | 567 | 85 | 469 |
| c1_notime_dj_s2 | c1_notime_dj | paper | 19 | 0.50 | 67.23 | [62.3, 71.3] | 89.2 | 54.0 | 627 | 559 | 68 | 477 |
| c1_notime_dj_s3 | c1_notime_dj | paper | 19 | 0.50 | 67.86 | [62.7, 71.8] | 93.7 | 53.2 | 588 | 551 | 37 | 485 |
| c1_notime_lr3 | c1_notime_lr3 | paper | 20 | 0.50 | 66.86 | [61.6, 71.0] | 81.9 | 56.5 | 714 | 585 | 129 | 451 |
| c1_notime_b2 | c1_notime_b2 | paper | 21 | 0.50 | 66.86 | [61.6, 70.9] | 81.1 | 56.9 | 726 | 589 | 137 | 447 |
| c1_notime | c1_notime | paper | 17 | 0.50 | 67.19 | [62.1, 71.1] | 90.7 | 53.4 | 610 | 553 | 57 | 483 |
| c1_notime_s2 | c1_notime | paper | 19 | 0.50 | 66.47 | [61.2, 70.7] | 86.5 | 54.0 | 646 | 559 | 87 | 477 |
| c1_notime_s3 | c1_notime | paper | 16 | 0.50 | 67.02 | [61.8, 71.3] | 87.7 | 54.2 | 641 | 562 | 79 | 474 |
| c1_notime_s4 | c1_notime | paper | 12 | 0.50 | 67.67 | [62.5, 71.6] | 84.2 | 56.6 | 696 | 586 | 110 | 450 |
| c1_notime_s5 | c1_notime | paper | 17 | 0.50 | 66.89 | [61.8, 71.1] | 81.8 | 56.6 | 716 | 586 | 130 | 450 |
| c1_notime_deep_lite | c1_notime_deep_lite | paper | 23 | 0.50 | 67.09 | [61.9, 71.0] | 84.4 | 55.7 | 684 | 577 | 107 | 459 |
| c1_notime_cal | c1_notime_cal | paper | 19 | 0.50 | 66.94 | [61.6, 70.9] | 86.9 | 54.4 | 649 | 564 | 85 | 472 |
| c1_notime_cal_s2 | c1_notime_cal | paper | 21 | 0.50 | 66.63 | [61.5, 70.8] | 89.2 | 53.2 | 618 | 551 | 67 | 485 |
| b2 | b2 | paper | 10 | 0.50 | 64.10 | [58.5, 68.3] | 81.1 | 53.0 | 677 | 549 | 128 | 487 |
| b2_shared | b2 | paper | 21 | 0.50 | 65.88 | [60.6, 69.9] | 78.3 | 56.9 | 752 | 589 | 163 | 447 |
| c1_notime_dir | c1_notime_dir | paper | 25 | 0.50 | 67.09 | [62.1, 71.2] | 84.8 | 55.5 | 678 | 575 | 103 | 461 |
| c1_notime_dir_s2 | c1_notime_dir | paper | 18 | 0.50 | 64.14 | [58.9, 68.3] | 85.1 | 51.4 | 626 | 533 | 93 | 503 |
| c1_notime_dir_s3 | c1_notime_dir | paper | 20 | 0.50 | 66.34 | [61.3, 70.3] | 89.2 | 52.8 | 613 | 547 | 66 | 489 |
| c1_notime_deep | c1_notime_deep | paper | 19 | 0.50 | 65.89 | [60.7, 70.0] | 83.0 | 54.6 | 682 | 566 | 116 | 470 |
| r0 | r0 | paper | 19 | 0.50 | 66.89 | [61.6, 70.9] | 78.8 | 58.1 | 764 | 602 | 162 | 434 |
| r0_s2 | r0 | paper | 9 | 0.50 | 62.12 | [56.8, 66.2] | 77.5 | 51.8 | 693 | 537 | 156 | 499 |
| r0_s3 | r0 | paper | 13 | 0.50 | 62.27 | [57.0, 66.3] | 74.7 | 53.4 | 740 | 553 | 187 | 483 |
| r0_s4 | r0 | paper | 15 | 0.50 | 63.57 | [58.1, 67.8] | 69.1 | 58.9 | 883 | 610 | 273 | 426 |
| r0_s5 | r0 | paper | 22 | 0.50 | 63.71 | [58.3, 67.9] | 73.7 | 56.1 | 788 | 581 | 207 | 455 |
| c2 | c2 | paper | 16 | 0.50 | 63.41 | [58.2, 67.6] | 71.4 | 57.0 | 828 | 591 | 237 | 445 |
| wide | wide | paper | 8 | 0.50 | 64.43 | [59.2, 68.7] | 82.4 | 52.9 | 665 | 548 | 117 | 488 |
| dj | dj | paper | 8 | 0.50 | 61.65 | [56.3, 65.9] | 80.9 | 49.8 | 638 | 516 | 122 | 520 |
| notime | notime | paper | 20 | 0.50 | 64.36 | [59.5, 68.4] | 84.4 | 52.0 | 639 | 539 | 100 | 497 |
| wide_b2 | wide_b2 | paper | 10 | 0.50 | 60.10 | [54.8, 64.4] | 85.8 | 46.2 | 558 | 479 | 79 | 557 |
| nometa | nometa | paper | 21 | 0.50 | 52.96 | [47.4, 58.1] | 68.3 | 43.2 | 656 | 448 | 208 | 588 |

**val: threshold-free** (AP = average precision; R@P80 = best recall with precision ≥ 80%; best F1 = at the threshold best on this split, an upper bound on test)

| run | variant | AP (ours epoch) | 95% CI | AP (paper epoch) | ROC-AUC | R@P80 | P@R70 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | 66.2 | [60.4, 70.9] | 66.4 | 0.9890 | 60.0 | 31.5 | 70.2 | 0.76 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | 66.4 | [61.3, 71.0] | 66.7 | 0.9874 | 58.5 | 29.1 | 70.9 | 0.64 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | 65.8 | [60.0, 70.5] | 64.9 | 0.9867 | 58.9 | 32.4 | 69.5 | 0.65 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | 66.2 | [60.6, 71.1] | 64.5 | 0.9883 | 59.0 | 32.4 | 69.7 | 0.87 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | 65.7 | [60.3, 70.4] | 65.0 | 0.9869 | 58.6 | 28.6 | 70.3 | 0.79 |
| c1_notime_pair_win | c1_notime_pair_win | 65.5 | [59.8, 70.2] | 65.7 | 0.9852 | 58.8 | 27.6 | 69.9 | 0.76 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | 63.8 | [58.3, 68.4] | 63.1 | 0.9846 | 57.4 | 27.1 | 69.2 | 0.84 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | 65.3 | [59.7, 69.9] | 64.2 | 0.9880 | 58.8 | 26.6 | 69.7 | 0.92 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | 64.9 | [59.5, 69.6] | 63.4 | 0.9855 | 58.9 | 25.7 | 69.4 | 0.95 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | 64.9 | [59.2, 69.6] | 64.1 | 0.9888 | 57.5 | 27.1 | 69.2 | 0.88 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | 63.3 | [57.4, 68.6] | 63.3 | 0.9894 | 58.0 | 28.1 | 69.3 | 0.70 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | 63.6 | [57.6, 68.7] | 63.6 | 0.9894 | 58.4 | 28.4 | 69.5 | 0.58 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | 64.6 | [58.8, 69.6] | 64.6 | 0.9892 | 57.6 | 29.7 | 68.8 | 0.81 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | 64.2 | [58.5, 69.5] | 62.7 | 0.9861 | 57.7 | 29.8 | 68.9 | 0.70 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | 65.1 | [59.4, 70.0] | 65.1 | 0.9885 | 58.2 | 28.0 | 69.4 | 0.52 |
| c1_notime_win | c1_notime_win | 63.7 | [58.0, 68.7] | 63.4 | 0.9878 | 57.5 | 26.0 | 68.8 | 0.75 |
| c1_notime_pair | c1_notime_pair | 64.1 | [58.3, 69.0] | 63.7 | 0.9886 | 57.0 | 28.7 | 68.4 | 0.63 |
| c1_notime_pair_s2 | c1_notime_pair | 63.5 | [57.7, 68.6] | 63.5 | 0.9884 | 57.5 | 26.4 | 68.6 | 0.66 |
| c1_notime_pair_s3 | c1_notime_pair | 64.9 | [59.2, 69.8] | 63.9 | 0.9886 | 57.4 | 27.3 | 68.8 | 0.73 |
| c1_notime_pair_s4 | c1_notime_pair | 62.8 | [56.7, 67.8] | 62.8 | 0.9889 | 57.3 | 26.4 | 69.1 | 0.54 |
| c1_notime_pair_s5 | c1_notime_pair | 63.5 | [57.8, 68.4] | 61.7 | 0.9872 | 58.0 | 22.8 | 68.8 | 0.78 |
| c1_notime_3c | c1_notime_3c | 64.0 | [58.4, 69.2] | 64.1 | 0.9861 | 57.0 | 24.7 | 68.7 | 0.81 |
| c1_notime_c2v2 | c1_notime_c2v2 | 65.0 | [59.2, 70.1] | 65.0 | 0.9885 | 57.8 | 31.3 | 69.2 | 0.49 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | 65.4 | [59.7, 70.5] | 64.7 | 0.9897 | 57.5 | 28.8 | 68.4 | 0.94 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | 65.5 | [60.2, 70.3] | 64.6 | 0.9878 | 57.3 | 30.6 | 68.7 | 0.63 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | 64.9 | [59.2, 69.9] | 65.2 | 0.9891 | 57.9 | 29.5 | 68.0 | 0.72 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | 65.4 | [59.9, 70.2] | 64.8 | 0.9874 | 57.6 | 25.7 | 68.7 | 0.75 |
| c1 | c1 | 64.0 | [58.4, 68.8] | 64.7 | 0.9841 | 56.9 | 26.1 | 68.7 | 0.80 |
| c1_s2 | c1 | 64.0 | [58.1, 69.0] | 64.0 | 0.9893 | 56.4 | 26.8 | 68.0 | 0.91 |
| c1_notime_c2 | c1_notime_c2 | 64.1 | [58.7, 69.0] | 64.9 | 0.9881 | 57.3 | 28.0 | 68.3 | 0.54 |
| c1_notime_noego | c1_notime_noego | 63.7 | [57.7, 68.6] | 63.7 | 0.9870 | 56.0 | 25.5 | 68.0 | 0.70 |
| deep | deep | 64.3 | [58.6, 69.4] | 64.2 | 0.9873 | 56.9 | 28.4 | 67.9 | 0.79 |
| c1_notime_dj | c1_notime_dj | 64.0 | [58.1, 68.9] | 64.0 | 0.9883 | 56.1 | 25.4 | 67.8 | 0.69 |
| c1_notime_dj_s2 | c1_notime_dj | 63.2 | [57.7, 68.1] | 63.2 | 0.9885 | 54.7 | 23.2 | 67.6 | 0.69 |
| c1_notime_dj_s3 | c1_notime_dj | 63.9 | [58.5, 68.7] | 63.9 | 0.9874 | 55.9 | 25.6 | 68.1 | 0.42 |
| c1_notime_lr3 | c1_notime_lr3 | 63.3 | [57.8, 68.5] | 63.1 | 0.9843 | 56.5 | 27.4 | 67.8 | 0.67 |
| c1_notime_b2 | c1_notime_b2 | 64.7 | [58.8, 69.4] | 63.2 | 0.9885 | 56.8 | 28.2 | 67.8 | 0.81 |
| c1_notime | c1_notime | 64.5 | [58.8, 69.2] | 63.1 | 0.9892 | 56.6 | 27.4 | 68.2 | 0.57 |
| c1_notime_s2 | c1_notime | 62.4 | [56.5, 67.5] | 62.4 | 0.9868 | 54.3 | 23.8 | 66.9 | 0.57 |
| c1_notime_s3 | c1_notime | 63.4 | [57.9, 68.4] | 62.6 | 0.9868 | 56.2 | 26.4 | 67.5 | 0.91 |
| c1_notime_s4 | c1_notime | 64.2 | [58.5, 69.1] | 63.6 | 0.9886 | 57.3 | 26.5 | 68.1 | 0.54 |
| c1_notime_s5 | c1_notime | 64.5 | [58.7, 69.3] | 64.5 | 0.9888 | 57.1 | 28.1 | 67.9 | 0.74 |
| c1_notime_deep_lite | c1_notime_deep_lite | 60.7 | [54.8, 66.1] | 60.3 | 0.9877 | 56.6 | 26.2 | 67.7 | 0.58 |
| c1_notime_cal | c1_notime_cal | 63.1 | [57.4, 68.2] | 63.2 | 0.9845 | 55.3 | 25.8 | 67.9 | 0.76 |
| c1_notime_cal_s2 | c1_notime_cal | 63.4 | [57.8, 68.5] | 61.9 | 0.9850 | 55.6 | 23.0 | 67.1 | 0.90 |
| b2 | b2 | 62.0 | [55.7, 67.4] | 59.9 | 0.9888 | 55.7 | 23.8 | 66.7 | 0.97 |
| c1_notime_dir | c1_notime_dir | 63.2 | [57.5, 68.2] | 62.9 | 0.9888 | 56.3 | 25.5 | 67.6 | 0.65 |
| c1_notime_dir_s2 | c1_notime_dir | 58.0 | [51.8, 63.4] | 58.0 | 0.9873 | 52.4 | 16.4 | 64.7 | 0.66 |
| c1_notime_dir_s3 | c1_notime_dir | 60.8 | [54.9, 66.0] | 61.7 | 0.9859 | 55.8 | 24.8 | 66.9 | 0.61 |
| c1_notime_deep | c1_notime_deep | 63.1 | [57.2, 68.3] | 62.9 | 0.9886 | 56.2 | 26.2 | 66.4 | 0.40 |
| r0 | r0 | 64.0 | [58.6, 69.1] | 64.0 | 0.9864 | 57.9 | 25.7 | 68.4 | 0.72 |
| r0_s2 | r0 | 60.1 | [54.1, 65.5] | 58.8 | 0.9880 | 51.9 | 21.0 | 63.4 | 0.95 |
| r0_s3 | r0 | 61.1 | [55.3, 66.4] | 59.1 | 0.9875 | 54.1 | 23.3 | 66.0 | 0.78 |
| r0_s4 | r0 | 63.1 | [57.4, 68.3] | 63.7 | 0.9874 | 56.7 | 24.8 | 67.8 | 0.78 |
| r0_s5 | r0 | 62.8 | [57.2, 67.9] | 61.6 | 0.9880 | 56.6 | 24.8 | 66.4 | 0.72 |
| c2 | c2 | 63.1 | [57.4, 68.4] | 63.1 | 0.9888 | 54.3 | 26.9 | 65.9 | 0.75 |
| wide | wide | 60.6 | [54.9, 65.7] | 59.5 | 0.9863 | 53.7 | 22.9 | 65.3 | 0.92 |
| dj | dj | 61.0 | [55.3, 66.0] | 57.6 | 0.9878 | 53.8 | 21.7 | 65.3 | 0.78 |
| notime | notime | 60.6 | [55.2, 65.3] | 60.6 | 0.9838 | 52.6 | 21.8 | 65.2 | 0.73 |
| wide_b2 | wide_b2 | 60.4 | [54.7, 65.6] | 57.0 | 0.9882 | 53.6 | 18.8 | 64.9 | 0.97 |
| nometa | nometa | 51.9 | [45.9, 57.8] | 52.0 | 0.9833 | 39.8 | 18.2 | 54.3 | 0.62 |

**test: thresholded**

| run | variant | protocol | epoch | thr | F1 | 95% CI | P | R | flagged | TP | FP | FN |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | ours | 17 | 0.76 | 79.46 | [75.8, 82.4] | 90.5 | 70.8 | 1,261 | 1,141 | 120 | 470 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | ours | 19 | 0.64 | 78.53 | [74.9, 81.5] | 93.6 | 67.7 | 1,165 | 1,090 | 75 | 521 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | ours | 26 | 0.65 | 77.69 | [73.9, 80.7] | 92.2 | 67.1 | 1,172 | 1,081 | 91 | 530 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | ours | 19 | 0.87 | 78.02 | [74.6, 80.9] | 91.3 | 68.1 | 1,201 | 1,097 | 104 | 514 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | ours | 24 | 0.79 | 78.65 | [74.9, 81.6] | 93.7 | 67.8 | 1,166 | 1,092 | 74 | 519 |
| c1_notime_pair_win | c1_notime_pair_win | ours | 25 | 0.76 | 78.55 | [74.9, 81.5] | 92.0 | 68.5 | 1,200 | 1,104 | 96 | 507 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | ours | 26 | 0.84 | 79.45 | [75.7, 82.5] | 93.0 | 69.3 | 1,201 | 1,117 | 84 | 494 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | ours | 19 | 0.92 | 78.42 | [74.5, 81.6] | 92.8 | 67.9 | 1,179 | 1,094 | 85 | 517 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | ours | 24 | 0.95 | 78.08 | [74.1, 81.4] | 93.6 | 67.0 | 1,153 | 1,079 | 74 | 532 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | ours | 21 | 0.88 | 78.43 | [74.7, 81.5] | 91.3 | 68.7 | 1,212 | 1,107 | 105 | 504 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | ours | 22 | 0.70 | 69.62 | [65.6, 73.0] | 86.8 | 58.1 | 1,078 | 936 | 142 | 675 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | ours | 17 | 0.58 | 75.57 | [71.9, 78.7] | 92.8 | 63.7 | 1,107 | 1,027 | 80 | 584 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | ours | 20 | 0.81 | 72.99 | [69.4, 76.1] | 92.2 | 60.4 | 1,055 | 973 | 82 | 638 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | ours | 24 | 0.70 | 77.88 | [73.9, 80.9] | 86.9 | 70.6 | 1,309 | 1,137 | 172 | 474 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | ours | 20 | 0.52 | 79.72 | [75.5, 82.8] | 89.9 | 71.6 | 1,284 | 1,154 | 130 | 457 |
| c1_notime_win | c1_notime_win | ours | 24 | 0.75 | 76.70 | [73.2, 79.7] | 91.3 | 66.1 | 1,166 | 1,065 | 101 | 546 |
| c1_notime_pair | c1_notime_pair | ours | 19 | 0.63 | 77.79 | [73.8, 81.0] | 88.4 | 69.5 | 1,266 | 1,119 | 147 | 492 |
| c1_notime_pair_s2 | c1_notime_pair | ours | 20 | 0.66 | 78.07 | [73.9, 81.1] | 85.5 | 71.8 | 1,353 | 1,157 | 196 | 454 |
| c1_notime_pair_s3 | c1_notime_pair | ours | 19 | 0.73 | 76.92 | [73.1, 80.0] | 90.8 | 66.7 | 1,184 | 1,075 | 109 | 536 |
| c1_notime_pair_s4 | c1_notime_pair | ours | 22 | 0.54 | 76.75 | [72.5, 80.0] | 82.3 | 71.9 | 1,409 | 1,159 | 250 | 452 |
| c1_notime_pair_s5 | c1_notime_pair | ours | 21 | 0.78 | 76.71 | [73.0, 79.7] | 88.0 | 68.0 | 1,244 | 1,095 | 149 | 516 |
| c1_notime_3c | c1_notime_3c | ours | 30 | 0.81 | 76.11 | [72.4, 79.3] | 91.1 | 65.4 | 1,156 | 1,053 | 103 | 558 |
| c1_notime_c2v2 | c1_notime_c2v2 | ours | 16 | 0.49 | 76.78 | [73.0, 80.2] | 89.5 | 67.2 | 1,210 | 1,083 | 127 | 528 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | ours | 16 | 0.94 | 77.13 | [73.4, 80.1] | 87.0 | 69.3 | 1,283 | 1,116 | 167 | 495 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | ours | 22 | 0.63 | 76.79 | [72.9, 79.9] | 86.2 | 69.2 | 1,293 | 1,115 | 178 | 496 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | ours | 18 | 0.72 | 76.24 | [72.2, 79.4] | 85.1 | 69.0 | 1,306 | 1,112 | 194 | 499 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | ours | 25 | 0.75 | 76.25 | [72.8, 79.3] | 89.1 | 66.7 | 1,206 | 1,074 | 132 | 537 |
| c1 | c1 | ours | 30 | 0.80 | 70.03 | [65.9, 73.6] | 87.8 | 58.2 | 1,068 | 938 | 130 | 673 |
| c1_s2 | c1 | ours | 20 | 0.91 | 74.45 | [69.9, 77.9] | 77.7 | 71.4 | 1,481 | 1,151 | 330 | 460 |
| c1_notime_c2 | c1_notime_c2 | ours | 18 | 0.54 | 77.79 | [73.7, 81.0] | 86.8 | 70.5 | 1,307 | 1,135 | 172 | 476 |
| c1_notime_noego | c1_notime_noego | ours | 18 | 0.70 | 78.00 | [74.0, 81.2] | 90.8 | 68.3 | 1,212 | 1,101 | 111 | 510 |
| deep | deep | ours | 18 | 0.79 | 74.90 | [70.8, 78.3] | 78.9 | 71.3 | 1,457 | 1,149 | 308 | 462 |
| c1_notime_dj | c1_notime_dj | ours | 19 | 0.69 | 79.70 | [75.7, 82.8] | 92.4 | 70.1 | 1,222 | 1,129 | 93 | 482 |
| c1_notime_dj_s2 | c1_notime_dj | ours | 19 | 0.69 | 79.58 | [75.5, 82.6] | 91.9 | 70.1 | 1,229 | 1,130 | 99 | 481 |
| c1_notime_dj_s3 | c1_notime_dj | ours | 19 | 0.42 | 78.47 | [74.3, 81.5] | 88.3 | 70.6 | 1,287 | 1,137 | 150 | 474 |
| c1_notime_lr3 | c1_notime_lr3 | ours | 19 | 0.67 | 78.66 | [74.8, 81.8] | 88.8 | 70.6 | 1,280 | 1,137 | 143 | 474 |
| c1_notime_b2 | c1_notime_b2 | ours | 22 | 0.81 | 78.24 | [74.3, 81.3] | 89.3 | 69.6 | 1,257 | 1,122 | 135 | 489 |
| c1_notime | c1_notime | ours | 16 | 0.57 | 76.16 | [72.4, 79.2] | 89.6 | 66.2 | 1,191 | 1,067 | 124 | 544 |
| c1_notime_s2 | c1_notime | ours | 19 | 0.57 | 77.75 | [73.6, 81.1] | 86.4 | 70.7 | 1,319 | 1,139 | 180 | 472 |
| c1_notime_s3 | c1_notime | ours | 21 | 0.91 | 78.60 | [74.7, 81.7] | 91.6 | 68.8 | 1,211 | 1,109 | 102 | 502 |
| c1_notime_s4 | c1_notime | ours | 19 | 0.54 | 75.71 | [71.7, 79.1] | 84.9 | 68.3 | 1,295 | 1,100 | 195 | 511 |
| c1_notime_s5 | c1_notime | ours | 17 | 0.74 | 77.68 | [74.2, 80.6] | 89.3 | 68.7 | 1,239 | 1,107 | 132 | 504 |
| c1_notime_deep_lite | c1_notime_deep_lite | ours | 19 | 0.58 | 75.99 | [72.0, 78.9] | 86.5 | 67.8 | 1,263 | 1,092 | 171 | 519 |
| c1_notime_cal | c1_notime_cal | ours | 23 | 0.76 | 76.22 | [72.0, 79.6] | 88.1 | 67.2 | 1,228 | 1,082 | 146 | 529 |
| c1_notime_cal_s2 | c1_notime_cal | ours | 24 | 0.90 | 77.43 | [73.5, 80.4] | 93.2 | 66.2 | 1,145 | 1,067 | 78 | 544 |
| b2 | b2 | ours | 14 | 0.97 | 68.38 | [63.2, 72.4] | 63.9 | 73.6 | 1,855 | 1,185 | 670 | 426 |
| c1_notime_dir | c1_notime_dir | ours | 21 | 0.65 | 75.86 | [71.7, 79.2] | 84.3 | 69.0 | 1,318 | 1,111 | 207 | 500 |
| c1_notime_dir_s2 | c1_notime_dir | ours | 18 | 0.66 | 65.97 | [61.8, 69.6] | 88.0 | 52.8 | 966 | 850 | 116 | 761 |
| c1_notime_dir_s3 | c1_notime_dir | ours | 24 | 0.61 | 72.29 | [68.3, 75.6] | 83.4 | 63.8 | 1,233 | 1,028 | 205 | 583 |
| c1_notime_deep | c1_notime_deep | ours | 13 | 0.40 | 73.57 | [69.5, 76.9] | 82.2 | 66.6 | 1,306 | 1,073 | 233 | 538 |
| r0 | r0 | ours | 19 | 0.72 | 70.83 | [67.0, 74.0] | 79.7 | 63.7 | 1,289 | 1,027 | 262 | 584 |
| r0_s2 | r0 | ours | 14 | 0.95 | 68.89 | [64.2, 72.4] | 72.1 | 65.9 | 1,472 | 1,062 | 410 | 549 |
| r0_s3 | r0 | ours | 22 | 0.78 | 67.73 | [63.2, 71.2] | 71.2 | 64.6 | 1,463 | 1,041 | 422 | 570 |
| r0_s4 | r0 | ours | 21 | 0.78 | 71.42 | [66.8, 74.9] | 75.2 | 68.0 | 1,458 | 1,096 | 362 | 515 |
| r0_s5 | r0 | ours | 24 | 0.72 | 68.50 | [64.0, 72.3] | 66.6 | 70.5 | 1,706 | 1,136 | 570 | 475 |
| c2 | c2 | ours | 16 | 0.75 | 69.70 | [65.7, 73.3] | 75.6 | 64.7 | 1,379 | 1,042 | 337 | 569 |
| wide | wide | ours | 15 | 0.92 | 69.33 | [64.4, 73.1] | 68.6 | 70.1 | 1,646 | 1,129 | 517 | 482 |
| dj | dj | ours | 18 | 0.78 | 68.88 | [64.1, 72.8] | 67.0 | 70.9 | 1,705 | 1,142 | 563 | 469 |
| notime | notime | ours | 26 | 0.73 | 71.85 | [67.9, 75.2] | 85.5 | 61.9 | 1,167 | 998 | 169 | 613 |
| wide_b2 | wide_b2 | ours | 18 | 0.97 | 71.08 | [66.4, 74.6] | 75.2 | 67.3 | 1,442 | 1,085 | 357 | 526 |
| nometa | nometa | ours | 25 | 0.62 | 55.17 | [50.0, 59.6] | 63.0 | 49.0 | 1,253 | 790 | 463 | 821 |
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | paper | 23 | 0.50 | 78.51 | [74.8, 81.7] | 86.5 | 71.9 | 1,339 | 1,158 | 181 | 453 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | paper | 20 | 0.50 | 78.86 | [75.4, 81.8] | 93.7 | 68.1 | 1,171 | 1,097 | 74 | 514 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | paper | 15 | 0.50 | 76.95 | [72.9, 80.4] | 85.7 | 69.8 | 1,313 | 1,125 | 188 | 486 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | paper | 23 | 0.50 | 77.46 | [74.1, 80.3] | 88.3 | 69.0 | 1,260 | 1,112 | 148 | 499 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | paper | 27 | 0.50 | 78.10 | [74.6, 80.9] | 91.2 | 68.3 | 1,206 | 1,100 | 106 | 511 |
| c1_notime_pair_win | c1_notime_pair_win | paper | 21 | 0.50 | 79.75 | [75.6, 82.8] | 89.9 | 71.6 | 1,283 | 1,154 | 129 | 457 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | paper | 21 | 0.50 | 79.93 | [76.1, 82.9] | 89.9 | 71.9 | 1,289 | 1,159 | 130 | 452 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | paper | 16 | 0.50 | 79.37 | [75.5, 82.4] | 89.2 | 71.5 | 1,292 | 1,152 | 140 | 459 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | paper | 22 | 0.50 | 78.18 | [74.1, 81.2] | 87.1 | 70.9 | 1,313 | 1,143 | 170 | 468 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | paper | 13 | 0.50 | 78.13 | [74.1, 81.2] | 89.4 | 69.4 | 1,251 | 1,118 | 133 | 493 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | paper | 23 | 0.50 | 71.40 | [67.4, 74.7] | 88.4 | 59.9 | 1,092 | 965 | 127 | 646 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | paper | 17 | 0.50 | 76.55 | [72.8, 79.6] | 92.0 | 65.5 | 1,148 | 1,056 | 92 | 555 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | paper | 20 | 0.50 | 74.29 | [70.9, 77.3] | 88.6 | 63.9 | 1,162 | 1,030 | 132 | 581 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | paper | 25 | 0.50 | 76.63 | [72.5, 79.8] | 85.1 | 69.7 | 1,320 | 1,123 | 197 | 488 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | paper | 20 | 0.50 | 79.75 | [75.7, 82.8] | 89.4 | 72.0 | 1,298 | 1,160 | 138 | 451 |
| c1_notime_win | c1_notime_win | paper | 18 | 0.50 | 76.46 | [72.6, 79.7] | 90.8 | 66.0 | 1,172 | 1,064 | 108 | 547 |
| c1_notime_pair | c1_notime_pair | paper | 9 | 0.50 | 77.19 | [73.3, 80.3] | 88.8 | 68.3 | 1,239 | 1,100 | 139 | 511 |
| c1_notime_pair_s2 | c1_notime_pair | paper | 20 | 0.50 | 76.48 | [72.4, 79.6] | 79.5 | 73.7 | 1,493 | 1,187 | 306 | 424 |
| c1_notime_pair_s3 | c1_notime_pair | paper | 15 | 0.50 | 77.26 | [73.3, 80.4] | 88.9 | 68.3 | 1,239 | 1,101 | 138 | 510 |
| c1_notime_pair_s4 | c1_notime_pair | paper | 22 | 0.50 | 76.36 | [72.1, 79.7] | 80.8 | 72.4 | 1,443 | 1,166 | 277 | 445 |
| c1_notime_pair_s5 | c1_notime_pair | paper | 11 | 0.50 | 76.96 | [72.8, 80.2] | 84.0 | 71.0 | 1,362 | 1,144 | 218 | 467 |
| c1_notime_3c | c1_notime_3c | paper | 22 | 0.50 | 76.73 | [73.0, 79.9] | 89.4 | 67.2 | 1,212 | 1,083 | 129 | 528 |
| c1_notime_c2v2 | c1_notime_c2v2 | paper | 16 | 0.50 | 76.84 | [73.2, 80.2] | 89.7 | 67.2 | 1,208 | 1,083 | 125 | 528 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | paper | 21 | 0.50 | 76.33 | [72.1, 79.5] | 86.7 | 68.2 | 1,266 | 1,098 | 168 | 513 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | paper | 19 | 0.50 | 78.19 | [74.6, 81.1] | 88.9 | 69.8 | 1,264 | 1,124 | 140 | 487 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | paper | 23 | 0.50 | 76.58 | [72.5, 79.7] | 85.4 | 69.4 | 1,309 | 1,118 | 191 | 493 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | paper | 22 | 0.50 | 76.13 | [72.4, 79.3] | 88.6 | 66.7 | 1,213 | 1,075 | 138 | 536 |
| c1 | c1 | paper | 24 | 0.50 | 71.74 | [67.6, 75.3] | 81.4 | 64.1 | 1,269 | 1,033 | 236 | 578 |
| c1_s2 | c1 | paper | 10 | 0.50 | 68.52 | [63.6, 72.4] | 63.0 | 75.1 | 1,921 | 1,210 | 711 | 401 |
| c1_notime_c2 | c1_notime_c2 | paper | 15 | 0.50 | 77.74 | [74.0, 80.9] | 88.1 | 69.6 | 1,273 | 1,121 | 152 | 490 |
| c1_notime_noego | c1_notime_noego | paper | 18 | 0.50 | 77.99 | [73.7, 81.3] | 87.4 | 70.4 | 1,297 | 1,134 | 163 | 477 |
| deep | deep | paper | 15 | 0.50 | 71.49 | [66.9, 75.4] | 70.6 | 72.4 | 1,654 | 1,167 | 487 | 444 |
| c1_notime_dj | c1_notime_dj | paper | 19 | 0.50 | 78.69 | [74.7, 81.6] | 87.1 | 71.8 | 1,327 | 1,156 | 171 | 455 |
| c1_notime_dj_s2 | c1_notime_dj | paper | 19 | 0.50 | 78.96 | [75.0, 82.1] | 88.3 | 71.4 | 1,302 | 1,150 | 152 | 461 |
| c1_notime_dj_s3 | c1_notime_dj | paper | 19 | 0.50 | 79.00 | [74.8, 82.0] | 90.9 | 69.8 | 1,237 | 1,125 | 112 | 486 |
| c1_notime_lr3 | c1_notime_lr3 | paper | 20 | 0.50 | 75.95 | [71.8, 79.2] | 80.4 | 71.9 | 1,441 | 1,159 | 282 | 452 |
| c1_notime_b2 | c1_notime_b2 | paper | 21 | 0.50 | 75.91 | [71.9, 79.0] | 82.9 | 70.0 | 1,361 | 1,128 | 233 | 483 |
| c1_notime | c1_notime | paper | 17 | 0.50 | 76.93 | [73.2, 79.9] | 89.8 | 67.3 | 1,207 | 1,084 | 123 | 527 |
| c1_notime_s2 | c1_notime | paper | 19 | 0.50 | 77.04 | [72.8, 80.5] | 83.2 | 71.8 | 1,390 | 1,156 | 234 | 455 |
| c1_notime_s3 | c1_notime | paper | 16 | 0.50 | 77.77 | [73.7, 80.8] | 87.1 | 70.3 | 1,300 | 1,132 | 168 | 479 |
| c1_notime_s4 | c1_notime | paper | 12 | 0.50 | 76.54 | [72.5, 79.7] | 84.8 | 69.8 | 1,326 | 1,124 | 202 | 487 |
| c1_notime_s5 | c1_notime | paper | 17 | 0.50 | 76.70 | [72.9, 79.7] | 83.0 | 71.3 | 1,385 | 1,149 | 236 | 462 |
| c1_notime_deep_lite | c1_notime_deep_lite | paper | 23 | 0.50 | 75.38 | [71.5, 78.4] | 83.6 | 68.6 | 1,321 | 1,105 | 216 | 506 |
| c1_notime_cal | c1_notime_cal | paper | 19 | 0.50 | 75.43 | [71.0, 78.5] | 84.6 | 68.0 | 1,295 | 1,096 | 199 | 515 |
| c1_notime_cal_s2 | c1_notime_cal | paper | 21 | 0.50 | 77.06 | [73.1, 80.1] | 90.0 | 67.3 | 1,205 | 1,085 | 120 | 526 |
| b2 | b2 | paper | 10 | 0.50 | 64.69 | [59.5, 68.6] | 60.3 | 69.8 | 1,867 | 1,125 | 742 | 486 |
| b2_shared | b2 | paper | 21 | 0.50 | 67.41 | [62.8, 71.1] | 65.9 | 69.0 | 1,688 | 1,112 | 576 | 499 |
| c1_notime_dir | c1_notime_dir | paper | 25 | 0.50 | 75.28 | [71.1, 78.8] | 81.6 | 69.8 | 1,378 | 1,125 | 253 | 486 |
| c1_notime_dir_s2 | c1_notime_dir | paper | 18 | 0.50 | 66.22 | [62.3, 69.8] | 83.1 | 55.1 | 1,068 | 887 | 181 | 724 |
| c1_notime_dir_s3 | c1_notime_dir | paper | 20 | 0.50 | 71.92 | [68.3, 75.1] | 87.2 | 61.2 | 1,131 | 986 | 145 | 625 |
| c1_notime_deep | c1_notime_deep | paper | 19 | 0.50 | 73.96 | [70.0, 77.1] | 84.2 | 65.9 | 1,261 | 1,062 | 199 | 549 |
| r0 | r0 | paper | 19 | 0.50 | 67.38 | [63.1, 70.7] | 67.9 | 66.9 | 1,586 | 1,077 | 509 | 534 |
| r0_s2 | r0 | paper | 9 | 0.50 | 64.60 | [59.7, 68.4] | 60.1 | 69.8 | 1,869 | 1,124 | 745 | 487 |
| r0_s3 | r0 | paper | 13 | 0.50 | 64.96 | [60.1, 68.5] | 62.3 | 67.8 | 1,754 | 1,093 | 661 | 518 |
| r0_s4 | r0 | paper | 15 | 0.50 | 63.78 | [58.7, 67.7] | 55.0 | 75.8 | 2,218 | 1,221 | 997 | 390 |
| r0_s5 | r0 | paper | 22 | 0.50 | 66.73 | [62.5, 70.2] | 67.0 | 66.4 | 1,596 | 1,070 | 526 | 541 |
| c2 | c2 | paper | 16 | 0.50 | 63.95 | [59.4, 67.8] | 59.9 | 68.6 | 1,845 | 1,105 | 740 | 506 |
| wide | wide | paper | 8 | 0.50 | 68.33 | [63.5, 72.0] | 68.8 | 67.8 | 1,588 | 1,093 | 495 | 518 |
| dj | dj | paper | 8 | 0.50 | 67.14 | [61.9, 71.0] | 69.4 | 65.1 | 1,511 | 1,048 | 463 | 563 |
| notime | notime | paper | 20 | 0.50 | 72.75 | [68.5, 76.0] | 82.9 | 64.8 | 1,259 | 1,044 | 215 | 567 |
| wide_b2 | wide_b2 | paper | 10 | 0.50 | 63.00 | [57.6, 67.2] | 60.8 | 65.4 | 1,732 | 1,053 | 679 | 558 |
| nometa | nometa | paper | 21 | 0.50 | 55.04 | [50.0, 59.2] | 62.8 | 49.0 | 1,256 | 789 | 467 | 822 |

**test: threshold-free** (AP = average precision; R@P80 = best recall with precision ≥ 80%; best F1 = at the threshold best on this split, an upper bound on test)

| run | variant | AP (ours epoch) | 95% CI | AP (paper epoch) | ROC-AUC | R@P80 | P@R70 | best F1 | at thr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1_notime_pair_win_c2 | c1_notime_pair_win_c2 | 78.9 | [74.0, 82.5] | 78.9 | 0.9931 | 74.1 | 90.8 | 79.8 | 0.70 |
| c1_notime_pair_win_c2_s2 | c1_notime_pair_win_c2 | 78.3 | [73.8, 81.8] | 79.1 | 0.9919 | 70.3 | 82.8 | 78.7 | 0.66 |
| c1_notime_pair_win_c2_s3 | c1_notime_pair_win_c2 | 77.3 | [72.9, 80.8] | 77.6 | 0.9899 | 71.1 | 85.2 | 77.9 | 0.74 |
| c1_notime_pair_win_c2_s4 | c1_notime_pair_win_c2 | 77.9 | [73.8, 81.2] | 75.9 | 0.9919 | 71.8 | 87.9 | 78.3 | 0.81 |
| c1_notime_pair_win_c2_s5 | c1_notime_pair_win_c2 | 78.0 | [73.7, 81.3] | 76.5 | 0.9910 | 71.3 | 86.3 | 79.1 | 0.70 |
| c1_notime_pair_win | c1_notime_pair_win | 76.5 | [71.9, 79.8] | 79.2 | 0.9885 | 70.8 | 86.6 | 78.6 | 0.75 |
| c1_notime_pair_win_s2 | c1_notime_pair_win | 77.9 | [73.1, 81.4] | 78.0 | 0.9904 | 74.1 | 91.4 | 79.6 | 0.74 |
| c1_notime_pair_win_s3 | c1_notime_pair_win | 78.0 | [73.0, 81.6] | 77.5 | 0.9908 | 73.5 | 91.4 | 79.4 | 0.78 |
| c1_notime_pair_win_s4 | c1_notime_pair_win | 77.4 | [72.4, 81.2] | 77.5 | 0.9904 | 72.0 | 88.7 | 78.4 | 0.91 |
| c1_notime_pair_win_s5 | c1_notime_pair_win | 77.2 | [72.3, 80.9] | 77.6 | 0.9911 | 71.3 | 89.1 | 78.5 | 0.86 |
| c1_notime_pair_win_dir | c1_notime_pair_win_dir | 68.8 | [63.8, 72.7] | 68.1 | 0.9904 | 62.1 | 45.0 | 70.5 | 0.56 |
| c1_notime_pair_win_dir_s2 | c1_notime_pair_win_dir | 74.7 | [69.8, 78.4] | 74.7 | 0.9918 | 68.9 | 72.6 | 76.8 | 0.44 |
| c1_notime_pair_win_dir_s3 | c1_notime_pair_win_dir | 71.9 | [67.5, 75.3] | 71.9 | 0.9901 | 65.9 | 55.6 | 74.8 | 0.44 |
| c1_notime_pair_c2 | c1_notime_pair_c2 | 78.3 | [73.7, 81.9] | 76.6 | 0.9918 | 72.8 | 87.7 | 78.0 | 0.74 |
| c1_notime_pair_c2_s2 | c1_notime_pair_c2 | 80.1 | [75.7, 83.5] | 80.1 | 0.9937 | 73.6 | 93.1 | 80.2 | 0.66 |
| c1_notime_win | c1_notime_win | 76.2 | [71.5, 79.7] | 75.0 | 0.9903 | 71.9 | 87.5 | 77.9 | 0.54 |
| c1_notime_pair | c1_notime_pair | 77.5 | [72.9, 81.3] | 77.9 | 0.9915 | 71.5 | 86.6 | 78.0 | 0.66 |
| c1_notime_pair_s2 | c1_notime_pair | 77.9 | [73.3, 81.6] | 77.9 | 0.9915 | 73.3 | 90.8 | 79.1 | 0.84 |
| c1_notime_pair_s3 | c1_notime_pair | 76.2 | [71.9, 79.9] | 76.8 | 0.9902 | 69.7 | 78.3 | 77.0 | 0.75 |
| c1_notime_pair_s4 | c1_notime_pair | 77.1 | [71.9, 81.1] | 77.1 | 0.9918 | 72.6 | 87.2 | 77.7 | 0.74 |
| c1_notime_pair_s5 | c1_notime_pair | 75.0 | [70.5, 78.7] | 75.8 | 0.9902 | 70.1 | 81.2 | 76.9 | 0.80 |
| c1_notime_3c | c1_notime_3c | 74.5 | [70.0, 78.4] | 75.2 | 0.9880 | 68.7 | 66.7 | 76.5 | 0.68 |
| c1_notime_c2v2 | c1_notime_c2v2 | 77.5 | [73.1, 81.1] | 77.5 | 0.9921 | 70.6 | 82.5 | 77.0 | 0.42 |
| c1_notime_c2v2_s2 | c1_notime_c2v2 | 77.1 | [72.8, 80.5] | 75.9 | 0.9925 | 70.9 | 85.1 | 77.4 | 0.98 |
| c1_notime_c2v2_s3 | c1_notime_c2v2 | 77.5 | [72.9, 80.9] | 78.5 | 0.9913 | 70.9 | 83.6 | 76.9 | 0.66 |
| c1_notime_c2v2_s4 | c1_notime_c2v2 | 76.9 | [72.4, 80.5] | 77.7 | 0.9932 | 70.4 | 81.3 | 76.7 | 0.78 |
| c1_notime_c2v2_s5 | c1_notime_c2v2 | 77.0 | [72.5, 80.5] | 76.9 | 0.9912 | 70.5 | 82.2 | 76.3 | 0.76 |
| c1 | c1 | 68.2 | [63.8, 72.1] | 71.5 | 0.9809 | 61.8 | 43.2 | 70.5 | 0.69 |
| c1_s2 | c1 | 75.4 | [70.1, 79.5] | 76.6 | 0.9896 | 70.9 | 82.8 | 76.2 | 1.00 |
| c1_notime_c2 | c1_notime_c2 | 78.3 | [73.6, 82.0] | 78.0 | 0.9931 | 72.5 | 88.6 | 78.4 | 0.63 |
| c1_notime_noego | c1_notime_noego | 77.4 | [72.5, 81.2] | 77.4 | 0.9900 | 72.0 | 88.1 | 78.1 | 0.51 |
| deep | deep | 75.3 | [70.0, 79.2] | 76.7 | 0.9892 | 70.8 | 82.0 | 76.3 | 0.91 |
| c1_notime_dj | c1_notime_dj | 79.2 | [74.4, 82.7] | 79.2 | 0.9928 | 72.8 | 92.7 | 80.0 | 0.80 |
| c1_notime_dj_s2 | c1_notime_dj | 78.6 | [73.9, 82.2] | 78.6 | 0.9920 | 72.3 | 92.1 | 79.7 | 0.67 |
| c1_notime_dj_s3 | c1_notime_dj | 78.4 | [73.8, 81.9] | 78.4 | 0.9913 | 71.5 | 90.9 | 79.8 | 0.62 |
| c1_notime_lr3 | c1_notime_lr3 | 77.9 | [73.2, 81.6] | 77.7 | 0.9891 | 72.2 | 89.6 | 79.1 | 0.81 |
| c1_notime_b2 | c1_notime_b2 | 77.8 | [73.3, 81.5] | 75.9 | 0.9920 | 72.4 | 88.9 | 78.4 | 0.84 |
| c1_notime | c1_notime | 75.7 | [71.5, 79.0] | 77.0 | 0.9918 | 68.0 | 67.2 | 76.4 | 0.76 |
| c1_notime_s2 | c1_notime | 78.1 | [73.3, 81.8] | 78.1 | 0.9916 | 72.9 | 90.0 | 79.0 | 0.80 |
| c1_notime_s3 | c1_notime | 78.3 | [73.6, 82.0] | 78.0 | 0.9907 | 72.7 | 89.4 | 78.8 | 0.90 |
| c1_notime_s4 | c1_notime | 75.4 | [71.0, 79.2] | 76.9 | 0.9897 | 69.5 | 78.2 | 76.5 | 0.71 |
| c1_notime_s5 | c1_notime | 77.8 | [73.3, 81.3] | 77.8 | 0.9909 | 72.1 | 86.3 | 77.8 | 0.78 |
| c1_notime_deep_lite | c1_notime_deep_lite | 72.1 | [67.1, 76.3] | 72.1 | 0.9912 | 69.3 | 75.6 | 76.1 | 0.57 |
| c1_notime_cal | c1_notime_cal | 75.9 | [71.3, 79.6] | 76.4 | 0.9894 | 69.3 | 76.0 | 76.7 | 0.87 |
| c1_notime_cal_s2 | c1_notime_cal | 76.9 | [72.6, 80.4] | 75.7 | 0.9901 | 70.7 | 83.3 | 77.9 | 0.76 |
| b2 | b2 | 74.3 | [68.8, 78.5] | 70.3 | 0.9892 | 71.4 | 84.6 | 77.6 | 1.00 |
| c1_notime_dir | c1_notime_dir | 75.3 | [70.3, 79.2] | 74.8 | 0.9917 | 71.4 | 82.8 | 76.4 | 0.80 |
| c1_notime_dir_s2 | c1_notime_dir | 63.4 | [58.3, 67.5] | 63.4 | 0.9867 | 55.9 | 26.1 | 66.5 | 0.52 |
| c1_notime_dir_s3 | c1_notime_dir | 72.3 | [67.6, 76.4] | 72.2 | 0.9901 | 65.5 | 60.9 | 72.5 | 0.59 |
| c1_notime_deep | c1_notime_deep | 74.4 | [69.8, 78.2] | 74.3 | 0.9884 | 67.7 | 68.2 | 74.7 | 0.51 |
| r0 | r0 | 68.6 | [63.6, 72.6] | 68.6 | 0.9839 | 63.6 | 47.7 | 71.6 | 0.83 |
| r0_s2 | r0 | 70.2 | [65.1, 74.5] | 71.3 | 0.9895 | 63.3 | 55.5 | 70.9 | 0.97 |
| r0_s3 | r0 | 68.3 | [63.1, 72.6] | 68.1 | 0.9871 | 62.4 | 43.9 | 70.7 | 0.94 |
| r0_s4 | r0 | 72.3 | [66.8, 76.4] | 75.8 | 0.9895 | 66.2 | 67.7 | 73.7 | 0.95 |
| r0_s5 | r0 | 72.2 | [67.0, 76.2] | 68.8 | 0.9882 | 67.7 | 70.3 | 74.2 | 0.94 |
| c2 | c2 | 71.0 | [66.0, 74.9] | 71.0 | 0.9919 | 62.1 | 52.3 | 70.1 | 0.78 |
| wide | wide | 72.0 | [66.3, 76.2] | 70.8 | 0.9882 | 67.3 | 68.8 | 74.4 | 0.99 |
| dj | dj | 74.1 | [68.6, 78.0] | 68.2 | 0.9907 | 66.9 | 70.2 | 74.3 | 0.96 |
| notime | notime | 70.2 | [65.0, 74.1] | 72.5 | 0.9877 | 64.0 | 47.0 | 72.3 | 0.79 |
| wide_b2 | wide_b2 | 71.4 | [66.0, 75.4] | 65.6 | 0.9882 | 66.4 | 61.3 | 73.6 | 0.99 |
| nometa | nometa | 53.5 | [47.9, 58.5] | 54.0 | 0.9636 | 43.2 | 14.0 | 56.6 | 0.75 |
