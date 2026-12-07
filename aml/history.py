"""Causal history features of each transaction (wave 2 of round 5): every value of row i uses only rows before i (rows
are in time order, and within a minute the row order is causal) and no labels. Counts are over fixed windows (1 h,
1 day, 1 week) rather than since the start of the data, so they don't grow over time the way the absolute timestamp and
all-time counts do. The first week of data sees shorter histories (no earlier data), as for any rolling feature.

  window_features(src, dst, t, amt)  per sender and receiver: txns, incoming and outgoing txns in each window, the log
                                     amount received in the last day, and for the sender log(amount / amount received in
                                     the last day), a pass-through ratio
  pair_features(src, dst, t)         the same (sender, receiver) pair in the last day and week, time since the pair's
                                     previous txn, and txns in the reverse direction in the last week
check_causal() recomputes either on a prefix and asserts that no value changes (no feature looks at later rows).
"""
import numpy as np

HOUR, DAY, WEEK = 3600, 86400, 7 * 86400
WINDOWS = (("1h", HOUR), ("1d", DAY), ("1w", WEEK))


def _cs0(x):                                        # exact integer running sums (amounts in cents), so a prefix
    return np.r_[0, np.cumsum(x, dtype=np.int64)]   # and the full data give identical values


def window_features(src, dst, t, amt):
    """Returns (names, float32 array n x k); NaN where a ratio is undefined (no money received in the last day)."""
    n = len(src); rows = np.arange(n); t = np.asarray(t, np.int64); span = int(t.max()) + 1
    ev_acc, ev_row, ev_in = np.r_[src, dst].astype(np.int64), np.r_[rows, rows], np.r_[np.zeros(n, bool), np.ones(n, bool)]
    cents = np.round(np.asarray(amt, np.float64) * 100).astype(np.int64); ev_amt = np.r_[cents, cents]
    o = np.lexsort((ev_in, ev_row, ev_acc)); ev_acc, ev_row, ev_in, ev_amt = ev_acc[o], ev_row[o], ev_in[o], ev_amt[o]
    key_row, key_t = ev_acc * n + ev_row, ev_acc * span + t[ev_row]           # both sorted
    c_in, c_out, c_amt_in = _cs0(ev_in), _cs0(~ev_in), _cs0(ev_amt * ev_in)
    names, cols = [], []
    for side, acc in (("s", src), ("r", dst)):
        acc = np.asarray(acc, np.int64); pos = np.searchsorted(key_row, acc * n + rows, "left")   # events before row i
        for wn, w in WINDOWS:
            pw = np.searchsorted(key_t, acc * span + np.maximum(t - w, 0), "left")
            names += [f"{side}_txns_{wn}", f"{side}_in_{wn}", f"{side}_out_{wn}"]
            cols += [np.log1p(pos - pw), np.log1p(c_in[pos] - c_in[pw]), np.log1p(c_out[pos] - c_out[pw])]
            if wn == "1d":
                ia = c_amt_in[pos] - c_amt_in[pw]; names.append(f"{side}_log_in_amount_1d"); cols.append(np.log1p(ia / 100))
                if side == "s":
                    names.append("s_log_amount_over_in_1d")
                    cols.append(np.where(ia > 0, np.log(np.maximum(cents, 1) / np.maximum(ia, 1)), np.nan))
    return names, np.stack(cols, 1).astype(np.float32)


def pair_features(src, dst, t):
    """Returns (names, float32 array n x k); NaN for the gap of a pair's first txn."""
    n = len(src); rows = np.arange(n); t = np.asarray(t, np.int64); span = int(t.max()) + 1
    pair = np.asarray(src, np.int64) * (int(max(src.max(), dst.max())) + 1) + np.asarray(dst, np.int64)
    uniq, pid = np.unique(pair, return_inverse=True); pid = pid.reshape(-1)
    o = np.lexsort((rows, pid)); key_row, key_t = pid[o] * n + rows[o], pid[o] * span + t[o]     # events per pair, sorted
    pos = np.searchsorted(key_row, pid * n + rows, "left")                                      # this pair's earlier txns
    start = np.searchsorted(key_row, pid * n, "left")
    names, cols = [], []
    for wn, w in WINDOWS[1:]:
        pw = np.searchsorted(key_t, pid * span + np.maximum(t - w, 0), "left"); names.append(f"pair_txns_{wn}"); cols.append(np.log1p(pos - pw))
    prev = o[np.maximum(pos - 1, 0)]
    names.append("pair_log_gap_h"); cols.append(np.where(pos > start, np.log1p(np.maximum(t - t[prev], 0) / HOUR), np.nan))
    rev = np.asarray(dst, np.int64) * (int(max(src.max(), dst.max())) + 1) + np.asarray(src, np.int64)
    j = np.minimum(np.searchsorted(uniq, rev), len(uniq) - 1); has = (uniq[j] == rev) & (src != dst)
    rp = np.where(has, j, 0)
    rpos = np.searchsorted(key_row, rp * n + rows, "left"); rpw = np.searchsorted(key_t, rp * span + np.maximum(t - WEEK, 0), "left")
    names.append("reverse_txns_1w"); cols.append(np.where(has, np.log1p(rpos - rpw), 0.0))
    return names, np.stack(cols, 1).astype(np.float32)


def check_causal(fn, src, dst, t, *extra, k=None):
    """Recompute fn on the first k rows and assert the values for those rows are unchanged (fn uses no later rows)."""
    k = k or len(src) // 2 + 12345
    _, full = fn(src, dst, t, *extra); _, part = fn(src[:k], dst[:k], t[:k], *(e[:k] for e in extra))
    assert np.allclose(part, full[:k], equal_nan=True), f"{fn.__name__} uses later rows"
    return True
