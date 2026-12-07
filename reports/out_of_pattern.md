# Out-of-pattern illicit transactions

Generated 2026-12-06 18:53 by `analysis/out_of_pattern.py`. Out-of-pattern = illicit but in no laundering attempt of the patterns file. Sections 1–4 use the training split only; section 5 scores models fitted on train once on validation. Test is never loaded past the end of validation. Every feature uses only earlier rows (checked on a 1,636,805-row prefix) and no labels.

## 1. Training split

| group | txns |
|---|---:|
| licit | 3246391 |
| in-pattern | 1312 |
| out-of-pattern | 1218 |

## 2. Profiles (train): share of the group, or median [p10, p90]

| share of group | licit | in-pattern | out-of-pattern | out-of-pattern / licit |
|---|---:|---:|---:|---:|
| format = Reinvestment | 0.148 | 0.000 | 0.000 | 0.000 |
| format = Cheque | 0.345 | 0.000 | 0.168 | 0.488 |
| format = Credit Card | 0.243 | 0.000 | 0.101 | 0.415 |
| format = Cash | 0.091 | 0.000 | 0.053 | 0.577 |
| format = ACH | 0.111 | 1.000 | 0.650 | 5.840 |
| format = Wire | 0.032 | 0.000 | 0.000 | 0.000 |
| format = Bitcoin | 0.029 | 0.000 | 0.028 | 0.974 |
| cross_currency | 0.013 | 0.000 | 0.000 | 0.000 |
| same_bank | 0.189 | 0.024 | 0.011 | 0.057 |
| same_owner | 0.183 | 0.005 | 0.011 | 0.063 |
| self_transfer | 0.170 | 0.005 | 0.000 | 0.000 |
| same_country | 0.737 | 0.263 | 0.626 | 0.849 |
| round_100 | 0.000 | 0.000 | 0.001 | 6.003 |
| whole_units | 0.019 | 0.009 | 0.016 | 0.872 |
| s_new_account | 0.132 | 0.007 | 0.049 | 0.372 |
| r_new_account | 0.115 | 0.024 | 0.020 | 0.172 |
| pair_reverse_before | 0.001 | 0.074 | 0.030 | 58.113 |
| pair seen before | 0.711 | 0.139 | 0.322 | 0.453 |

| feature | licit | in-pattern | out-of-pattern |
|---|---:|---:|---:|
| log_amount | 7.32 [3.05, 12.04] | 9.39 [7.72, 12.59] | 8.01 [5.21, 11.61] |
| hour | 10.00 [0.00, 21.00] | 12.00 [4.00, 19.00] | 12.00 [1.00, 21.00] |
| s_age_h | 37.42 [0.00, 125.57] | 85.06 [22.78, 131.56] | 59.21 [5.59, 126.12] |
| r_age_h | 37.12 [0.00, 124.48] | 84.12 [21.56, 130.65] | 60.03 [6.72, 126.09] |
| s_prior_txns | 15.00 [0.00, 77.00] | 15.00 [4.00, 43.90] | 9.00 [2.00, 37416.70] |
| r_prior_txns | 9.00 [0.00, 29.00] | 12.00 [2.00, 35.00] | 8.00 [3.00, 21.00] |
| s_prior_counterparties | 5.00 [0.00, 14.00] | 4.00 [1.00, 12.00] | 3.00 [1.00, 9174.00] |
| r_prior_counterparties | 3.00 [0.00, 6.00] | 4.00 [1.00, 12.00] | 3.00 [1.00, 7.00] |
| s_gap_h | 0.25 [0.00, 15.33] | 0.00 [0.00, 12.67] | 6.35 [0.00, 73.91] |
| r_gap_h | 0.37 [0.03, 22.37] | 6.26 [0.20, 66.06] | 1.54 [0.02, 43.68] |
| s_txns_1d | 5.00 [0.00, 23.00] | 5.00 [1.00, 14.00] | 3.00 [0.00, 14024.70] |
| r_txns_1d | 3.00 [0.00, 9.00] | 3.00 [0.00, 10.00] | 3.00 [0.00, 8.30] |
| r_in_1d | 2.00 [0.00, 5.00] | 2.00 [0.00, 6.00] | 2.00 [0.00, 6.00] |
| s_in_1d | 1.00 [0.00, 5.00] | 2.00 [0.00, 6.00] | 0.00 [0.00, 9.00] |
| s_amount_over_in_1d | -1.82 [-7.40, 4.52] | -0.17 [-4.20, 0.02] | -1.07 [-6.40, 8.92] |
| pair_prior_txns | 2.00 [0.00, 10.00] | 0.00 [0.00, 1.00] | 0.00 [0.00, 5.30] |
| s_owner_log_accounts | 1.61 [0.69, 5.87] | 1.61 [0.69, 5.03] | 1.39 [0.69, 5.71] |
| r_owner_log_accounts | 1.10 [0.69, 4.83] | 1.61 [0.69, 4.38] | 2.08 [0.69, 7.79] |
| r_owner_log_banks | 1.10 [0.69, 4.37] | 1.61 [0.69, 4.19] | 2.08 [0.69, 6.14] |

## 3. Links to laundering patterns (train; uses labels, so descriptive only, never a feature)

| out-of-pattern illicit txns (unless stated) | share |
|---|---:|
| sender is in a pattern earlier | 0.003 |
| sender is in a pattern only later | 0.001 |
| sender is never in a pattern (train) | 0.996 |
| receiver is in a pattern earlier | 0.002 |
| receiver is in a pattern only later | 0.002 |
| receiver is never in a pattern (train) | 0.995 |
| out-of-pattern: sender received illicit money in the previous day | 0.002 |
| out-of-pattern: sender received illicit money at any earlier time | 0.006 |
| in-pattern: sender received illicit money in the previous day | 0.197 |
| in-pattern: sender received illicit money at any earlier time | 0.320 |
| licit (sample): sender received illicit money in the previous day | 0.001 |
| licit (sample): sender received illicit money at any earlier time | 0.002 |

## 4. Can local causal features find them? (validation, out-of-pattern illicit vs licit; in-pattern illicit left out)

Gradient-boosted trees fitted on train (licit subsampled to 10% and reweighted; rounds chosen on the last 15% of train), each scored once on validation. A random ranking has AP = prevalence = 0.00039. The GNN rows are our trained models (all illicit vs licit), scored on the same rows.

| model | illicit | txns | AP | ROC-AUC | P@100 | P@1000 | recall in top 0.1% | recall in top 1.0% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| trees: own attributes (200 rounds) | 379.0000 | 964867.0000 | 0.0044 | 0.8848 | 0.0000 | 0.0090 | 0.0237 | 0.1900 |
| trees: + account and pair history (575 rounds) | 379.0000 | 964867.0000 | 0.0232 | 0.9604 | 0.0300 | 0.0540 | 0.1372 | 0.4485 |
| trees: + owner metadata (350 rounds) | 379.0000 | 964867.0000 | 0.0319 | 0.9668 | 0.0300 | 0.0640 | 0.1636 | 0.5145 |
| GNN: r0 | 379.0000 | 964867.0000 | 0.0296 | 0.9676 | 0.0500 | 0.0610 | 0.1557 | 0.5541 |
| GNN: r0_s2 | 379.0000 | 964867.0000 | 0.0225 | 0.9694 | 0.0200 | 0.0310 | 0.0792 | 0.5805 |
| GNN: r0_s3 | 379.0000 | 964867.0000 | 0.0268 | 0.9693 | 0.0600 | 0.0430 | 0.1082 | 0.5831 |
| GNN: c1_notime | 379.0000 | 964867.0000 | 0.0331 | 0.9716 | 0.0300 | 0.0580 | 0.1530 | 0.5937 |
| GNN: c1_notime_s2 | 379.0000 | 964867.0000 | 0.0274 | 0.9676 | 0.0100 | 0.0600 | 0.1504 | 0.5752 |
| GNN: c1_notime_s3 | 379.0000 | 964867.0000 | 0.0278 | 0.9679 | 0.0500 | 0.0520 | 0.1293 | 0.5515 |

## 5. What the full tree model relies on (permutation importance on the last 15% of train)

| feature | AP drop when shuffled | sd |
|---|---:|---:|
| pair_prior_txns | 0.0700 | 0.0018 |
| format | 0.0602 | 0.0025 |
| s_owner_log_banks | 0.0396 | 0.0027 |
| r_owner_log_banks | 0.0391 | 0.0064 |
| s_log_in_total | 0.0132 | 0.0024 |
| hour | 0.0112 | 0.0020 |
| s_gap_h | 0.0093 | 0.0044 |
| pair_gap_h | 0.0090 | 0.0028 |
| r_prior_out | 0.0082 | 0.0020 |
| r_log_in_total | 0.0082 | 0.0008 |
| s_txns_1d | 0.0081 | 0.0007 |
| currency | 0.0066 | 0.0040 |
| r_prior_txns | 0.0063 | 0.0009 |
| r_gap_h | 0.0059 | 0.0009 |
| r_owner_log_accounts | 0.0057 | 0.0024 |
| s_entity_type | 0.0056 | 0.0001 |
| s_owner_log_accounts | 0.0052 | 0.0042 |
| r_txns_1d | 0.0050 | 0.0005 |
| s_log_out_total | 0.0049 | 0.0015 |
| log_amount | 0.0041 | 0.0023 |
