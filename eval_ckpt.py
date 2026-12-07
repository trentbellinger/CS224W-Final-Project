#!/usr/bin/env python
"""B1 quick check (IMPROVEMENTS B1): re-score a trained checkpoint with shared vs disjoint evaluation loaders.

No retraining. Loads OUT/RUN/best05.pt (the paper-protocol epoch; --ckpt best.pt for the epoch our protocol reports,
the best val F1 at a tuned threshold) and scores validation and test in time order once
per requested pass (default: 3 shared, then 3 disjoint). Neighbour sampling is random, so repeated passes of one mode
differ: on a full-data checkpoint, two shared passes differed by up to ~2 test-F1 points, with bootstrap intervals that
exclude 0 (the bootstrap covers the test sample, not sampling). So judge modes by their mean over passes against the
pass-to-pass spread, not by one pass's interval.

It also splits the results by contamination: whether a seed shares an account with another seed of its evaluation
batch. If shared ego flags mislead the model, disjoint evaluation should help the contaminated illicit seeds and
leave the clean ones unchanged.

Decide on validation. Test is reported, but choosing which models to train from test scores leaks test information.

  python eval_ckpt.py outputs/r0
  python eval_ckpt.py outputs/b2_shared --modes shared shared disjoint disjoint
Writes OUT/RUN/eval_ckpt/results.json and the probabilities of every pass.
"""
import argparse, json, os, sys, time, warnings
import numpy as np, pandas as pd, torch

warnings.filterwarnings("ignore", message=".*can be accelerated via the 'torch-scatter' package.*")
from aml import data as D, graph as G, model as M, evaluate as E
from train import forward, evaluate, same_cfg


def contaminated(src, dst, lo, hi, bs):
    """Seeds lo..hi-1, scored in consecutive batches of bs: does each one share an account with another seed of its batch?"""
    chunk = np.arange(hi - lo) // bs; n = int(max(src.max(), dst.max())) + 1
    ks, kd = chunk * n + src[lo:hi], chunk * n + dst[lo:hi]
    keys, counts = np.unique(np.concatenate([ks, kd[ks != kd]]), return_counts=True)   # a self-transfer counts once
    seeds_with = lambda k: counts[np.searchsorted(keys, k)]
    return (seeds_with(ks) > 1) | (seeds_with(kd) > 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", help="run folder, e.g. outputs/r0")
    p.add_argument("--ckpt", default="best05.pt", help="weights file inside the run folder: best05.pt (paper) or best.pt (ours)")
    p.add_argument("--modes", nargs="+", choices=["shared", "disjoint"], default=["shared"] * 3 + ["disjoint"] * 3,
                   help="evaluation ego modes, one pass each; the first is the reference")
    p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--data", default="data"); p.add_argument("--cache", default="cache")
    p.add_argument("--workers", type=int, default=None)
    a = p.parse_args()
    sys.stdout.reconfigure(line_buffering=True)

    cfg = json.load(open(os.path.join(a.run, "config.json")))
    if cfg["ego"] == "off": sys.exit("this run was trained without ego flags, so there are no flags to rescope")
    ck = torch.load(os.path.join(a.run, a.ckpt), map_location="cpu", weights_only=False)
    assert same_cfg(ck["cfg"], cfg), "checkpoint and config.json disagree"
    ncpu = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
    workers = a.workers if a.workers is not None else (0 if sys.platform == "darwin" else max(1, ncpu - 1))
    torch.set_num_threads(ncpu)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out = os.path.join(a.run, "eval_ckpt"); os.makedirs(out, exist_ok=True)
    print(f"run {a.run} | {a.ckpt} (epoch {ck['epoch']}) | trained with ego={cfg['ego']} readout={cfg['readout']} | "
          f"device {torch.cuda.get_device_name() if device.type == 'cuda' else 'cpu'} | workers {workers}")

    d = D.load(a.data, cfg["dataset"], cfg["max_edges"], a.cache)
    y, n_tr, n_trval = d["y"], d["n_tr"], d["n_trval"]; n_all = len(y)
    X = G.features(d, cfg["time"], cfg["meta"], cfg.get("recency", False), cfg.get("pair_feats", False),
                   cfg.get("window_feats", False), cfg.get("calendar", False)); Y = torch.from_numpy(y)
    if cfg.get("entity"):
        assert cfg.get("entity_version", 1) == D.ENTITY_VERSION, "this run's entity features differ from aml/data.py's"
    ent = D.entities(a.data, d, cfg["dataset"], cfg["max_edges"], a.cache) if cfg.get("entity") else None
    mkg = lambda n: G.make_graph(X, Y, d["src"], d["dst"], d["n_acc"], n, ent)
    splits = {"val": (mkg(n_trval), n_tr, n_trval), "test": (mkg(n_all), n_trval, n_all)}
    loader = lambda g, lo, hi, ego, w=workers: G.make_loader(g, lo, hi, False, cfg["batch_size"], cfg["fan"], ego, w,
                                                            device.type == "cuda", cfg.get("entity_fan", 10) if ent else None,
                                                            cfg.get("parent_links", False), cfg.get("direction", "none"))
    model = M.Net(cfg["hidden"], 2 * len(cfg["fan"]), cfg["dropout"], cfg["agg"], cfg["readout"], ent is not None,
                  3 if cfg.get("three_class") else 2, cfg.get("direction", "none")).to(device)
    g, lo, hi = splits["val"]
    with torch.no_grad(): model.eval(); forward(model, next(iter(loader(g, lo, hi, a.modes[0], 0))), device)  # materialise lazy layers
    model.load_state_dict(ck["model"])

    # one pass per mode
    probs, names = {}, []
    for k, ego in enumerate(a.modes):
        name = f"{ego}#{a.modes[:k + 1].count(ego)}"; names.append(name)
        torch.manual_seed(k); t0 = time.time()
        for split, (g, lo, hi) in splits.items():
            pr, ids = evaluate(model, loader(g, lo, hi, ego), device)
            assert np.array_equal(ids, np.arange(lo, hi)); probs[(name, split)] = pr
        print(f"pass {name}: val + test scored in {time.time() - t0:.0f}s")
    ref = names[0]

    # F1 per pass: at 0.5 (paper) and at the threshold tuned on this pass's validation probabilities
    rows, preds, thr = [], {}, {}
    for name in names:
        thr[name], _ = E.best_threshold(y[n_tr:n_trval], probs[(name, "val")])
        for split, (_, lo, hi) in splits.items():
            for rule, t in (("@0.5", 0.5), ("tuned", thr[name])):
                pr = probs[(name, split)] >= t; preds[(split, name, rule)] = pr; s = E.scores(y[lo:hi], pr)
                rows.append(dict(split=split, rule=rule, pass_=name, F1=s["f1"] * 100, P=s["prec"] * 100, R=s["rec"] * 100))
    tab = pd.DataFrame(rows).rename(columns={"pass_": "pass"})
    print(f"\nF1 per pass (tuned thresholds: {', '.join(f'{n} {t:.2f}' for n, t in thr.items())})")
    print(tab.pivot_table(index=["split", "rule"], columns="pass", values="F1", sort=False)[names].round(2).to_string())
    res = json.load(open(os.path.join(a.run, "results.json"))) if os.path.exists(os.path.join(a.run, "results.json")) else {}
    for k in ("paper_protocol", "ours"):     # what training recorded for this epoch, at its threshold
        if k in res and res[k]["epoch"] == ck["epoch"]:
            r = res[k]; print(f"(recorded at training time, epoch {r['epoch']}, threshold {r.get('thr', 0.5):.2f}: "
                              f"val F1 {r['val_f1']*100:.2f}, test F1 {r['test']['f1']*100:.2f})")
    tab["mode"] = tab["pass"].str.split("#").str[0]
    summ = tab.groupby(["split", "rule", "mode"], sort=False).F1.agg(["mean", "std", "min", "max", "count"]).unstack("mode")
    print("\nF1 by mode over its passes (mean, std = pass-to-pass sampling spread):")
    print(summ.round(2).to_string())
    modes = list(dict.fromkeys(a.modes))
    if len(modes) == 2:
        m = tab.groupby(["split", "rule", "mode"], sort=False).F1.mean().unstack("mode")
        print(f"\n{modes[1]} - {modes[0]}, mean over passes:"); print((m[modes[1]] - m[modes[0]]).round(2).to_string())

    # paired cluster bootstrap of every pass against the reference pass
    diffs = []
    for split, (_, lo, hi) in splits.items():
        cl = E.clusters(d["attempt"][lo:hi])
        keys = [(n, r) for n in names for r in ("@0.5", "tuned")]
        boot = E.bootstrap_f1(y[lo:hi].astype(bool), {kk: preds[(split, *kk)] for kk in keys}, cl, a.n_boot)
        for n in names[1:]:
            for r in ("@0.5", "tuned"):
                dd = (boot[(n, r)] - boot[(ref, r)]) * 100; lo_, hi_ = E.ci(dd)
                point = (E.scores(y[lo:hi], preds[(split, n, r)])["f1"] - E.scores(y[lo:hi], preds[(split, ref, r)])["f1"]) * 100
                diffs.append({"split": split, "rule": r, "pass": f"{n} - {ref}", "dF1": round(point, 2),
                              "CI": f"[{lo_:+.2f}, {hi_:+.2f}]", "P(better)": round(float((dd > 0).mean()), 3)})
    print(f"\npaired differences against {ref} ({a.n_boot} cluster-bootstrap resamples):")
    print(pd.DataFrame(diffs).to_string(index=False))

    # contamination: illicit seeds that share an account with another seed of their (consecutive) evaluation batch
    crow = []
    for split, (_, lo, hi) in splits.items():
        c, yy = contaminated(d["src"], d["dst"], lo, hi, 2 * cfg["batch_size"]), y[lo:hi].astype(bool)
        print(f"\n{split}: {c.mean()*100:.1f}% of seeds and {c[yy].mean()*100:.1f}% of illicit seeds share an account with another "
              f"seed of their batch ({(yy & c).sum()} contaminated / {(yy & ~c).sum()} clean illicit seeds)")
        for n in names:
            pr = preds[(split, n, "@0.5")]
            for grp, m in (("contaminated", c), ("clean", ~c)):
                tp, fp = int((pr & yy & m).sum()), int((pr & ~yy & m).sum())
                crow.append(dict(split=split, group=grp, pass_=n, illicit=int((yy & m).sum()), recall=tp / max((yy & m).sum(), 1) * 100,
                                 flagged=tp + fp, precision=tp / max(tp + fp, 1) * 100))
    ct = pd.DataFrame(crow).rename(columns={"pass_": "pass"})
    print("\nrecall and precision at 0.5, by contamination group:")
    print(ct.to_string(index=False, float_format=lambda v: f"{v:.1f}"))

    with open(os.path.join(out, "results.json"), "w") as f:
        json.dump(dict(ckpt=a.ckpt, epoch=ck["epoch"], modes=a.modes, thresholds=thr, f1=tab.drop(columns="mode").to_dict("records"),
                       differences=diffs, contamination=ct.to_dict("records")), f, indent=2, default=float)
    np.savez_compressed(os.path.join(out, "probs.npz"), **{f"{n}_{s}": v for (n, s), v in probs.items()})
    print(f"\nwrote {out}/results.json and probs.npz")


if __name__ == "__main__":
    main()
