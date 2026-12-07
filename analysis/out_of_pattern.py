#!/usr/bin/env python
"""Out-of-pattern illicit transactions (illicit, but in no laundering attempt of HI-Small_Patterns.txt): who they are,
and whether local, causal features can tell them apart from licit transactions. Writes reports/out_of_pattern.md.

Leakage rules this script follows:
  1. Test is never used: every per-transaction array is cut at the end of validation before anything else.
  2. Discovery (profiles, importances, every modelling choice) uses the training split only. Validation is used once,
     to score the detectability models fitted on train, next to the stored validation scores of our GNN runs.
  3. Labels and the pattern file define targets and groups only; they are never feature inputs. The label-derived
     statistics of section 3 are descriptive and computed within train.
  4. Every feature of row i uses only rows before i (rows are in time order; within a minute the order is causal), the
     row's own attributes, and static account metadata. check_causal() recomputes the features on a truncated prefix
     and asserts that no value changes, i.e. no feature looks at later rows.
  5. The detectability models have fixed hyperparameters; the number of boosting rounds is chosen on the last 15% of
     train (by time), never on validation. Licit rows are subsampled in the fitting part only, with weights that
     restore the class prior.

  python analysis/out_of_pattern.py            # run from the repository root, on a compute node (~10 min)
"""
import argparse, os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aml import data as D
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score

HOUR, DAY, WEEK = 3600, 86400, 7 * 86400
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)


# ---------------------------------------------------------------- data (rule 1: test rows dropped first)
def load(data_dir, cache):
    d = D.load(data_dir, "HI-Small", None, cache); N, n = len(d["y"]), d["n_trval"]
    a = {k: v[:n] for k, v in d.items() if isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == N}
    a.update(n_tr=d["n_tr"], n=n, n_acc=d["n_acc"], pattern_names=d["pattern_names"])
    raw = pd.read_csv(os.path.join(data_dir, "HI-Small_Trans.csv"), header=0, names=D.COLS, usecols=[0, 1, 2, 3, 4, 5, 9],
                      dtype=dict(from_bank=np.int64, to_bank=np.int64, from_account=str, to_account=str))
    raw["timestamp"] = pd.to_datetime(raw["timestamp"], format=D.TS)
    raw = raw.sort_values("timestamp", kind="stable").reset_index(drop=True).iloc[:n]   # same order as the cache
    assert np.allclose(np.log1p(raw.amount_received.to_numpy(float)), a["num"][:, 1]), "raw rows don't line up with the cache"
    a["amount"] = raw.amount_received.to_numpy(float)
    pairs = pd.DataFrame({"code": a["fmt"], "name": raw.payment_format.to_numpy()}).drop_duplicates()
    assert pairs.code.is_unique; a["fmt_names"] = dict(zip(pairs.code, pairs.name))
    # owner metadata, counted over the accounts file itself (static), not over accounts seen in transactions (which would
    # depend on later transactions); only the accounts of train+val rows are looked up
    acc = pd.read_csv(os.path.join(data_dir, "HI-Small_accounts.csv"), dtype={"Account Number": str, "Entity ID": str})
    acc.columns = ["bank_name", "bank", "acct", "entity", "entity_name"]
    acc["country"] = acc.bank_name.str.extract(r"^(.*?) Bank #\d+$")[0].fillna("US/other")
    g = acc.groupby("entity"); per_owner = np.log1p(np.stack([g.size(), g.bank.nunique(), g.country.nunique()], 1).astype(float))
    per_owner = pd.DataFrame(per_owner, index=g.size().index)
    tab = pd.DataFrame({"id": np.r_[a["src"], a["dst"]], "bank": np.r_[raw.from_bank.to_numpy(), raw.to_bank.to_numpy()],
                        "acct": np.r_[raw.from_account.to_numpy(), raw.to_account.to_numpy()]}).drop_duplicates()
    assert tab.id.is_unique, "an account id maps to two (bank, account) pairs"
    tab = tab.merge(acc.drop_duplicates(["bank", "acct"])[["bank", "acct", "entity"]], on=["bank", "acct"], how="left")
    assert tab.entity.notna().all()
    a["owner"] = np.full((a["n_acc"], 3), np.nan, np.float32); a["owner"][tab.id.to_numpy()] = per_owner.loc[tab.entity].to_numpy()
    return a


# ---------------------------------------------------------------- causal features (rule 4)
def causal_features(src, dst, t, amt, n_acc, owner):
    """Features of every row from earlier rows only (plus static owner metadata). Returns a dict of float32 arrays."""
    n = len(src); rows = np.arange(n); t = t.astype(np.int64); span = int(t.max()) + 1
    cs0 = lambda x: np.r_[0, np.cumsum(x, dtype=np.int64)]           # exact integer sums (amounts in cents), so prefix
    cents = np.round(np.asarray(amt, np.float64) * 100).astype(np.int64)  # and full computations agree to the last digit
    F = {}
    # events: a txn is an "out" event of its sender and an "in" event of its receiver; sorted by account, then row
    ev_acc, ev_row, ev_cp = np.r_[src, dst], np.r_[rows, rows], np.r_[dst, src]
    ev_in, ev_amt = np.r_[np.zeros(n, bool), np.ones(n, bool)], np.r_[cents, cents]
    o = np.lexsort((ev_in, ev_row, ev_acc)); ev_acc, ev_row, ev_cp, ev_in, ev_amt = ev_acc[o], ev_row[o], ev_cp[o], ev_in[o], ev_amt[o]
    ev_t = t[ev_row]
    key_row = ev_acc.astype(np.int64) * n + ev_row                    # sorted
    key_t = ev_acc.astype(np.int64) * span + ev_t                     # also sorted (rows are in time order)
    pk = ev_acc.astype(np.int64) * n_acc + ev_cp
    first = np.zeros(len(pk), bool); first[np.unique(pk, return_index=True)[1]] = True   # first event with this counterparty
    C = dict(inn=cs0(ev_in), out=cs0(~ev_in), new_cp=cs0(first),
             amt_in=cs0(ev_amt * ev_in), amt_out=cs0(ev_amt * ~ev_in))
    for side, acc in (("s", src), ("r", dst)):
        acc = acc.astype(np.int64)
        start = np.searchsorted(key_row, acc * n, "left"); pos = np.searchsorted(key_row, acc * n + rows, "left")   # events before row i
        cnt = pos - start
        F[f"{side}_prior_txns"] = cnt
        F[f"{side}_prior_in"] = C["inn"][pos] - C["inn"][start]
        F[f"{side}_prior_out"] = C["out"][pos] - C["out"][start]
        F[f"{side}_new_account"] = cnt == 0
        F[f"{side}_age_h"] = (t - ev_t[start]) / HOUR                  # since the account's first event (0 if new)
        F[f"{side}_gap_h"] = np.where(cnt > 0, (t - ev_t[np.maximum(pos - 1, 0)]) / HOUR, np.nan)
        F[f"{side}_prior_counterparties"] = C["new_cp"][pos] - C["new_cp"][start]
        F[f"{side}_log_in_total"] = np.log1p((C["amt_in"][pos] - C["amt_in"][start]) / 100)
        F[f"{side}_log_out_total"] = np.log1p((C["amt_out"][pos] - C["amt_out"][start]) / 100)
        for wn, w in (("1h", HOUR), ("1d", DAY), ("1w", WEEK)):
            pw = np.searchsorted(key_t, acc * span + np.maximum(t - w, 0), "left")
            F[f"{side}_txns_{wn}"] = pos - pw
            F[f"{side}_in_{wn}"] = C["inn"][pos] - C["inn"][pw]
            F[f"{side}_out_{wn}"] = C["out"][pos] - C["out"][pw]
            if wn == "1d":
                ia = C["amt_in"][pos] - C["amt_in"][pw]
                F[f"{side}_log_in_amount_1d"] = np.log1p(ia / 100)
                if side == "s": F["s_amount_over_in_1d"] = np.where(ia > 0, np.log(np.maximum(cents, 1) / np.maximum(ia, 1)), np.nan)
    # the (sender, receiver) pair
    pair = src.astype(np.int64) * n_acc + dst
    o = np.argsort(pair, kind="stable"); ps = pair[o]
    grp_start = np.r_[0, np.flatnonzero(ps[1:] != ps[:-1]) + 1]; grp_id = np.repeat(np.arange(len(grp_start)), np.diff(np.r_[grp_start, len(ps)]))
    rank = np.empty(n, np.int64); rank[o] = np.arange(n) - grp_start[grp_id]
    prev = np.full(n, -1); has = rank > 0; prev_sorted = np.r_[-1, o[:-1]]; prev[o] = np.where(rank[o] > 0, prev_sorted, -1)
    F["pair_prior_txns"] = rank
    F["pair_gap_h"] = np.where(has, (t - t[np.maximum(prev, 0)]) / HOUR, np.nan)
    uniq, first_row = np.unique(pair, return_index=True)
    rev = dst.astype(np.int64) * n_acc + src; j = np.minimum(np.searchsorted(uniq, rev), len(uniq) - 1)
    F["pair_reverse_before"] = (uniq[j] == rev) & (first_row[j] < rows) & (src != dst)
    for side, acc in (("s", src), ("r", dst)):                       # static owner metadata (accounts file)
        for c, nm in enumerate(("owner_log_accounts", "owner_log_banks", "owner_log_countries")): F[f"{side}_{nm}"] = owner[acc, c]
    return {k: np.asarray(v, np.float32) for k, v in F.items()}


def txn_attributes(a):
    """The row's own attributes: amount, format, currency, calendar time, account-metadata flags (no history)."""
    meta = a["meta"]; k = (meta.shape[1] - 5) // 2; amt = a["amount"]; t = a["num"][:, 0].astype(np.int64)
    return {"log_amount": a["num"][:, 1], "round_100": (np.round(amt, 2) % 100 == 0) & (amt >= 100),
            "whole_units": np.round(amt, 2) % 1 == 0, "format": a["fmt"], "currency": a["recv_cur"],
            "hour": (t % DAY) // HOUR, "weekday": (t // DAY) % 7, "same_bank": meta[:, 0], "same_owner": meta[:, 1],
            "self_transfer": meta[:, 2], "same_country": meta[:, 3], "cross_currency": meta[:, 4],
            "s_entity_type": meta[:, 5:5 + k].argmax(1), "r_entity_type": meta[:, 5 + k:].argmax(1)}


CATEGORICAL = {"format", "currency", "hour", "weekday", "s_entity_type", "r_entity_type"}


def check_causal(a, full, k):
    """Rule 4: features of rows < k must not change when the rows from k on are removed."""
    part = causal_features(a["src"][:k], a["dst"][:k], a["num"][:k, 0], a["amount"][:k], a["n_acc"], a["owner"])
    for name, v in part.items():
        assert np.allclose(v, full[name][:k], equal_nan=True), f"{name} uses later rows"
    return len(part)


# ---------------------------------------------------------------- reporting helpers
def md(df, floatfmt="{:.2f}"):
    cols = [str(c) for c in df.columns]; idx = df.index.name or ""
    out = ["| " + " | ".join([idx] + cols) + " |", "|---|" + "|".join("---:" for _ in cols) + "|"]
    for i, r in df.iterrows():
        out.append("| " + " | ".join([str(i)] + [floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in r]) + " |")
    return "\n".join(out)


def rank_metrics(y, s):
    o = np.argsort(-s, kind="stable"); ys = y[o]; n, p = len(y), y.sum()
    out = {"illicit": int(p), "txns": n, "AP": average_precision_score(y, s), "ROC-AUC": roc_auc_score(y, s)}
    for k in (100, 1000): out[f"P@{k}"] = ys[:k].mean()
    for q in (0.001, 0.01): out[f"recall in top {q:.1%}"] = ys[:int(q * n)].sum() / p
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default="data"); p.add_argument("--cache", default="cache"); p.add_argument("--out", default="reports")
    p.add_argument("--gnn-runs", nargs="*", default=["r0", "r0_s2", "r0_s3", "c1_notime", "c1_notime_s2", "c1_notime_s3"])
    a_ = p.parse_args()
    a = load(a_.data, a_.cache); n_tr, n = a["n_tr"], a["n"]
    y = a["y"].astype(bool); inp = y & (a["pattern"] >= 0); oop = y & (a["pattern"] < 0)
    log(f"loaded {n:,} train+val rows (test dropped) | train: {(~y[:n_tr]).sum():,} licit, {inp[:n_tr].sum():,} in-pattern, {oop[:n_tr].sum():,} out-of-pattern")

    F = causal_features(a["src"], a["dst"], a["num"][:, 0], a["amount"], a["n_acc"], a["owner"]); log(f"{len(F)} causal features")
    k = n_tr // 2 + 12345; log(f"causality check on a prefix of {k:,} rows: {check_causal(a, F, k)} features unchanged")
    X = {**{k_: np.asarray(v, np.float32) for k_, v in txn_attributes(a).items()}, **F}
    rep = ["# Out-of-pattern illicit transactions\n",
           f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `analysis/out_of_pattern.py`. Out-of-pattern = illicit but in no "
           "laundering attempt of the patterns file. Sections 1–4 use the training split only; section 5 scores models fitted "
           "on train once on validation. Test is never loaded past the end of validation. Every feature uses only earlier rows "
           f"(checked on a {k:,}-row prefix) and no labels.\n"]

    # 1. sizes
    tr = np.zeros(n, bool); tr[:n_tr] = True
    G = {"licit": tr & ~y, "in-pattern": tr & inp, "out-of-pattern": tr & oop}
    rep.append("## 1. Training split\n")
    rep.append(md(pd.DataFrame({"txns": {g: int(m.sum()) for g, m in G.items()}}).rename_axis("group"), "{:,}") + "\n")

    # 2. profiles (train only)
    rep.append("## 2. Profiles (train): share of the group, or median [p10, p90]\n")
    rows = {}
    for f in ("format",):
        for c, nm in sorted(a["fmt_names"].items()):
            rows[f"format = {nm}"] = {g: (X[f][m] == c).mean() for g, m in G.items()}
    for f in ("cross_currency", "same_bank", "same_owner", "self_transfer", "same_country", "round_100", "whole_units",
              "s_new_account", "r_new_account", "pair_reverse_before"):
        rows[f] = {g: X[f][m].mean() for g, m in G.items()}
    rows["pair seen before"] = {g: (X["pair_prior_txns"][m] > 0).mean() for g, m in G.items()}
    share = pd.DataFrame(rows).T.rename_axis("share of group"); share["out-of-pattern / licit"] = share["out-of-pattern"] / share["licit"].replace(0, np.nan)
    rep.append(md(share, "{:.3f}") + "\n")
    num = ["log_amount", "hour", "s_age_h", "r_age_h", "s_prior_txns", "r_prior_txns", "s_prior_counterparties", "r_prior_counterparties",
           "s_gap_h", "r_gap_h", "s_txns_1d", "r_txns_1d", "r_in_1d", "s_in_1d", "s_amount_over_in_1d", "pair_prior_txns",
           "s_owner_log_accounts", "r_owner_log_accounts", "r_owner_log_banks"]
    q = lambda v: f"{np.nanmedian(v):.2f} [{np.nanpercentile(v, 10):.2f}, {np.nanpercentile(v, 90):.2f}]" if np.isfinite(v).any() else "n/a"
    rep.append(md(pd.DataFrame({f: {g: q(X[f][m]) for g, m in G.items()} for f in num}).T.rename_axis("feature")) + "\n")
    log("profiles done")

    # 3. links to the patterns (label-derived, descriptive, within train)
    rep.append("## 3. Links to laundering patterns (train; uses labels, so descriptive only, never a feature)\n")
    src, dst, t = a["src"][:n_tr], a["dst"][:n_tr], a["num"][:n_tr, 0]
    rows_tr = np.arange(n_tr); P = np.flatnonzero(inp[:n_tr]); O = np.flatnonzero(oop[:n_tr]); I = np.flatnonzero(y[:n_tr])
    acc_rows = pd.DataFrame({"acc": np.r_[src[P], dst[P]], "row": np.r_[P, P]}).groupby("acc").row.agg(["min", "max"])
    lk = {}
    for side, acc in (("sender", src), ("receiver", dst)):
        mn = acc_rows["min"].reindex(acc[O]).to_numpy()
        lk[f"{side} is in a pattern earlier"] = np.mean(mn < O)
        lk[f"{side} is in a pattern only later"] = np.mean((mn > O) & np.isfinite(mn))
        lk[f"{side} is never in a pattern (train)"] = np.mean(~np.isfinite(mn))
    ev = pd.DataFrame({"acc": dst[I], "row": I, "t": t[I]}).sort_values(["acc", "row"])           # illicit money received
    def received_illicit_before(acc_q, row_q, t_q, window):
        k_ = ev.acc.to_numpy().astype(np.int64) * n_tr + ev.row.to_numpy(); pos = np.searchsorted(k_, acc_q.astype(np.int64) * n_tr + row_q)
        prev = np.maximum(pos - 1, 0); ok = (pos > 0) & (ev.acc.to_numpy()[prev] == acc_q)
        return ok & (t_q - ev.t.to_numpy()[prev] <= window)
    for g, R in (("out-of-pattern", O), ("in-pattern", P), ("licit (sample)", np.random.default_rng(0).choice(np.flatnonzero(G["licit"]), 200000, replace=False))):
        lk[f"{g}: sender received illicit money in the previous day"] = received_illicit_before(src[R], R, t[R], DAY).mean()
        lk[f"{g}: sender received illicit money at any earlier time"] = received_illicit_before(src[R], R, t[R], np.inf).mean()
    rep.append(md(pd.DataFrame({"share": lk}).rename_axis("out-of-pattern illicit txns (unless stated)"), "{:.3f}") + "\n")
    log("pattern links done")

    # 4-5. detectability: gradient-boosted trees, out-of-pattern illicit vs licit (in-pattern rows left out)
    cut = int(0.85 * n_tr); rng = np.random.default_rng(0)
    use = ~inp
    fit = np.flatnonzero(use[:cut]); fit = fit[oop[fit] | (rng.random(len(fit)) < 0.1)]        # licit subsampled to 10% ...
    w_fit = np.where(oop[fit], 1.0, 10.0)                                                         # ... and weighted back
    hold = np.arange(cut, n_tr)[use[cut:n_tr]]; val = np.arange(n_tr, n)[use[n_tr:n]]
    sets = {"own attributes": list(txn_attributes(a)),
            "+ account and pair history": list(txn_attributes(a)) + [f for f in F if "owner" not in f],
            "+ owner metadata": list(txn_attributes(a)) + list(F)}
    res, models = {}, {}
    for name, cols in sets.items():
        Xm = np.column_stack([X[c] for c in cols]); cat = np.array([c in CATEGORICAL for c in cols])
        m = HistGradientBoostingClassifier(learning_rate=0.05, max_iter=600, max_leaf_nodes=31, min_samples_leaf=100,
                                           l2_regularization=1.0, categorical_features=cat, early_stopping=False, random_state=0)
        m.fit(Xm[fit], oop[fit], sample_weight=w_fit)
        aps = [(i + 1, average_precision_score(oop[hold], s[:, 1])) for i, s in enumerate(m.staged_predict_proba(Xm[hold])) if (i + 1) % 25 == 0]
        best = max(aps, key=lambda x: x[1])[0]
        m = HistGradientBoostingClassifier(learning_rate=0.05, max_iter=best, max_leaf_nodes=31, min_samples_leaf=100,
                                           l2_regularization=1.0, categorical_features=cat, early_stopping=False, random_state=0)
        m.fit(Xm[fit], oop[fit], sample_weight=w_fit); models[name] = (m, cols, Xm)
        res[f"trees: {name} ({best} rounds)"] = rank_metrics(oop[val], m.predict_proba(Xm[val])[:, 1])
        log(f"trees '{name}': {best} rounds, val AP {res[f'trees: {name} ({best} rounds)']['AP']:.4f}")
    for r in a_.gnn_runs:                                             # our GNNs' stored validation scores, same rows
        f_ = os.path.join("outputs", r, "probs_best.npz")
        if not os.path.exists(f_): continue
        z = np.load(f_); assert np.array_equal(z["val_ids"], np.arange(n_tr, n))
        res[f"GNN: {r}"] = rank_metrics(oop[val], z["val_prob"][val - n_tr])
    prev = oop[val].mean()
    rep.append("## 4. Can local causal features find them? (validation, out-of-pattern illicit vs licit; in-pattern illicit left out)\n")
    rep.append(f"Gradient-boosted trees fitted on train (licit subsampled to 10% and reweighted; rounds chosen on the last 15% of "
               f"train), each scored once on validation. A random ranking has AP = prevalence = {prev:.5f}. The GNN rows are our "
               "trained models (all illicit vs licit), scored on the same rows.\n")
    rt = pd.DataFrame(res).T.rename_axis("model"); rt["illicit"] = rt["illicit"].astype(int); rt["txns"] = rt["txns"].astype(int)
    rep.append(md(rt, "{:.4f}") + "\n")

    # importances of the full model, on the training holdout (not validation)
    m, cols, Xm = models["+ owner metadata"]
    pi = permutation_importance(m, Xm[hold], oop[hold], scoring="average_precision", n_repeats=3, random_state=0, n_jobs=1)
    imp = pd.DataFrame({"AP drop when shuffled": pi.importances_mean, "sd": pi.importances_std}, index=cols).sort_values("AP drop when shuffled", ascending=False)
    rep.append("## 5. What the full tree model relies on (permutation importance on the last 15% of train)\n")
    rep.append(md(imp.head(20).rename_axis("feature"), "{:.4f}") + "\n")
    os.makedirs(a_.out, exist_ok=True); path = os.path.join(a_.out, "out_of_pattern.md")
    with open(path, "w") as f: f.write("\n".join(rep))
    log(f"wrote {path}")


if __name__ == "__main__":
    main()
