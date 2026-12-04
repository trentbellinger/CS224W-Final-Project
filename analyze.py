#!/usr/bin/env python
"""Score finished runs under both protocols, with cluster-bootstrap 95% intervals (IMPROVEMENTS A1 and A2).

  paper  test F1 at threshold 0.5, at the epoch with the best validation F1 at 0.5 (Egressy et al.'s protocol;
         their numbers are 5-seed means, ours are single runs)
  ours   test F1 at the epoch with the best validation F1 at its validation-tuned threshold, at that threshold

The bootstrap resamples test transactions with Poisson weights, keeping all legs of one laundering attempt together.
It covers test-sample uncertainty, not training randomness. With several runs, every run is scored on the same
weights, and the differences against the first run (the baseline) are paired.

  python analyze.py outputs/r0 outputs/r0_nometa
  python analyze.py outputs/r0 outputs/b1b2 outputs/b2_shared --patterns
"""
import argparse, json, os
import numpy as np, pandas as pd
from aml import data as D, evaluate as E

PROTOCOLS = ("paper", "ours")


def load_run(run_dir):
    f = lambda n: os.path.join(run_dir, n)
    cfg, res = json.load(open(f("config.json"))), json.load(open(f("results.json")))
    if "ours" not in res or not os.path.exists(f("probs_best.npz")):
        raise SystemExit(f"{run_dir} predates the best-epoch protocol (no probs_best.npz); retrain it with the current train.py")
    b05, best = np.load(f("probs_best05.npz")), np.load(f("probs_best.npz"))
    assert np.array_equal(b05["test_ids"], best["test_ids"])
    return dict(name=os.path.basename(os.path.normpath(run_dir)), cfg=cfg, res=res, ids=best["test_ids"],
                pred=dict(paper=b05["test_prob"] >= 0.5, ours=best["test_prob"] >= res["ours"]["thr"]),
                note={pr: f"epoch {res[k]['epoch']}, thr {res[k].get('thr', 0.5):.2f}"
                      for pr, k in (("paper", "paper_protocol"), ("ours", "ours"))})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="+", help="run folders (outputs/RUN_NAME); the first one is the baseline for differences")
    p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--patterns", action="store_true", help="also print recall per laundering pattern")
    p.add_argument("--data", default="data"); p.add_argument("--cache", default="cache")
    a = p.parse_args()

    runs = [load_run(r) for r in a.runs]
    key = lambda r: (r["cfg"]["dataset"], r["cfg"]["max_edges"])
    assert len({key(r) for r in runs}) == 1, "runs use different data (dataset / --max-edges)"
    ids = runs[0]["ids"]; assert all(np.array_equal(r["ids"], ids) for r in runs), "runs have different test sets"
    d = D.load(a.data, *key(runs[0]), a.cache)
    y, cl = d["y"][ids].astype(bool), E.clusters(d["attempt"][ids])
    preds = {(r["name"], pr): r["pred"][pr] for r in runs for pr in PROTOCOLS}
    boot = E.bootstrap_f1(y, preds, cl, a.n_boot, a.seed)

    n_att = len(np.unique(d["attempt"][ids][d["attempt"][ids] >= 0]))
    print(f"test: {len(ids):,} txns, {y.sum():,} illicit, {n_att:,} laundering attempts | {a.n_boot} bootstrap resamples")
    print("paper (5-seed mean +- std):", ", ".join(f"{k} {m:.2f} +- {s:.2f}" for k, (m, s) in E.PAPER.items()))
    rows = []
    for r in runs:
        for pr in PROTOCOLS:
            s = E.scores(y, r["pred"][pr]); lo, hi = E.ci(boot[(r["name"], pr)]) * 100
            rows.append(dict(run=r["name"], protocol=pr, F1=s["f1"] * 100, CI=f"[{lo:.1f}, {hi:.1f}]",
                             P=s["prec"] * 100, R=s["rec"] * 100, detail=r["note"][pr]))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))

    if len(runs) > 1:
        base = runs[0]["name"]; rows = []
        print(f"\npaired differences in F1 against {base} (same bootstrap weights):")
        for r in runs[1:]:
            for pr in PROTOCOLS:
                diff = (boot[(r["name"], pr)] - boot[(base, pr)]) * 100
                point = (E.scores(y, r["pred"][pr])["f1"] - E.scores(y, runs[0]["pred"][pr])["f1"]) * 100
                lo, hi = E.ci(diff)
                rows.append({"run": r["name"], "protocol": pr, "dF1": f"{point:+.2f}", "CI": f"[{lo:+.1f}, {hi:+.1f}]",
                             "P(better)": f"{(diff > 0).mean():.3f}"})
        print(pd.DataFrame(rows).to_string(index=False))

    if a.patterns:
        tab = pd.concat({f"{r['name']}/{pr}": E.pattern_recall(d, ids, r["pred"][pr])["recall"] * 100
                         for r in runs for pr in PROTOCOLS}, axis=1)
        tab.insert(0, "n", E.pattern_recall(d, ids, runs[0]["pred"]["ours"])["n"])
        print("\nrecall per laundering pattern (%):"); print(tab.round(1).to_string())


if __name__ == "__main__":
    main()
