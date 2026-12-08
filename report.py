#!/usr/bin/env python
"""Consolidated metrics for every run so far: writes reports/report.md and its figures (reports/figures/*.png).

Runs whose settings differ only in the seed (or that rerun one seed) form a *variant*, named after its seed-1 run. The
report leads with variants (mean over their runs, spread across runs, differences from r0's mean) and keeps per-run
numbers in an appendix. Overlaid curves show a shortlist: r0 and the 4 best variants on val F1 (or --shortlist).

  python report.py                                   # every full-data run in outputs/ (smoke and timing runs skipped)
  python report.py --shortlist r0 c1_notime c1 deep  # variants to overlay in the curve figures

Runs still training (or stopped) appear in the runs table and the training curves only. Figures use the epoch our
protocol picks (best val F1 at the val-tuned threshold); tables show both protocols. Intervals: the Poisson cluster
bootstrap of analyze.py (laundering attempts kept together, paired across runs), which covers the evaluation sample
only, not training randomness; the spread across a variant's runs shows the latter.
Needs matplotlib. Run it on a compute node (it loads the full dataset): ~10 min.
"""
import argparse, glob, json, os, re, subprocess, textwrap, time, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from sklearn.metrics import precision_recall_curve, roc_curve, roc_auc_score, average_precision_score
from aml import data as D, evaluate as E

warnings.filterwarnings("ignore", category=RuntimeWarning)
VCOLOR = {"r0": "#2a78d6", "c1_notime": "#eb6834", "c1": "#1baf7a", "c1_notime_pair_c2": "#eda100", "c1_notime_pair_win_c2": "#e87ba4",
          "c1_notime_c2v2": "#008300", "c1_notime_pair": "#6250d6", "c1_notime_pair_win": "#e34948"}   # 8 slots, follows the
                                                                                                  # name; others: grey
SURF, INK, INK2, MUTED, GRID, AXIS, MID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#f0efec"
DIV = LinearSegmentedColormap.from_list("div", ["#e34948", MID, "#2a78d6"])
SEQ = LinearSegmentedColormap.from_list("seq", ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"])
PROTOS = {"paper": ("paper_protocol", "probs_best05.npz"), "ours": ("ours", "probs_best.npz")}
SPLITS = ("val", "test")
NOT_IN = "(illicit, not in a pattern)"
BASE = "r0"
LEAD = "c1_notime"                          # the current best line: unfinished runs are also compared with it
LADDER = ["r0", "c1_notime", "c1_notime_pair", "c1_notime_pair_win", "c1_notime_pair_win_c2"]   # ablation ladder: one change per rung
ADDED = {"recency": False, "entity": False, "entity_fan": 10, "pair_feats": False, "window_feats": False,   # settings newer
         "calendar": False, "oop_weight": 1.0, "three_class": False,                                       # than some runs
         "parent_links": False, "direction": "none"}


# ---------------------------------------------------------------- metrics
def counts(yy, f):
    tp, fp = int((f & yy).sum()), int((f & ~yy).sum()); fn = int(yy.sum()) - tp
    return dict(F1=200 * tp / max(2 * tp + fp + fn, 1), P=100 * tp / max(tp + fp, 1), R=100 * tp / max(tp + fn, 1),
                flagged=tp + fp, TP=tp, FP=fp, FN=fn)


def ap_prep(yy, p, cl):
    """Sort once for the tie-aware AP: AP = sum over distinct scores of (recall gained) x (precision at that score)."""
    o = np.argsort(-p, kind="stable"); s, ys, c = p[o], yy[o].astype(np.float32), cl[o]
    ends = np.r_[np.nonzero(s[1:] != s[:-1])[0], len(s) - 1]
    g = ends[np.searchsorted(ends, np.nonzero(ys)[0].max())]          # nothing after the last illicit txn matters
    return ys[:g + 1], c[:g + 1], ends[ends <= g]


def ap_w(ys, w, ends):
    tp, nn = np.cumsum(w * ys, dtype=np.float64)[ends], np.cumsum(w, dtype=np.float64)[ends]
    return float((np.diff(tp, prepend=0) * tp / np.maximum(nn, 1e-12)).sum() / max(tp[-1], 1e-12))


def boot_ap(yy, scores, cluster, n, seed):
    """AP for several score vectors on the same txns, plus n Poisson cluster-bootstrap resamples on shared weights."""
    cl = np.unique(cluster, return_inverse=True)[1].reshape(-1); nc = cl.max() + 1
    prep = {k: ap_prep(yy, p, cl) for k, p in scores.items()}
    point = {k: ap_w(ys, np.ones(len(ys), np.float32), e) for k, (ys, c, e) in prep.items()}
    rng, out = np.random.default_rng(seed), {k: np.empty(n) for k in scores}
    for i in range(n):
        W = rng.poisson(1.0, nc).astype(np.float32)
        for k, (ys, c, e) in prep.items(): out[k][i] = ap_w(ys, W[c], e)
    return point, out


def curve_stats(yy, p):
    P, R, T = precision_recall_curve(yy, p); f1 = 2 * P * R / np.clip(P + R, 1e-12, None); i = f1[:-1].argmax()
    return {"R@P80": 100 * R[P >= 0.8].max(), "P@R70": 100 * P[R >= 0.7].max(), "ROC-AUC": roc_auc_score(yy, p),
            "best F1": 100 * f1[i], "best thr": T[i]}


def thr_at_precision(yy, p, target):        # threshold with the most recall among those with precision >= target
    P, R, T = precision_recall_curve(yy, p); ok = np.nonzero(P[:-1] >= target)[0]; return T[ok[np.argmax(R[ok])]]


def logit(p):
    p = np.clip(np.asarray(p, np.float64), 1e-7, 1 - 1e-7); return np.log(p) - np.log1p(-p)


# ---------------------------------------------------------------- output helpers
LEFT = ("run", "variant", "change vs r0", "adds", "status", "split", "protocol", "pattern", "caught by", "seed")


def md_table(rows):
    if not rows: return "_(none)_"
    cols = list(rows[0])
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" if c in LEFT else "---:" for c in cols) + "|"]
    out += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    return "\n".join(out)


f2, f1_ = (lambda v: f"{v:.2f}"), (lambda v: f"{v:.1f}")
ci_s = lambda a: "[{:.1f}, {:.1f}]".format(*E.ci(a))
dci_s = lambda a: "[{:+.1f}, {:+.1f}]".format(*E.ci(a))
num = lambda v: f"{v:,}"


def msd(v, nd=2):                           # mean ± sd over a variant's runs (just the value for one run)
    v = np.asarray(v, float)
    return f"{v.mean():.{nd}f} ± {v.std(ddof=1):.{nd}f}" if len(v) > 1 else f"{v.mean():.{nd}f}"


def style():
    plt.rcParams.update({"figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID,
                         "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                         "axes.titlesize": 10, "axes.titlecolor": INK, "legend.frameon": False, "lines.linewidth": 1.5,
                         "font.family": "sans-serif", "axes.axisbelow": True})


def save(fig, figdir, name):
    fig.savefig(os.path.join(figdir, name), dpi=150, bbox_inches="tight"); plt.close(fig)


def heat(ax, M, text, rows, cols, cmap, vmin, vmax, fmt):
    im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isnan(text[i, j]): continue
            rgb = np.array(cmap(np.clip((M[i, j] - vmin) / (vmax - vmin), 0, 1))[:3])
            ax.text(j, i, fmt(text[i, j]), ha="center", va="center", fontsize=8,
                    color="#ffffff" if rgb @ [0.2126, 0.7152, 0.0722] < 0.45 else INK)
    ax.set_xticks(range(len(cols)), cols, rotation=35, ha="right"); ax.set_yticks(range(len(rows)), rows)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True); ax.set_yticks(np.arange(-.5, len(rows)), minor=True)
    ax.grid(False); ax.grid(which="minor", color=SURF, linewidth=2); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    return im


def git_head():                             # compute nodes have no git: read .git directly
    try: return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except FileNotFoundError: pass
    head = open(".git/HEAD").read().strip()
    if not head.startswith("ref: "): return head[:7]
    ref = head[5:]
    if os.path.exists(os.path.join(".git", ref)): return open(os.path.join(".git", ref)).read()[:7]
    for line in open(".git/packed-refs"):
        if line.strip().endswith(ref): return line[:7]
    return "unknown"


# ---------------------------------------------------------------- runs and variants
def discover(out_dir, names):
    if names: return names
    names = []
    for f in sorted(glob.glob(os.path.join(out_dir, "*", "config.json"))):
        nm, cfg = os.path.basename(os.path.dirname(f)), json.load(open(f))
        if (nm.startswith(("smoke", "_")) or cfg.get("epochs", 0) <= 1 or cfg.get("max_edges")
                or os.path.islink(os.path.dirname(f))): continue        # a symlinked folder is an alias of another run
        names.append(nm)
    if BASE not in names: raise SystemExit(f"the baseline {BASE} is needed")
    return names


def queue_events(log_dir="logs"):
    """The latest node.sbatch queue event per run name: ('started' or the finished state, timestamp)."""
    ev = {}
    for f in glob.glob(os.path.join(log_dir, "*.out")):
        for line in open(f, errors="ignore"):
            m = re.match(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (?:started (\S+) -> .*|(\S+): (.+))$", line.strip())
            if m:
                nm, state = (m.group(2), "started") if m.group(2) else (m.group(3), m.group(4))
                if nm not in ev or m.group(1) >= ev[nm][1]: ev[nm] = (state, m.group(1))
    return ev


def load_run(out_dir, name, ids, events, aliases):
    f = lambda x: os.path.join(out_dir, name, x)
    r = dict(name=name, cfg=json.load(open(f("config.json"))), probs={}, thr={}, epoch={})
    r["seed"] = r["cfg"]["seed"]
    r["res"] = json.load(open(f("results.json"))) if os.path.exists(f("results.json")) else {}
    r["metrics"] = [json.loads(l) for l in open(f("metrics.jsonl"))] if os.path.exists(f("metrics.jsonl")) else []
    for pr, (key, fn) in PROTOS.items():
        if key in r["res"] and os.path.exists(f(fn)):
            z = np.load(f(fn))
            for s in SPLITS: assert np.array_equal(z[f"{s}_ids"], ids[s]), (name, fn, s)
            r["probs"][pr] = {s: z[f"{s}_prob"] for s in SPLITS}
            r["thr"][pr] = r["res"][key]["thr"] if pr == "ours" else 0.5
            r["epoch"][pr] = r["res"][key]["epoch"]; assert int(z["epoch"]) == r["epoch"][pr], (name, fn)
    k, n = len(r["metrics"]), r["cfg"]["epochs"]
    ev = max((events[a] for a in [name] + aliases.get(name, []) if a in events), key=lambda e: e[1], default=None)
    r["status"] = ("done" if "ours" in r["probs"] else "done (round 1, paper protocol only)" if "paper" in r["probs"]
                   else f"training, {k}/{n} epochs" if ev is None or ev[0] == "started" else f"stopped at {k}/{n} epochs")
    qc = f(os.path.join("eval_ckpt", "results.json")); r["qc"] = json.load(open(qc)) if os.path.exists(qc) else None
    return r


def vkey(cfg):                              # a run's settings without the seed
    c = {**ADDED, **cfg}; c.pop("snap", None); c.pop("seed", None)
    if c["entity"]: c["entity_version"] = c.get("entity_version", 1)               # C2 runs before v2 lack it
    return json.dumps(c, sort_keys=True)


def describe(cfg, base):
    c, b = {**ADDED, **cfg}, {**ADDED, **base}; out = []
    if c["fan"] != b["fan"]:
        fs = ",".join(map(str, c["fan"]))
        out.append(f"{len(c['fan'])} account hops (fan {fs})" if len(c["fan"]) != len(b["fan"]) else f"wider sampling (fan {fs})")
    nice = {("recency", True): "+ recency features (C1)", ("time", False): "− timestamp", ("readout", "txn_acc"): "+ account readout (B2)",
            ("ego", "disjoint"): "disjoint training (B1)", ("ego", "off"): "no ego flags", ("entity", True): "+ entity nodes (C2)",
            ("meta", False): "− account metadata", ("pair_feats", True): "+ pair history", ("window_feats", True): "+ account windows",
            ("calendar", True): "+ hour and weekday", ("three_class", True): "3 classes (in / out of pattern)",
            ("parent_links", True): "+ parent links", ("direction", "acc"): "+ direction-aware messages"}
    for k in c:
        if k in ("fan", "seed", "snap", "entity_fan", "entity_version") or c.get(k) == b.get(k): continue
        out.append(f"out-of-pattern weight ×{c[k]:g}" if k == "oop_weight" else nice.get((k, c[k]), f"{k} {c[k]}"))
        if (k, c[k]) == ("entity", True):
            out[-1] += ", fixed owner counts" if c.get("entity_version", 1) >= 2 else ", owner counts v1 (see caveat)"
    return ", ".join(out) or "baseline"


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="*", help="run names in outputs/ (default: every full-data run)")
    p.add_argument("--shortlist", nargs="*", help="variants overlaid in the curve figures (default: r0 + the 4 best on val)")
    p.add_argument("--outputs", default="outputs"); p.add_argument("--out", default="reports")
    p.add_argument("--ladder", nargs="*", default=LADDER, help="variants of the ablation ladder, in order (each adds one change)")
    p.add_argument("--n-boot", type=int, default=1000); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--data", default="data"); p.add_argument("--cache", default="cache")
    a = p.parse_args()
    t0 = time.time(); log = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)
    figdir = os.path.join(a.out, "figures"); os.makedirs(figdir, exist_ok=True); style()
    for old in glob.glob(os.path.join(figdir, "*.png")): os.remove(old)         # figures of an older layout

    d = D.load(a.data, "HI-Small", None, a.cache)
    y = d["y"].astype(bool); n_all = len(y)
    ids = {"val": np.arange(d["n_tr"], d["n_trval"]), "test": np.arange(d["n_trval"], n_all)}
    Y = {s: y[ids[s]] for s in SPLITS}; CL = {s: E.clusters(d["attempt"][ids[s]]) for s in SPLITS}
    aliases = {}
    for f in glob.glob(os.path.join(a.outputs, "*")):
        if os.path.islink(f): aliases.setdefault(os.path.basename(os.readlink(f).rstrip("/")), []).append(os.path.basename(f))
    events = queue_events()
    runs = {nm: load_run(a.outputs, nm, ids, events, aliases) for nm in discover(a.outputs, a.runs)}
    if "ours" not in runs[BASE]["probs"]: raise SystemExit(f"{BASE} has no probs_best.npz")

    # variants: runs with equal settings except the seed, named after the seed-1 run (shortest name first)
    groups = {}
    for nm, r in runs.items(): groups.setdefault(vkey(r["cfg"]), []).append(nm)
    V = {}
    for members in groups.values():
        members.sort(key=lambda n: (runs[n]["seed"], len(n), n)); v = members[0]
        V[v] = dict(members=members, desc=describe(runs[v]["cfg"], runs[BASE]["cfg"]), color=VCOLOR.get(v))
        for m in members: runs[m]["variant"] = v
    if BASE not in V: raise SystemExit(f"{BASE} must be the seed-1 run of its variant")
    mem = lambda v, pr: [m for m in V[v]["members"] if pr in runs[m]["probs"]]
    scored = [(nm, pr) for nm in runs for pr in PROTOS if pr in runs[nm]["probs"]]
    log("variants: " + "; ".join(f"{v} [{', '.join(V[v]['members'])}]" for v in V))

    # ---- predictions; seed ensembles (mean probability of a variant's runs, threshold tuned on val)
    score = {s: {(nm, pr): runs[nm]["probs"][pr][s] for nm, pr in scored} for s in SPLITS}
    thr = {(nm, pr): runs[nm]["thr"][pr] for nm, pr in scored}
    ens = [v for v in V if len(mem(v, "ours")) > 1]
    for v in ens:
        k = (f"ens:{v}", "ours")
        for s in SPLITS: score[s][k] = np.mean([runs[m]["probs"]["ours"][s] for m in mem(v, "ours")], 0)
        thr[k] = E.best_threshold(Y["val"], score["val"][k])[0]
    pred = {s: {k: v_ >= thr[k] for k, v_ in score[s].items()} for s in SPLITS}
    P = {s: {k: counts(Y[s], f) for k, f in pred[s].items()} for s in SPLITS}
    log("bootstrap F1"); bf1 = {s: E.bootstrap_f1(Y[s], pred[s], CL[s], a.n_boot, a.seed) for s in SPLITS}
    log("bootstrap AP (our-protocol epochs and ensembles)"); ap, bap = {}, {}
    for s in SPLITS:
        keys = {k: v_ for k, v_ in score[s].items() if k[1] == "ours"}
        ap[s], bap[s] = boot_ap(Y[s], keys, CL[s], a.n_boot, a.seed); log(f"  {s} done")
        cl = np.unique(CL[s], return_inverse=True)[1].reshape(-1)
        for k, v_ in score[s].items():                                  # paper epochs: AP without an interval
            if k[1] == "paper": ys, c, e = ap_prep(Y[s], v_, cl); ap[s][k] = ap_w(ys, np.ones(len(ys), np.float32), e)
    chk = average_precision_score(Y["test"], score["test"][(BASE, "ours")])
    assert abs(chk - ap["test"][(BASE, "ours")]) < 1e-6, (chk, ap["test"][(BASE, "ours")])
    log("curve statistics"); cs = {s: {k: curve_stats(Y[s], score[s][k]) for k in score[s] if k[1] == "ours"} for s in SPLITS}

    vmean = lambda v, pr, s: np.mean([P[s][(m, pr)]["F1"] for m in mem(v, pr)])
    boot_mean = lambda v, pr, s: np.mean([bf1[s][(m, pr)] for m in mem(v, pr)], 0)
    done_v = [v for v in V if mem(v, "ours")]
    order = sorted(done_v, key=lambda v: -vmean(v, "ours", "val"))                # best on val first
    pending = [v for v in V if v not in done_v]
    shortlist = a.shortlist or ([BASE] + [v for v in order if v != BASE and V[v]["color"]][:4])
    shortlist = [v for v in shortlist if v in done_v]
    secs = lambda v: np.median([x["total_s"] for m in V[v]["members"] for x in runs[m]["metrics"]])
    log(f"order: {order} | shortlist: {shortlist} | pending: {pending}")

    md = []; w = md.append
    nv, nt = int(Y["val"].sum()), int(Y["test"].sum())
    n_done = sum(1 for r in runs.values() if r["probs"])
    status_of = lambda v: runs[V[v]["members"][0]]["status"]
    early = [m for v in order + pending for m in V[v]["members"]            # runs still training or stopped early
             if "ours" not in runs[m]["probs"] and not runs[m]["status"].startswith("done")]
    unfinished = ", ".join(f"{m} ({runs[m]['status']})" for m in early)
    w("# Run metrics: IBM AML HI-Small\n")
    w(f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `report.py` at commit `{git_head()}`: {n_done} finished runs in "
      f"{len(done_v)} variants" + (f", plus {len(early)} unfinished: {unfinished}" if early else "") + ". "
      f"Val: {len(ids['val']):,} txns, {nv:,} illicit. Test: {len(ids['test']):,} txns, {nt:,} illicit.\n")
    w("**How to read this report**\n")
    w("- A **variant** is a set of runs with identical settings except the seed; it is named after its seed-1 run, and "
      "*runs* counts them. Most variants have one run; "
      + ", ".join(f"{v} {len(mem(v, 'ours'))}" for v in order if len(mem(v, "ours")) > 1) + ".\n"
      "- Numbers are the **mean over a variant's runs**; **±** is the standard deviation across them (training randomness).\n"
      f"- **Δ** = variant mean − r0 mean (r0 = the baseline, {len(mem(BASE, 'ours'))} seeds), with a 95% interval from the paired cluster bootstrap "
      f"({a.n_boot} resamples). That interval covers the evaluation sample only, so read it next to the ± spread.\n"
      "- **paper** protocol: epoch with the best val F1 at threshold 0.5, scored at 0.5 (Egressy et al.: Multi-PNA+EU "
      f"{E.PAPER['Multi-PNA+EU'][0]:.2f} ± {E.PAPER['Multi-PNA+EU'][1]:.2f} test F1, 5 seeds). **ours**: epoch with the best "
      "val F1 at its val-tuned threshold, scored at that threshold.\n"
      "- Choose on **val**; test is shown for reference (val F1 is also the selection metric, so it is biased upward).\n"
      "- **Evaluation mode differs**: runs with disjoint training (B1) are also *evaluated* disjoint during training, all "
      "others shared. Disjoint evaluation alone adds about 1 point to models with ego flags, so compare B1 with the rest "
      "in §5, where every checkpoint is scored both ways.\n"
      "- **C2 caveat**: c2 and c1_notime_c2 count an owner's accounts among those that ever transact, val and test included "
      "(a small leak: the counts differ for 2% of owners). The runs marked *fixed owner counts* count them from the accounts "
      "file instead, which is static customer data like the account metadata.\n")

    # ---- ablation ladder: one change per rung; test metrics of the individual runs (mean ± sd over seeds)
    lad = [v for v in a.ladder if v in done_v]
    if len(lad) > 1:
        # the ladder's own bootstrap, over its runs only (as final_model_and_ablation.ipynb does), so both give the same intervals
        lboot = E.bootstrap_f1(Y["test"], {(m, pr): pred["test"][(m, pr)] for v in lad for pr in PROTOS for m in mem(v, pr)},
                               CL["test"], a.n_boot, a.seed)
        lmean = lambda v, pr: np.mean([lboot[(m, pr)] for m in mem(v, pr)], 0)
        w("## Ablation ladder\n")
        w("Each rung adds one change to the rung above it. **Test set**, mean ± sd over each rung's runs (individual models, "
          "no ensembles); **Δ test F1** = change from the rung above, mean over runs, with a 95% paired cluster-bootstrap "
          "interval over the test sample. Val F1 is shown because epochs (and the changes kept) were chosen on it. "
          f"Egressy et al., Multi-PNA+EU: {E.PAPER['Multi-PNA+EU'][0]:.2f} ± {E.PAPER['Multi-PNA+EU'][1]:.2f} test F1 "
          "(paper protocol, 5 seeds).\n")
        for pr in ("ours", "paper"):
            w(f"**{pr} protocol**\n"); rows = []
            for i, v in enumerate(lad):
                ms, prev = mem(v, pr), (lad[i - 1] if i else None)
                tst = lambda key, nd=2: msd([P["test"][(m, pr)][key] for m in ms], nd)
                rows.append({"variant": f"**{v}**" if v == BASE else v,
                             "adds": "baseline" if prev is None else describe(runs[v]["cfg"], runs[prev]["cfg"]), "runs": len(ms),
                             "test F1": tst("F1"),
                             "Δ test F1": "" if prev is None else f"{vmean(v, pr, 'test') - vmean(prev, pr, 'test'):+.2f} "
                                          + dci_s((lmean(v, pr) - lmean(prev, pr)) * 100),
                             "test precision": tst("P", 1), "test recall": tst("R", 1),
                             "test AP": msd([100 * ap["test"][(m, pr)] for m in ms], 1),
                             "val F1": msd([P["val"][(m, pr)]["F1"] for m in ms])})
            w(md_table(rows) + "\n")
        fig, axs = plt.subplots(1, 2, figsize=(12, 0.5 * len(lad) + 1.4), sharey=True)
        for ax, pr in zip(axs, ("ours", "paper")):
            for i, v in enumerate(lad):
                xs = [P["test"][(m, pr)]["F1"] for m in mem(v, pr)]
                ax.scatter(xs, [i] * len(xs), s=40, color=V[v]["color"] or INK2, edgecolor=SURF, linewidth=1, zorder=3)
                ax.plot([np.mean(xs)] * 2, [i - 0.32, i + 0.32], color=INK, lw=2, zorder=4)
            if pr == "paper":
                ref = E.PAPER["Multi-PNA+EU"][0]; ax.axvline(ref, color=MUTED, lw=0.9, ls="--", zorder=1)
                ax.annotate(f"Egressy et al. {ref:.2f}", (ref, -0.6), xytext=(4, 0), textcoords="offset points",
                            color=INK2, fontsize=8, va="center")
            ax.set_title(f"test F1, {pr} protocol"); ax.set_xlabel("F1 (%)"); ax.grid(axis="y", visible=False)
        axs[0].set_yticks(range(len(lad)), [v if i == 0 else f"{v}\n{describe(runs[v]['cfg'], runs[lad[i - 1]]['cfg'])}"
                                            for i, v in enumerate(lad)])
        axs[0].set_ylim(len(lad) - 0.5, -1); fig.tight_layout(); save(fig, figdir, "ladder.png")
        w("![ablation ladder](figures/ladder.png)\n")
        w("Dots: single runs (test F1). Black bar: the rung's mean. Each label gives the change from the rung above.\n")

    # ---- 1. leaderboard
    w("## 1. Leaderboard\n")
    for pr in ("ours", "paper"):
        w(f"**{pr} protocol** (sorted by val F1, our protocol)\n")
        rows = []
        for v in order:
            ms = mem(v, pr)
            if not ms: continue
            row = {"variant": f"**{v}**" if v == BASE else v, "change vs r0": V[v]["desc"], "runs": len(ms)}
            for s in SPLITS:
                row[f"{s} F1"] = msd([P[s][(m, pr)]["F1"] for m in ms])
                row[f"Δ {s}"] = "" if v == BASE else (f"{vmean(v, pr, s) - vmean(BASE, pr, s):+.2f} "
                                                      + dci_s((boot_mean(v, pr, s) - boot_mean(BASE, pr, s)) * 100))
            if pr == "ours":
                for s in SPLITS: row[f"{s} AP"] = msd([100 * ap[s][(m, pr)] for m in ms], 1)
                row["time/epoch"] = f"{secs(v) / secs(BASE):.1f}×"
            rows.append(row)
        w(md_table(rows) + "\n")
    if early: w(f"Not in the tables (unfinished): {unfinished}.\n")
    early = [m for m in early if runs[m]["metrics"]]
    if early:
        w(f"**Unfinished runs so far**: best val F1 up to the run's latest epoch *k*, against the best of {LEAD}'s seeds "
          f"(mean ± sd) and {BASE}'s seeds up to the same epoch *k*.\n")
        rows = []
        for m in early:
            mt, k = runs[m]["metrics"], len(runs[m]["metrics"])
            best = lambda ms, key: [100 * max(x[key]["f1"] for x in runs[r]["metrics"][:k]) for r in ms if len(runs[r]["metrics"]) >= k]
            row = {"run": m, "change vs r0": V[runs[m]["variant"]]["desc"], "status": runs[m]["status"]}
            for key, lab in (("val", "tuned"), ("val_05", "@0.5")):
                me, lead, base = best([m], key)[0], best(mem(LEAD, "ours"), key), best(mem(BASE, "ours"), key)
                row[f"val F1 {lab}"] = f2(me)
                if lead: row[f"{LEAD} {lab}"] = msd(lead); row[f"Δ {LEAD} {lab}"] = f"{me - np.mean(lead):+.2f}"
                if base: row[f"Δ {BASE} {lab}"] = f"{me - np.mean(base):+.2f}"
            rows.append(row)
        w(md_table(rows) + "\n")
    log("figures")
    fig, axs = plt.subplots(2, 2, figsize=(12, 0.42 * len(order) * 2 + 1.6), sharey=True)
    for i_, pr in enumerate(("ours", "paper")):
        for j_, s in enumerate(SPLITS):
            ax = axs[i_, j_]; ax.axvline(vmean(BASE, pr, s), color=MUTED, lw=0.9, zorder=1)
            for i, v in enumerate(order):
                xs = [P[s][(m, pr)]["F1"] for m in mem(v, pr)]
                if not xs: continue
                ax.scatter(xs, [i] * len(xs), s=40, color=V[v]["color"] or INK2, edgecolor=SURF, linewidth=1, zorder=3)
                ax.plot([np.mean(xs)] * 2, [i - 0.32, i + 0.32], color=INK, lw=2, zorder=4)
            ax.set_title(f"{s} F1, {pr} protocol"); ax.set_xlabel("F1 (%)"); ax.grid(axis="y", visible=False)
    axs[0, 0].set_yticks(range(len(order)), [f"{v} ({len(V[v]['members'])})" for v in order]); axs[0, 0].invert_yaxis()
    fig.tight_layout(); save(fig, figdir, "leaderboard.png")
    w("![leaderboard](figures/leaderboard.png)\n")
    w("Dots: single runs. Black bar: the variant's mean. Grey line: r0's mean. Labels give the number of runs "
      "(b2's second run, b2_shared, predates our protocol, so it appears in the paper rows only).\n")

    # ---- 2. curves (shortlist)
    w(f"## 2. Precision, recall and thresholds (shortlist: {', '.join(shortlist)}; our-protocol epochs)\n")
    runs_s = lambda n: f"{n} run" + ("s" if n != 1 else "")
    leg = lambda extra=(): [Line2D([], [], color=V[v]["color"] or INK2, label=f"{v} ({runs_s(len(mem(v, 'ours')))})") for v in shortlist] + list(extra)
    tuned = Line2D([], [], ls="", marker="o", ms=6, color=INK2, mec=SURF, label="val-tuned threshold")
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.8))
    for ax, s in zip(axs, SPLITS):
        for f in (0.5, 0.6, 0.7, 0.8):
            r_ = np.linspace(f / (2 - f) + 1e-4, 1, 200); ax.plot(r_, f * r_ / (2 * r_ - f), color=GRID, lw=0.8, zorder=0)
            ax.text(0.895, f * 0.895 / (2 * 0.895 - f), f"F1 {f:.1f}", color=MUTED, fontsize=7, va="bottom", ha="right")
        for v in shortlist:
            for m in mem(v, "ours"):
                k = (m, "ours"); pp, rr, _ = precision_recall_curve(Y[s], score[s][k])
                keep = np.r_[True, rr[1:] != rr[:-1]] | np.r_[rr[1:] != rr[:-1], True]
                ax.plot(rr[keep], pp[keep], color=V[v]["color"] or INK2, lw=1.2, alpha=0.9)
                ax.plot(P[s][k]["R"] / 100, P[s][k]["P"] / 100, "o", ms=6, color=V[v]["color"] or INK2, mec=SURF, mew=1.2, zorder=5)
        ax.set(xlim=(0.3, 0.9), ylim=(0.2, 1.0), xlabel="recall", ylabel="precision", title=f"{s}: precision-recall (zoomed)")
    fig.legend(handles=leg([tuned]), loc="lower center", ncol=len(shortlist) + 1, bbox_to_anchor=(0.5, -0.05))
    fig.tight_layout(rect=(0, 0.05, 1, 1)); save(fig, figdir, "pr.png")
    w("![precision-recall](figures/pr.png)\n")
    w("One line per run, coloured by variant. Dot: the run's val-tuned threshold. Grey arcs: equal F1.\n")
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.4))
    for ax, s in zip(axs, SPLITS):
        for v in shortlist:
            for m in mem(v, "ours"):
                fpr, tpr, _ = roc_curve(Y[s], score[s][(m, "ours")]); ax.plot(fpr, tpr, color=V[v]["color"] or INK2, lw=1.2, alpha=0.9)
        ax.set_xscale("log"); ax.set(xlim=(1e-6, 1), ylim=(0, 1), xlabel="false-positive rate (log)", ylabel="recall (TPR)", title=f"{s}: ROC")
        ax.legend(handles=[Line2D([], [], color=V[v]["color"] or INK2, label=f"{v} (AUC {np.mean([cs[s][(m, 'ours')]['ROC-AUC'] for m in mem(v, 'ours')]):.4f})")
                           for v in shortlist], loc="upper left", fontsize=8)
    fig.tight_layout(); save(fig, figdir, "roc.png")
    w("![ROC](figures/roc.png)\n")
    w("Log x-axis: at 0.1% illicit every linear ROC sits in the top-left corner. AUC: mean over the variant's runs.\n")
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.2))
    grid = 1 / (1 + np.exp(-np.linspace(logit(0.01), logit(0.99995), 1500)))
    for ax, s in zip(axs, SPLITS):
        ax.axvline(0.5, color=AXIS, lw=0.8)
        for v in shortlist:
            for m in mem(v, "ours"):
                k = (m, "ours"); pp, rr, tt = precision_recall_curve(Y[s], score[s][k])
                f1 = 2 * pp * rr / np.clip(pp + rr, 1e-12, None); i = np.clip(np.searchsorted(tt, grid), 0, len(tt) - 1)
                ax.plot(tt[i], 100 * f1[i], color=V[v]["color"] or INK2, lw=1.2, alpha=0.9)
                ax.plot(thr[k], P[s][k]["F1"], "o", ms=6, color=V[v]["color"] or INK2, mec=SURF, mew=1.2, zorder=5)
        ax.set_xscale("logit"); ax.set(xlim=(0.01, 0.99995), ylim=(0, 85), xlabel="threshold (logit scale)", ylabel="F1 (%)", title=f"{s}: F1 vs threshold")
    fig.legend(handles=leg([tuned]), loc="lower center", ncol=len(shortlist) + 1, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.07, 1, 1)); save(fig, figdir, "f1_threshold.png")
    w("![F1 vs threshold](figures/f1_threshold.png)\n")
    w("Dot: each run's val-tuned threshold. On test, its distance below the curve's peak is what the threshold transfer costs.\n")
    bins = np.linspace(logit(0.0) - 0.25, logit(1.0) + 0.25, 131); ticks = [1e-4, 0.01, 0.5, 0.99, 0.9999]
    fig, axs = plt.subplots(len(shortlist), 2, figsize=(11, 1.7 * len(shortlist) + 0.6), sharex=True, squeeze=False)
    for i, v in enumerate(shortlist):
        m = mem(v, "ours")[0]
        for j, s in enumerate(SPLITS):
            ax = axs[i, j]; z = logit(score[s][(m, "ours")])
            for cls, col, lab in ((~Y[s], MUTED, "licit"), (Y[s], V[v]["color"] or INK2, "illicit")):
                ax.stairs(np.histogram(z[cls], bins)[0] / cls.sum(), bins, color=col, lw=1.3, label=lab)
            ax.axvline(logit(thr[(m, "ours")]), color=INK, lw=0.8); ax.set_yscale("log"); ax.set_ylim(1e-6, 1)
            if j == 0: ax.set_ylabel(m, color=INK, fontsize=10)
            if i == 0: ax.set_title(f"{s}: score distribution (share of class per bin)")
            ax.legend(loc="upper left", fontsize=7, ncol=2)
    for ax in axs[-1]:
        ax.set_xticks([float(logit(0.0))] + logit(ticks).tolist() + [float(logit(1.0))], ["0"] + [str(t) for t in ticks] + ["1"])
        ax.set_xlabel("predicted probability (logit scale)")
    fig.tight_layout(); save(fig, figdir, "scores.png")
    w("![score distributions](figures/scores.png)\n")
    w("One run per shortlisted variant (its seed-1 run). Black line: the val-tuned threshold. End bins: scores saturated at 0 or 1.\n")

    # ---- 3. training curves (small multiples)
    w("## 3. Training curves\n")
    panels = order + pending; nc = 4; nr = -(-len(panels) // nc)
    for split_key, title, fname in (("val", "val F1 at the val-tuned threshold (%)", "training_val.png"),
                                    ("test", "test F1 at the val-tuned threshold (%)", "training_test.png")):
        fig, axs = plt.subplots(nr, nc, figsize=(13, 2.5 * nr + 0.4), sharex=True, sharey=True, squeeze=False)
        for ax, v in zip(axs.ravel(), panels):
            for m in (V[BASE]["members"] if v != BASE else []):
                ax.plot([x["epoch"] for x in runs[m]["metrics"]], [100 * x[split_key]["f1"] for x in runs[m]["metrics"]], color=AXIS, lw=1, zorder=1)
            for m in V[v]["members"]:
                mt = runs[m]["metrics"]; ep = [x["epoch"] for x in mt]; vals = [100 * x[split_key]["f1"] for x in mt]
                ax.plot(ep, vals, color=V[v]["color"] or INK2, lw=1.4, zorder=2)
                if "ours" in runs[m]["epoch"]:
                    e = runs[m]["epoch"]["ours"]; ax.plot(e, vals[ep.index(e)], "o", ms=5, color=V[v]["color"] or INK2, mec=SURF, mew=1, zorder=3)
            sub = V[v]["desc"] if v not in pending else f"{V[v]['desc']}; {status_of(v)}"
            ax.set_title(f"{v} ({runs_s(len(V[v]['members']))})", fontsize=9.5, loc="left", pad=16)
            ax.text(0, 1.02, textwrap.shorten(sub, 62, placeholder="…"), transform=ax.transAxes, fontsize=7, color=INK2, va="bottom")
            ax.set_ylim(40, 82 if split_key == "test" else 72)
        for ax in axs.ravel()[len(panels):]: ax.set_visible(False)
        for ax in axs[-1]: ax.set_xlabel("epoch")
        fig.suptitle(title, fontsize=10.5, x=0.01, ha="left"); fig.tight_layout(rect=(0, 0, 1, 1 - 0.35 / (2.5 * nr + 0.4))); save(fig, figdir, fname)
    w("![training curves, val](figures/training_val.png)\n")
    w("![training curves, test](figures/training_test.png)\n")
    w("One panel per variant, in leaderboard order (unfinished runs last). Grey: r0's three seeds. Dot: the epoch our protocol picked.\n")

    # ---- 4. patterns
    log("patterns")
    w("## 4. Recall per laundering pattern (our-protocol epochs, mean over each variant's runs)\n")
    pnames = list(d["pattern_names"]) + [NOT_IN]
    att = {s: {} for s in ("train", "val", "test")}; cnt = {s: {} for s in att}
    rng_ = {"train": np.arange(0, d["n_tr"]), **ids}
    for s, ix in rng_.items():
        code, at, yy = d["pattern"][ix], d["attempt"][ix], y[ix]
        nm_ = np.where(code >= 0, d["pattern_names"][np.maximum(code, 0)], NOT_IN)
        for pn in pnames:
            m = yy & (nm_ == pn); cnt[s][pn] = int(m.sum()); att[s][pn] = len(np.unique(at[m & (at >= 0)]))
    fig, axs = plt.subplots(2, 2, figsize=(5 + 0.75 * len(order) * 2, 10), layout="constrained")
    for row, how in enumerate(("own threshold", "matched precision")):
        for col, s in enumerate(SPLITS):
            target = np.mean([P[s][(m, "ours")]["P"] for m in mem(BASE, "ours")]) / 100
            R_ = np.full((len(pnames), len(order)), np.nan)
            for j, v in enumerate(order):
                rec = []
                for m in mem(v, "ours"):
                    sc = score[s][(m, "ours")]
                    f = pred[s][(m, "ours")] if how == "own threshold" else sc >= thr_at_precision(Y[s], sc, target)
                    pr_ = E.pattern_recall(d, ids[s], f)["recall"] * 100; rec.append([pr_.get(pn, np.nan) for pn in pnames])
                R_[:, j] = np.nanmean(rec, 0)
            lab = [f"{pn} ({cnt[s][pn]} / {att[s][pn]})" if pn != NOT_IN else f"not in a pattern ({cnt[s][pn]})" for pn in pnames]
            im = heat(axs[row, col], R_ - R_[:, [order.index(BASE)]], R_, lab, order, DIV, -25, 25, lambda v_: f"{v_:.0f}")
            axs[row, col].set_title(f"{s}, {how}" + (f" (precision {100 * target:.1f}%)" if how != "own threshold" else ""))
    cb = fig.colorbar(im, ax=axs, shrink=0.5, location="right", pad=0.02); cb.set_label("recall minus r0's (points)"); cb.outline.set_visible(False)
    save(fig, figdir, "patterns.png")
    w("![recall per pattern](figures/patterns.png)\n")
    w("Numbers: recall (%), mean over the variant's runs; columns in leaderboard order. Colour: difference from r0's mean. "
      "Row labels: illicit txns / laundering attempts. Bottom row: every run cut at r0's mean precision on that split.\n")

    # ---- 5. B1 quick check
    w("## 5. B1 quick check: disjoint minus shared evaluation of the same weights\n")
    w("Each run's paper-protocol checkpoint re-scored 3× per mode; the table gives disjoint − shared (mean over passes), "
      "averaged over the variant's runs (range across runs in brackets). For variants trained disjoint (B1), the shared "
      "pass scores a model in a setting it never trained in, so their large differences are not a gain from disjoint "
      "evaluation; compare them in the disjoint-evaluation table below.\n")
    rows, crow = [], []
    rng_s = lambda xs: f"{np.mean(xs):+.2f}" + (f" ({min(xs):+.1f} to {max(xs):+.1f})" if len(xs) > 1 else "")
    for v in order:
        dd, dc = [], []
        for m in V[v]["members"]:
            qc = runs[m]["qc"]
            if not qc or not {"shared", "disjoint"} <= set(qc["modes"]): continue
            t = pd.DataFrame(qc["f1"]); t["mode"] = t["pass"].str.split("#").str[0]; g = t.groupby(["split", "rule", "mode"]).F1.mean()
            dd.append({(s, r_): g[(s, r_, "disjoint")] - g[(s, r_, "shared")] for s in SPLITS for r_ in ("@0.5", "tuned")})
            c = pd.DataFrame(qc["contamination"]); c["mode"] = c["pass"].str.split("#").str[0]; gc = c.groupby(["split", "group", "mode"]).recall.mean()
            dc.append({(s, gr): gc[(s, gr, "disjoint")] - gc[(s, gr, "shared")] for s in SPLITS for gr in ("contaminated", "clean")})
        if not dd: continue
        rows.append({"variant": v, "runs": len(dd), **{f"{s} {r_}": rng_s([x[(s, r_)] for x in dd]) for s in SPLITS for r_ in ("@0.5", "tuned")}})
        crow.append({"variant": v, "runs": len(dc), **{f"{s} {gr}": rng_s([x[(s, gr)] for x in dc]) for s in SPLITS for gr in ("contaminated", "clean")}})
    w("F1 difference (points):\n"); w(md_table(rows) + "\n")
    w("Recall difference at 0.5 (points), split by whether an illicit seed shares an account with another seed of its evaluation batch:\n")
    w(md_table(crow) + "\n")
    log("disjoint-evaluation scores")
    dprob = {}                                  # run -> {split: mean probability over its disjoint passes}
    for m, r in runs.items():
        f = os.path.join(a.outputs, m, "eval_ckpt", "probs.npz")
        if r["qc"] and "disjoint" in r["qc"]["modes"] and os.path.exists(f):
            z = np.load(f); n_ = r["qc"]["modes"].count("disjoint")
            dprob[m] = {s: np.mean([z[f"disjoint#{i}_{s}"] for i in range(1, n_ + 1)], 0) for s in SPLITS}
    dvar = [v for v in order if any(m in dprob for m in V[v]["members"])]
    dsc, dpred = {}, {s: {} for s in SPLITS}
    for v in dvar:
        ms = [m for m in V[v]["members"] if m in dprob]
        for k, ps in [(m, dprob[m]) for m in ms] + ([(f"ens:{v}", {s: np.mean([dprob[m][s] for m in ms], 0) for s in SPLITS})] if len(ms) > 1 else []):
            t_ = E.best_threshold(Y["val"], ps["val"])[0]
            for s in SPLITS: dpred[s][k] = ps[s] >= t_; dsc[(k, s)] = counts(Y[s], dpred[s][k])["F1"]
    dboot = E.bootstrap_f1(Y["val"], dpred["val"], CL["val"], a.n_boot, a.seed)
    dms = lambda v: [m for m in V[v]["members"] if m in dprob]
    dmean = lambda v: np.mean([dsc[(m, "val")] for m in dms(v)]); dbm = lambda v: np.mean([dboot[m] for m in dms(v)], 0)
    rows = []
    for v in dvar:
        ms = dms(v); multi = len(ms) > 1; both = multi and LEAD in dvar and len(dms(LEAD)) > 1
        rows.append({"variant": v, "change vs r0": V[v]["desc"], "runs": len(ms), "val F1, runs": msd([dsc[(m, "val")] for m in ms]),
                     f"Δ vs {LEAD}, runs": "" if v == LEAD or LEAD not in dvar else
                     f"{dmean(v) - dmean(LEAD):+.2f} {dci_s((dbm(v) - dbm(LEAD)) * 100)}",
                     "val F1, ensemble": f2(dsc[(f"ens:{v}", "val")]) if multi else "",
                     f"Δ vs {LEAD}, ensembles": "" if v == LEAD or not both else
                     f"{dsc[(f'ens:{v}', 'val')] - dsc[(f'ens:{LEAD}', 'val')]:+.2f} {dci_s((dboot[f'ens:{v}'] - dboot[f'ens:{LEAD}']) * 100)}",
                     "test F1, runs": msd([dsc[(m, "test")] for m in ms]), "test F1, ensemble": f2(dsc[(f"ens:{v}", "test")]) if multi else ""})
    w(f"**Scores with disjoint evaluation**, so B1 and the rest are compared on the same footing. Paper-protocol checkpoints; "
      f"each run's probabilities averaged over its disjoint passes, thresholded at the value best on val. Ensemble: the mean "
      f"over the variant's runs. Δ (val): mean over runs minus {LEAD}'s mean, and ensemble minus {LEAD}'s ensemble, "
      f"with paired bootstrap intervals.\n")
    w(md_table(rows) + "\n")

    # ---- 6. seed ensembles and overlap
    log("ensembles and overlap")
    w("## 6. Seed ensembles and overlap between runs\n")
    w("Seed ensemble: the mean of a variant's run probabilities (our-protocol epochs), thresholded at the value best on val.\n")
    rows = []
    for v in ens:
        k, b = (f"ens:{v}", "ours"), (f"ens:{BASE}", "ours")
        rows.append({"variant": v, "runs": len(mem(v, "ours")), "val F1, single runs": msd([P["val"][(m, "ours")]["F1"] for m in mem(v, "ours")]),
                     "val F1, ensemble": f2(P["val"][k]["F1"]), "test F1, single runs": msd([P["test"][(m, "ours")]["F1"] for m in mem(v, "ours")]),
                     "test F1, ensemble": f"{P['test'][k]['F1']:.2f} {ci_s(bf1['test'][k] * 100)}",
                     "test AP, ensemble": f1_(100 * ap["test"][k]),
                     f"Δ test vs {BASE} ensemble": "" if v == BASE or b not in P["test"] else
                     f"{P['test'][k]['F1'] - P['test'][b]['F1']:+.2f} {dci_s((bf1['test'][k] - bf1['test'][b]) * 100)}"})
    w(md_table(rows) + "\n")
    sl_runs = [m for v in shortlist for m in mem(v, "ours")]
    fig, axs = plt.subplots(1, 2, figsize=(3 + 0.95 * len(sl_runs) * 2, 0.6 * len(sl_runs) + 1.6))
    for ax, s in zip(axs, SPLITS):
        J = np.array([[(pred[s][(a_, "ours")] & pred[s][(b_, "ours")]).sum() / max((pred[s][(a_, "ours")] | pred[s][(b_, "ours")]).sum(), 1)
                       for b_ in sl_runs] for a_ in sl_runs])
        heat(ax, J, J, sl_runs, sl_runs, SEQ, 0.4, 1, lambda v_: f"{v_:.2f}"); ax.set_title(f"{s}: overlap of flagged sets (Jaccard)")
    fig.tight_layout(); save(fig, figdir, "overlap.png")
    w("![overlap](figures/overlap.png)\n")
    w("Shortlisted runs (our-protocol epochs, own thresholds), grouped by variant: the blocks along the diagonal compare seeds of one variant.\n")
    votes = {s: sum(pred[s][(m, "ours")].astype(np.int32) for m in sl_runs) for s in SPLITS}
    rows = [{"caught by": f"{k_} of {len(sl_runs)} runs", **{f"{s} illicit": num(int((votes[s][Y[s]] == k_).sum())) for s in SPLITS},
             **{f"{s} %": f1_(100 * (votes[s][Y[s]] == k_).mean()) for s in SPLITS}}
            for k_ in range(len(sl_runs) + 1)]
    w("Illicit txns by how many of the shortlisted runs flag them:\n"); w(md_table(rows) + "\n")

    # ---- 7. data
    w("## 7. Data: illicit transactions per split\n")
    rows = []
    for s, ix in rng_.items():
        yy, at = y[ix], d["attempt"][ix]
        rows.append({"split": s, "txns": num(len(ix)), "illicit": num(int(yy.sum())), "illicit %": f"{100 * yy.mean():.3f}",
                     "attempts": num(len(np.unique(at[yy & (at >= 0)]))), "not in a pattern %": f1_(100 * cnt[s][NOT_IN] / max(yy.sum(), 1))})
    w(md_table(rows) + "\n")
    rows = [{"pattern": pn, **{f"{s} txns / attempts": f"{cnt[s][pn]} / {att[s][pn]}" if pn != NOT_IN else f"{cnt[s][pn]}" for s in rng_}}
            for pn in pnames]
    w(md_table(rows) + "\n")

    # ---- appendix: runs
    w("## Appendix A. Runs\n")
    rows = []
    for v in order + pending:
        for m in V[v]["members"]:
            r, mt = runs[m], runs[m]["metrics"]
            rows.append({"run": m, "variant": v, "seed": r["seed"] if not (m != v and r["seed"] == runs[v]["seed"]) else f"{r['seed']} (rerun)",
                         "status": r["status"], "train s/epoch": f"{np.median([x['train_s'] for x in mt]):.0f}" if mt else "",
                         "total s/epoch": f"{np.median([x['total_s'] for x in mt]):.0f}" if mt else "",
                         "peak GPU GB": f"{max(x['peak_gpu_gb'] for x in mt):.1f}" if mt else ""})
    w(md_table(rows) + "\n")
    c0 = runs[BASE]["cfg"]
    w(f"Shared settings: {c0['epochs']} epochs, batch {c0['batch_size']}, hidden {c0['hidden']}, lr {c0['lr']}, w_ce2 {c0['w_ce2']}, "
      f"fan {c0['fan']}, ego {c0['ego']}. Times are per epoch on the GPU each run used (RTX 6000 or V100), so compare them only roughly.\n")

    # ---- appendix: per-run metrics
    w("## Appendix B. Per-run metrics\n")
    for s in SPLITS:
        w(f"**{s}: thresholded**\n")
        rows = []
        for pr in ("ours", "paper"):
            for v in order:
                for m in mem(v, pr):
                    k = (m, pr); c = P[s][k]
                    rows.append({"run": m, "variant": v, "protocol": pr, "epoch": runs[m]["epoch"][pr], "thr": f2(thr[k]), "F1": f2(c["F1"]),
                                 "95% CI": ci_s(bf1[s][k] * 100), "P": f1_(c["P"]), "R": f1_(c["R"]), "flagged": num(c["flagged"]),
                                 "TP": num(c["TP"]), "FP": num(c["FP"]), "FN": num(c["FN"])})
        w(md_table(rows) + "\n")
        w(f"**{s}: threshold-free** (AP = average precision; R@P80 = best recall with precision ≥ 80%; best F1 = at the threshold "
          "best on this split, an upper bound on test)\n")
        rows = []
        for v in order:
            for m in mem(v, "ours"):
                k = (m, "ours"); c = cs[s][k]
                rows.append({"run": m, "variant": v, "AP (ours epoch)": f1_(100 * ap[s][k]), "95% CI": ci_s(bap[s][k] * 100),
                             "AP (paper epoch)": f1_(100 * ap[s][(m, "paper")]) if (m, "paper") in ap[s] else "",
                             "ROC-AUC": f"{c['ROC-AUC']:.4f}", "R@P80": f1_(c["R@P80"]), "P@R70": f1_(c["P@R70"]),
                             "best F1": f1_(c["best F1"]), "at thr": f2(c["best thr"])})
        w(md_table(rows) + "\n")

    path = os.path.join(a.out, "report.md")
    with open(path, "w") as f: f.write("\n".join(md))
    log(f"wrote {path} and {figdir}/")


if __name__ == "__main__":
    main()
