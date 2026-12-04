"""Metrics shared by train.py and analyze.py: F1 at a threshold, validation-tuned threshold, recall per laundering
pattern, and the cluster bootstrap of IMPROVEMENTS A2."""
import numpy as np, pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score, precision_recall_curve

# Egressy et al., AAAI 2024, Table 2: HI-Small minority-class F1, mean +- std over 5 seeds
PAPER = {"Multi-PNA+EU": (68.16, 2.65), "Multi-GIN": (57.15, 4.99)}


def scores(t, p):
    return dict(f1=f1_score(t, p, zero_division=0), prec=precision_score(t, p, zero_division=0), rec=recall_score(t, p, zero_division=0))


def best_threshold(labels, probs):          # threshold maximising F1 (call on validation data only)
    p, r, t = precision_recall_curve(labels, probs)
    f1 = 2 * p * r / np.clip(p + r, 1e-12, None)
    i = f1[:-1].argmax()                    # the last PR point has no threshold
    return float(t[i]), float(f1[i])


def pattern_recall(d, ids, pred):
    """Recall per laundering pattern over the illicit txns among `ids` (d: arrays from aml.data.load)."""
    code = d["pattern"][ids]
    pattern = np.where(code >= 0, d["pattern_names"][np.maximum(code, 0)], "(illicit, not in a pattern)")
    res = pd.DataFrame({"y": d["y"][ids], "pred": np.asarray(pred, bool), "pattern": pattern})
    return res[res.y == 1].groupby("pattern").agg(n=("pred", "size"), recall=("pred", "mean"))


def clusters(attempt):
    """Bootstrap groups: all legs of one laundering attempt form one group, every other txn is its own group."""
    c = np.asarray(attempt, np.int64).copy(); free = c < 0
    c[free] = c.max(initial=-1) + 1 + np.arange(free.sum())
    return c


def bootstrap_f1(y, preds, cluster, n=1000, seed=0):
    """Poisson cluster bootstrap of F1 for several predictions on the same txns. Every prediction is scored on the same
    weights in each resample, so differences between them are paired. y: bool array; preds: {name: bool array};
    returns {name: array of n F1 values}. Only txns that are illicit or flagged affect F1, so the rest are dropped first."""
    y = np.asarray(y, bool); keep = y.copy()
    for p in preds.values(): keep |= np.asarray(p, bool)
    out = {k: np.zeros(n) for k in preds}
    if not keep.any(): return out
    yk, ck = y[keep], np.unique(cluster[keep], return_inverse=True)[1].reshape(-1)
    pk = {k: np.asarray(p, bool)[keep] for k, p in preds.items()}
    rng = np.random.default_rng(seed)
    for i in range(n):
        w = rng.poisson(1.0, ck.max() + 1)[ck]
        for k, p in pk.items():
            tp, fp, fn = w[p & yk].sum(), w[p & ~yk].sum(), w[~p & yk].sum()
            out[k][i] = 2 * tp / max(2 * tp + fp + fn, 1)
    return out


def ci(a, level=95):
    lo = (100 - level) / 2; return np.percentile(a, [lo, 100 - lo])
