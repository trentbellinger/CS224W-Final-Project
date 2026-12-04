# Planned changes to the bipartite model

**Goal:** beat Egressy et al. (AAAI 2024) on IBM AML HI-Small. Their best model is **Multi-PNA+EU at 68.16 ± 2.65** minority-class F1 (Table 2).

**Base notebook:** `multignn_bipartite_pyg_nodeonly.ipynb`. It's simpler than `multignn_bipartite.ipynb` and already includes the account metadata (`META`). Everything below also applies to `multignn_bipartite.ipynb` unless marked otherwise.

## Where we are

| Model | Test F1 | Notes |
|---|---|---|
| Paper: Multi-PNA+EU | **68.16 ± 2.65** | 5 seeds, threshold 0.5, best-val epoch |
| Paper: Multi-GIN | 57.15 ± 4.99 | |
| `multignn_bipartite` | 57.0 ensemble / 63.5 best epoch / ~58.3 at threshold 0.5 | 1 seed, 30 epochs, VM |
| `multignn_bipartite_pyg_nodeonly` | 69.0 at threshold 0.93 / 48.8 at threshold 0.5 (epoch 4) | **Incomplete:** 4 of 30 epochs, Mac CPU, ~50 min/epoch |
| `multignn_pyg` (Multi-GIN port) | 41.4 | 5 epochs on CPU, neighbours [10, 5]; a smoke test, not a reproduction |

None of our numbers can be compared directly with the paper's yet (see section A). The node-only epoch-4 score looks promising, but it comes from one seed early in training, and it depends on a threshold of 0.93.

Per-pattern recall shows where `multignn_bipartite` falls short of the paper's Multi-PNA (Table 13). Part of the gap is because our threshold is stricter than argmax:

| Pattern | Paper Multi-PNA | `multignn_bipartite` |
|---|---|---|
| Scatter-Gather | 93.7 | 75.3 |
| Gather-Scatter | 92.7 | 60.9 |
| Fan-Out | 93.1 | 75.6 |

---

## A. Evaluation protocol (needed before claiming any win)

We don't reproduce the paper's models or run multiple seeds, because compute is limited. Instead, we compare against the paper's published numbers under the paper's own protocol, and we use bootstrap statistics for uncertainty.

### A1. Compare under the paper's protocol (no reproduction needed)
- **The paper's protocol:**
  - argmax (threshold 0.5)
  - test F1 at the epoch with the best validation F1
  - mean ± std over 5 seeds
  
  The 5-seed setup comes from appendix F.1. The threshold and epoch choice come from the official code, which `multignn_pyg` copies.
- **What to change in the notebook:** log **validation F1 at threshold 0.5** every epoch, next to the tuned-threshold numbers. Today the notebook prints test F1 at 0.5 but not validation F1 at 0.5, so this is a one-line logging change.
- **What to report:** test F1 at threshold 0.5, at the epoch with the best validation F1 at threshold 0.5. That's exactly how the paper scores, so the number lines up with Table 2 without rerunning their models.
- **Report our own protocol separately**, labelled as a protocol improvement: the validation-tuned threshold plus the snapshot ensemble. Both are legitimate, but they would help the paper's models too, so they can't be part of a like-for-like comparison.

### A2. One seed, with bootstrap statistics instead of extra seeds
- **Seed policy:** one fixed seed for every run, including the final model. Say in the report that the paper's numbers are 5-seed means and ours are single runs.
- **Bootstrap confidence intervals on the test set:**
  - Resample the test set about 1,000 times using the saved probabilities. This takes seconds.
  - Resample each laundering attempt as a whole group, because legs of the same attempt are correlated. Every other transaction is its own group.
  - This needs `read_patterns` to also return an attempt id, i.e. a counter that increments on each `BEGIN` line.
  - The interval covers uncertainty from the test sample, not from training randomness.

```python
def boot_f1(y, pred, cluster, n=1000, seed=0):    # y, pred: bool arrays over test txns; cluster: attempt id, or a unique id
    rng = np.random.default_rng(seed); c = np.unique(cluster, return_inverse=True)[1]
    f1s = []
    for _ in range(n):
        w = rng.poisson(1.0, c.max() + 1)[c]       # Poisson bootstrap: one random weight per cluster
        tp, fp, fn = (w * (pred & y)).sum(), (w * (pred & ~y)).sum(), (w * (~pred & y)).sum()
        f1s.append(2 * tp / max(2 * tp + fp + fn, 1))
    return np.percentile(f1s, [2.5, 97.5])
```

- **Paired comparisons for ablations:**
  - Score both models on the *same* bootstrap weights `w`, and take the interval of the **difference** in F1.
  - This is much tighter than comparing two single numbers, so one run per variant is enough to tell whether a change helped.
- **Read single runs with training randomness in mind:**
  - The spread of test F1 across the last epochs of a run is a rough proxy for seed variance (57–64 in the `multignn_bipartite` run).
  - So is the paper's own standard deviation (±2.65 for Multi-PNA+EU).
- **Rule of thumb for claims:**
  - Call it a win only if our threshold-0.5 score (A1) beats 68.16 by more than the paper's standard deviation, about 3 points.
  - Otherwise, report it as "comparable".

---

## B. Model fixes

### B1. Per-seed ego IDs (`disjoint=True`) — highest priority
- **The problem:**
  - `prep` sets the ego flag on *every* seed in the batch and its accounts. Each batch is one merged graph, so a seed can't tell its own flags from another seed's.
  - Training batches are 1,024 random seeds, while val/test batches are 2,048 *consecutive* txns, about 6 minutes of activity.
  - Laundering comes in bursts, so at evaluation time the seeds most affected are exactly the illicit ones.
- **Measured on HI-Small:** the share of seeds that share an account with another seed in the same batch.

| Batches | All seeds | Illicit seeds |
|---|---|---|
| Train (1024 random) | 9.5% | — |
| Val (2048 consecutive) | 37.7% | 62.1% |
| Test (2048 consecutive) | 35.6% | 76.5% |

- **The paper has the same issue.** Its official code (`AddEgoIds` in `IBM/Multi-GNN/train_util.py`) also flags every seed in the batch, and it uses batches of 8,192.
  - In their multigraph setup, 16.5% of train seeds and 19.9% of test seeds sit next to another seed's flagged account. For illicit test seeds it's **55.6%**.
  - The paper concluded that ego IDs add little on AML (56.85 → 57.15), even though they were decisive on its synthetic tasks. Our **hypothesis** is that the noisy, mismatched flags explain part of that.
- **The fix:** pass `disjoint=True` to `NeighborLoader` for all three loaders. Each seed then gets its own copy of its neighbourhood, so flags mean "this seed's own nodes". Evaluation can stay in time order.
  - `prep` should work unchanged: seeds still come first, and the flags and re-attached links refer to each seed's own copies.
  - The existing smoke test (exactly one link per seed per relation) should still pass.
- **Costs:** bigger batches, because shared nodes are duplicated, so measure memory and lower `batch_size` if needed. It needs `pyg-lib`. The model must be retrained.
- **A quick check before retraining:** evaluate an existing checkpoint with disjoint *evaluation* loaders only, still in time order, and compare val/test F1 with the current numbers.
- **Ablation for the report:** ego flags off / shared (the paper's way) / disjoint. This tests the hypothesis above directly.

### B2. Read out the seed's accounts as well
- **The problem:**
  - The head sees only `h_txn` of the seed.
  - In the bipartite graph, detecting a 3-cycle through ego flags (A → B → C → A, with the seed being A → B) needs **5** message-passing steps, but `L = 4`.
  - Multi-GNN's readout concatenates `[h_src, h_dst, h_edge]`. That's equivalent to one extra hop, so its 2-layer model can see this cycle and ours can't.
  - Because the head ignores accounts, the last layer's account update (the most expensive part of the model) currently goes unused.
- **The fix:** feed the head `[h_txn, h_sender, h_receiver]`. The edges this needs are already inside the 4 sampled hops.

```python
def seed_accounts(b, fw):        # local index of each seed's sender (fw=S2T) or receiver (fw=R2T)
    bs = b["txn"].batch_size; a, t = b[fw].edge_index; m = t < bs
    idx = torch.empty(bs, dtype=torch.long, device=a.device); idx[t[m]] = a[m]
    return idx

# Net.__init__:  self.head = nn.Sequential(Linear(3 * h, 50), ...)
# Net.forward:   z = torch.cat([x["txn"][:bs], x["account"][snd], x["account"][rcv]], -1); return self.head(z)
```

### B3. Look further out
- The paper itself says its cycle and bipartite recall are limited by using only 2 layers.
- Options:
  - `FAN = [25, 10, 10]`: 3 account-hops, 6 layers.
  - Larger fan-out, moving towards the paper's `[100, 100]`.
- Each step costs runtime and memory. Try this after B1 and B2.

### B4. Tune hyperparameters for this model
- `HP` currently borrows Multi-GNN's tuned GIN values.
- The paper ran a two-round random search for each model: 10–50 samples over layers, hidden size, learning rate, dropout and minority class weight.
- Do the same once B1–B2 are in place.

---

## C. Features

### C1. Recency features (time relative to each account)
- **Why:** absolute time (`USE_TIME`) puts every test transaction outside the training range. Recency features have the same distribution in training and test.
- **Add as txn features**, each as log seconds:
  - time since the **sender's** previous transaction (any role)
  - time since the **receiver's** previous transaction
  - time since the **sender last received** money. This measures pass-through speed, the signature of mule accounts in Fan-In → Fan-Out, Scatter-Gather and Stack patterns.
- **Compute only from earlier rows** of the time-sorted arrays, so no future information leaks. Use a sentinel value (plus a flag) when there is no previous event.
- **Compare:** `USE_TIME=True` vs `False`, each with and without recency features.
- "Time since the account's *first* transaction" was considered and rejected: the data window is only 10 days, so for most accounts it's roughly the absolute timestamp again.

### C2. Entity nodes
- **What:** add a third node type, `entity`, from `HI-Small_accounts.csv`, with `account –owned_by→ entity` and its reverse. Optionally give entities an entity-type feature.
- **Why:** `META` already flags whether a txn's two accounts share an owner. Entity nodes go further: across several hops, they let the model see money that leaves an owner and comes back to *another* account of the same owner.
- **Data:** 166K entities own 519K accounts, and 63K entities have accounts at more than one bank. Txns between two accounts of the same entity are 1.4% of all txns, with an illicit rate of 0.034% against 0.102% overall.
- **Realism caveat (mention in the report):** knowing who owns accounts at *other* banks assumes a regulator's or consortium's view.

### C3. Done: account metadata (`META`)
- **Already in the node-only notebook:** same bank, same entity, self-transfer, same country, cross-currency, and the sender's and receiver's entity types.
- **Still to do:** run the ablation `META=False` to measure how much it contributes.

---

## D. Small cleanups (optional)
- `Conv.forward` calls `self.delta.item()` on every forward pass, forcing a GPU → CPU sync 8 times per batch. Use a Python boolean instead.
- `Conv.forward` computes `red(m, "sum")` twice.
- The constant-zero account placeholder column does nothing, since the layer's bias covers it.

---

## Suggested order
1. **Add the A1 logging, then finish the node-only run on the GPU VM**, alongside a `META=False` run. These become our baselines.
2. **Quick check, no retraining:** evaluate the checkpoint with disjoint evaluation loaders (B1).
3. **Retrain with B1 + B2**, and run the ego-ID ablation: off / shared / disjoint. Compare each change with paired bootstrap intervals (A2).
4. **Add C1 and C2,** then try B3 and B4, again with paired comparisons.
5. **Final model:** one seed, reported under both protocols (A1) with bootstrap intervals (A2).
