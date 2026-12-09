# Detecting money laundering with graph neural networks

Final project for Stanford CS224W (Machine Learning with Graphs). We classify every transaction in IBM's synthetic anti-money-laundering dataset (**HI-Small**: 5.08M transactions between 515K accounts over 18 days, 0.10% illicit) as laundering or not. Our best model reaches **77.98 ± 0.78 test F1** on the illicit class, against **68.16 ± 2.65** for Multi-PNA+EU, the strongest HI-Small model in Egressy et al. (AAAI 2024). Both numbers use the paper's evaluation protocol and are averaged over 5 seeds.

## Approach

Egressy et al. treat the data as a directed multigraph of accounts and classify its edges. We replace it with a **bipartite graph**, with one node per account and one node per transaction. A transaction node links to its sender and its receiver, so edge classification becomes node classification on transaction nodes. Message passing alternates transaction → account (PNA-style aggregation) and account → transaction. The model keeps Multi-GNN's adaptations: port numbers, message passing in both directions, ego flags, and a transaction state updated in every layer.

We build the final model as an **ablation ladder**: each rung adds one change to the rung above it, and each is trained with 5 seeds.

| variant | adds |
|---|---|
| Baseline | the bipartite model, with timestamp, log-amount, currency, payment format, ports and account-metadata flags as transaction features |
| + Recency | time since each account's previous activity; drops the absolute timestamp |
| + Pair history | the same sender–receiver pair's recent transactions |
| + Account windows | each account's activity in the last hour, day and week |
| + Owner nodes (final model) | one node per account owner, linked to the owner's accounts |

Every history feature uses earlier transactions only, and no feature uses labels.

## Results

The data are split in time by whole days, as in Egressy et al.: train days 0–5, validation days 6–7, test days 8–17. The table gives test F1 on the illicit class, mean ± sd over 5 seeds. Both protocols pick the epoch on validation only:
- **paper protocol:** the epoch with the best validation F1 at threshold 0.5, scored at 0.5;
- **ours:** the epoch with the best validation F1 at a threshold tuned on validation, scored at that threshold.

| variant | test F1, paper protocol | test F1, ours |
|---|---:|---:|
| Multi-PNA+EU (Egressy et al., as reported) | 68.16 ± 2.65 | |
| Baseline | 65.49 ± 1.51 | 69.47 ± 1.58 |
| + Recency | 77.00 ± 0.48 | 77.18 ± 1.20 |
| + Pair history | 76.85 ± 0.41 | 77.25 ± 0.63 |
| + Account windows | 79.07 ± 0.86 | 78.58 ± 0.51 |
| **+ Owner nodes (final model)** | **77.98 ± 0.78** | **78.47 ± 0.68** |

Recency features are the largest step (+11.5 F1 on the paper protocol), and account windows the second. Most of the gain is precision (72.9% → 92.3% on test, our protocol) at about the same recall. We chose the final model on validation, where owner nodes scored best; on test, *+ Account windows* is slightly ahead. The notebook has the full tables with precision, recall, AP and bootstrap intervals for every step, plus recall per laundering pattern and precision–recall curves.

## Repository layout

| path | contents |
|---|---|
| [`final_model_and_ablation.ipynb`](final_model_and_ablation.ipynb) | the project notebook: data, features, graph, model, training and evaluation of the ablation ladder |
| [`outputs/`](outputs/) | the 25 trained runs (5 variants × 5 seeds): config, checkpoints, saved validation and test predictions, per-epoch metrics |
| `data/` | the three HI-Small files, downloaded by the notebook on its first run (not tracked) |
| [`archive/`](archive/) | earlier notebooks, kept for reference (see below) |

The runs were trained on GPUs as Slurm jobs. The training script and job files are on the [`slurm-pipeline`](https://github.com/trentbellinger/CS224W-Final-Project/tree/slurm-pipeline) branch: `train.py`, `slurm/`, and the full run report in `reports/report.md`.

## Running the notebook

Requirements (versions we used): Python 3.11, PyTorch 2.1, PyTorch Geometric 2.6, numpy, pandas, scikit-learn, matplotlib, tqdm, Jupyter, and `kagglehub` for the data download. Neighbour sampling is much faster with [`pyg-lib`](https://pytorch-geometric.readthedocs.io/en/latest/install/installation.html) installed.

**Evaluate the saved runs (a CPU is enough).** The 25 runs in `outputs/` come with the repository (about 0.8 GB), so the notebook evaluates them without training:
1. Open `final_model_and_ablation.ipynb` and run all cells.
2. On the first run, the notebook downloads the three HI-Small files (about 510 MB) from [Kaggle](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml) into `data/`. No Kaggle account is needed.

This takes about 3 minutes and 8 GB of RAM on 16 CPUs, plus the download. The last section re-scores the final model from its checkpoint on a GPU, and is skipped without one.

**Retrain from scratch (a GPU is needed).** Set `OUT` in section 0 to an empty folder and run all cells. The notebook trains the 25 runs one after another, which takes about 75 GPU-hours. To train runs in parallel, use `train.py` on the `slurm-pipeline` branch, one command per run; section 5 of the notebook lists the flags. Retrained runs won't match ours bit for bit, because GPU scatter operations are not deterministic.

## Archive

Earlier stages of the project, not needed to reproduce the results:
- [`data_processing.ipynb`](archive/data_processing.ipynb) downloads the dataset and joins transactions, laundering patterns and account data into one `full_data.csv`.
- [`multignn_pyg.ipynb`](archive/multignn_pyg.ipynb) is a Multi-GIN baseline on the account multigraph, after Egressy et al., in a short reduced-budget run. It reads `full_data.csv`.
- [`multignn_bipartite_pyg_multiseed.ipynb`](archive/multignn_bipartite_pyg_multiseed.ipynb) is an earlier multi-seed version of the bipartite model, with account node features and direction-aware messages. It reads `../data` and writes to `../outputs`.

The first two set `data_path` to a local folder at the top; change it before running them.

## References

- B. Egressy et al. *Provably Powerful Graph Neural Networks for Directed Multigraphs.* AAAI 2024. Code: [IBM/Multi-GNN](https://github.com/IBM/Multi-GNN).
- E. Altman et al. *Realistic Synthetic Financial Transactions for Anti-Money Laundering Models.* NeurIPS 2023 Datasets and Benchmarks. Data: [IBM Transactions for Anti-Money Laundering](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml) on Kaggle.
