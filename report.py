#!/usr/bin/env python
"""Consolidated metrics for every run so far: writes reports/report.md and its figures (reports/figures/*.png).

  python report.py                       # every full-data run in outputs/ (smoke and 1-epoch timing runs are skipped)
  python report.py --runs r0 b2 c1       # only these (r0, the baseline, is always needed)

Runs still training appear in the runs table and the training curves only. Figures use the epoch our protocol picks
(best val F1 at the val-tuned threshold); tables show both protocols. Intervals are the Poisson cluster bootstrap of
analyze.py (laundering attempts kept together, paired across runs) and cover the evaluation sample only.
Needs matplotlib. Run it on a compute node (it loads the full dataset): ~10 min.
"""
import argparse, glob, json, os, subprocess, time, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from sklearn.metrics import precision_recall_curve, roc_curve, roc_auc_score, average_precision_score
from aml import data as D, evaluate as E

warnings.filterwarnings("ignore", category=RuntimeWarning)
ORDER = ["r0", "b2", "c1", "wide", "deep", "c1_notime", "wide_b2", "deep_b2"]      # a run's colour follows its name
DASHED = {"c1_notime", "wide_b2", "deep_b2"}       # second-wave runs: dashed as well as their own colour (c1 vs c1_notime)
ls_of = lambda nm: (0, (4, 1.5)) if nm in DASHED else "-"
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SURF, INK, INK2, MUTED, GRID, AXIS, MID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#f0efec"
DIV = LinearSegmentedColormap.from_list("div", ["#e34948", MID, "#2a78d6"])
SEQ = LinearSegmentedColormap.from_list("seq", ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"])
PROTOS = {"paper": ("paper_protocol", "probs_best05.npz"), "ours": ("ours", "probs_best.npz")}
SPLITS = ("val", "test")
NOT_IN = "(illicit, not in a pattern)"
BASE = "r0"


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
    return {**{f"R@P{t}": 100 * R[P >= t / 100].max() for t in (70, 80, 90)},
            **{f"P@R{t}": 100 * P[R >= t / 100].max() for t in (60, 70, 80)},
            "ROC-AUC": roc_auc_score(yy, p), "best F1": 100 * f1[i], "best thr": T[i]}


def thr_at_precision(yy, p, target):        # threshold with the most recall among those with precision >= target
    P, R, T = precision_recall_curve(yy, p); ok = np.nonzero(P[:-1] >= target)[0]; return T[ok[np.argmax(R[ok])]]


def logit(p):
    p = np.clip(np.asarray(p, np.float64), 1e-7, 1 - 1e-7); return np.log(p) - np.log1p(-p)


# ---------------------------------------------------------------- output helpers
def md_table(rows, left=("run", "split", "protocol", "pattern", "rule", "group", "changes vs r0", "status", "ensemble",
                         "checkpoint", "caught by")):
    if not rows: return "_(none)_"
    cols = list(rows[0])
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" if c in left else "---:" for c in cols) + "|"]
    out += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    return "\n".join(out)


f2, f1_, pct = (lambda v: f"{v:.2f}"), (lambda v: f"{v:.1f}"), (lambda v: f"{v:.1f}")
ci_s = lambda a: "[{:.1f}, {:.1f}]".format(*E.ci(a))
dci_s = lambda a: "[{:+.1f}, {:+.1f}]".format(*E.ci(a))
num = lambda v: f"{v:,}"


def style():
    plt.rcParams.update({"figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID,
                         "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                         "axes.titlesize": 10, "axes.titlecolor": INK, "legend.frameon": False, "lines.linewidth": 1.5,
                         "font.family": "sans-serif", "axes.axisbelow": True})


def heat(ax, M, text, rows, cols, cmap, vmin, vmax, fmt):
    im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isnan(text[i, j]): continue
            rgb = np.array(cmap(np.clip((M[i, j] - vmin) / (vmax - vmin), 0, 1))[:3])
            ax.text(j, i, fmt(text[i, j]), ha="center", va="center", fontsize=8,
                    color="#ffffff" if rgb @ [0.2126, 0.7152, 0.0722] < 0.45 else INK)
    ax.set_xticks(range(len(cols)), cols, rotation=30, ha="right"); ax.set_yticks(range(len(rows)), rows)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True); ax.set_yticks(np.arange(-.5, len(rows)), minor=True)
    ax.grid(False); ax.grid(which="minor", color=SURF, linewidth=2); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    return im


def git_head():                         # compute nodes have no git: read .git directly
    try: return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except FileNotFoundError: pass
    head = open(".git/HEAD").read().strip()
    if not head.startswith("ref: "): return head[:7]
    ref = head[5:]
    if os.path.exists(os.path.join(".git", ref)): return open(os.path.join(".git", ref)).read()[:7]
    for line in open(".git/packed-refs"):
        if line.strip().endswith(ref): return line[:7]
    return "unknown"


# ---------------------------------------------------------------- runs
def discover(out_dir, names):
    if not names:
        names = []
        for f in sorted(glob.glob(os.path.join(out_dir, "*", "config.json"))):
            nm, cfg = os.path.basename(os.path.dirname(f)), json.load(open(f))
            if (nm.startswith(("smoke", "_")) or cfg.get("epochs", 0) <= 1 or cfg.get("max_edges")
                    or os.path.islink(os.path.dirname(f))): continue        # a symlinked folder is an alias of another run
            names.append(nm)
    names = [n for n in ORDER if n in names] + [n for n in names if n not in ORDER]
    if BASE not in names: raise SystemExit(f"the baseline {BASE} is needed")
    return names


def load_run(out_dir, name, ids):
    f = lambda x: os.path.join(out_dir, name, x)
    r = dict(name=name, cfg=json.load(open(f("config.json"))), probs={}, thr={}, epoch={})
    r["res"] = json.load(open(f("results.json"))) if os.path.exists(f("results.json")) else {}
    r["metrics"] = [json.loads(l) for l in open(f("metrics.jsonl"))] if os.path.exists(f("metrics.jsonl")) else []
    for pr, (key, fn) in PROTOS.items():
        if key in r["res"] and os.path.exists(f(fn)):
            z = np.load(f(fn))
            for s in SPLITS: assert np.array_equal(z[f"{s}_ids"], ids[s]), (name, fn, s)
            r["probs"][pr] = {s: z[f"{s}_prob"] for s in SPLITS}
            r["thr"][pr] = r["res"][key]["thr"] if pr == "ours" else 0.5
            r["epoch"][pr] = r["res"][key]["epoch"]; assert int(z["epoch"]) == r["epoch"][pr], (name, fn)
    r["status"] = ("done" if "ours" in r["probs"] else "done (round 1, paper protocol only)" if "paper" in r["probs"]
                   else f"training, {len(r['metrics'])}/{r['cfg']['epochs']} epochs")
    qc = f(os.path.join("eval_ckpt", "results.json")); r["qc"] = json.load(open(qc)) if os.path.exists(qc) else None
    return r


def changes(cfg, base):
    fmt = lambda v: " ".join(map(str, v)) if isinstance(v, list) else ("on" if v else "off") if isinstance(v, bool) else str(v)
    dflt = {"recency": False, "entity": False, "entity_fan": 10}
    out = [f"{k} {fmt(cfg.get(k, dflt.get(k)))}" for k in dict.fromkeys([*base, *cfg]) if k != "snap"
           and cfg.get(k, dflt.get(k)) != base.get(k, dflt.get(k))]
    return ", ".join(out) or "(baseline)"


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="*", help="run names in outputs/ (default: every full-data run)")
    p.add_argument("--outputs", default="outputs"); p.add_argument("--out", default="reports")
    p.add_argument("--n-boot", type=int, default=1000); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--data", default="data"); p.add_argument("--cache", default="cache")
    a = p.parse_args()
    t0 = time.time(); log = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)
    figdir = os.path.join(a.out, "figures"); os.makedirs(figdir, exist_ok=True); style()

    d = D.load(a.data, "HI-Small", None, a.cache)
    y = d["y"].astype(bool); n_all = len(y)
    ids = {"val": np.arange(d["n_tr"], d["n_trval"]), "test": np.arange(d["n_trval"], n_all)}
    Y = {s: y[ids[s]] for s in SPLITS}; CL = {s: E.clusters(d["attempt"][ids[s]]) for s in SPLITS}
    names = discover(a.outputs, a.runs)
    runs = {nm: load_run(a.outputs, nm, ids) for nm in names}
    if "ours" not in runs[BASE]["probs"]: raise SystemExit(f"{BASE} has no probs_best.npz")
    done = [nm for nm in names if "ours" in runs[nm]["probs"]]               # figures use these, at our-protocol epochs
    curves = [nm for nm in names if "ours" in runs[nm]["probs"] or not runs[nm]["probs"]]   # training-curve runs
    scored = [(nm, pr) for nm in names for pr in PROTOS if pr in runs[nm]["probs"]]
    color = {nm: PALETTE[i] for i, nm in enumerate(ORDER)}
    free = [c for c in PALETTE if c not in {color[n] for n in curves if n in color}]
    for nm in curves:
        if nm not in color:
            if not free: raise SystemExit("more than 8 runs to draw: pick runs with --runs")
            color[nm] = free.pop(0)
    log("runs: " + ", ".join(f"{n} [{runs[n]['status']}]" for n in names))

    # ---- predictions, ensembles of the finished runs (our-protocol epochs)
    score = {s: {(nm, pr): runs[nm]["probs"][pr][s] for nm, pr in scored} for s in SPLITS}
    thr = {(nm, pr): runs[nm]["thr"][pr] for nm, pr in scored}
    stack = {s: np.stack([runs[nm]["probs"]["ours"][s] for nm in done]).astype(np.float64) for s in SPLITS}
    ens = {"mean probability": {s: stack[s].mean(0) for s in SPLITS}, "mean logit": {s: logit(stack[s]).mean(0) for s in SPLITS}}
    for k, v in ens.items():
        key = (f"ens: {k}", "ours"); thr[key] = E.best_threshold(Y["val"], v["val"])[0]
        for s in SPLITS: score[s][key] = v[s]
    pred = {s: {k: v >= thr[k] for k, v in score[s].items()} for s in SPLITS}
    votes = {s: sum(pred[s][(nm, "ours")].astype(np.int32) for nm in done) for s in SPLITS}
    for s in SPLITS: pred[s][("ens: majority vote", "ours")] = 2 * votes[s] > len(done)
    ens_keys = [("ens: mean probability", "ours"), ("ens: mean logit", "ours"), ("ens: majority vote", "ours")]

    log("bootstrap F1"); bf1 = {s: E.bootstrap_f1(Y[s], pred[s], CL[s], a.n_boot, a.seed) for s in SPLITS}
    log("bootstrap AP"); ap, bap = {}, {}
    for s in SPLITS: ap[s], bap[s] = boot_ap(Y[s], score[s], CL[s], a.n_boot, a.seed); log(f"  {s} done")
    chk = average_precision_score(Y["test"], score["test"][(BASE, "ours")])
    assert abs(chk - ap["test"][(BASE, "ours")]) < 1e-6, (chk, ap["test"][(BASE, "ours")])
    log("curve statistics"); cs = {s: {k: curve_stats(Y[s], score[s][k]) for k in score[s]} for s in SPLITS}
    P = {s: {k: counts(Y[s], f) for k, f in pred[s].items()} for s in SPLITS}

    md = []
    w = md.append
    commit = git_head()
    nv, nt = int(Y["val"].sum()), int(Y["test"].sum())
    w("# Run metrics: IBM AML HI-Small\n")
    w(f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `report.py` at commit `{commit}`. "
      f"Val: {len(ids['val']):,} txns, {nv:,} illicit. Test: {len(ids['test']):,} txns, {nt:,} illicit.\n")
    w("**paper** = epoch with the best val F1 at 0.5, scored at 0.5 (Egressy et al.: Multi-PNA+EU "
      f"{E.PAPER['Multi-PNA+EU'][0]:.2f} ± {E.PAPER['Multi-PNA+EU'][1]:.2f} test F1, 5 seeds). "
      "**ours** = epoch with the best val F1 at its val-tuned threshold, scored at that threshold. "
      f"Intervals: 95% cluster bootstrap ({a.n_boot} resamples, paired across runs); they cover the evaluation sample, "
      "not training randomness (see §6). Δ is against r0 under the same protocol. Val F1 is the selection metric, so it is biased upward.\n")

    # ---- 1. runs
    w("## 1. Runs\n")
    rows = []
    for nm in names:
        r, m = runs[nm], runs[nm]["metrics"]
        rows.append({"run": nm, "changes vs r0": changes(r["cfg"], runs[BASE]["cfg"]) if nm != BASE else "(baseline)",
                     "status": r["status"],
                     "train s/epoch": f"{np.median([x['train_s'] for x in m]):.0f}" if m else "",
                     "total s/epoch": f"{np.median([x['total_s'] for x in m]):.0f}" if m else "",
                     "peak GPU GB": f"{max(x['peak_gpu_gb'] for x in m):.1f}" if m else ""})
    w(md_table(rows) + "\n")
    w(f"All runs: seed {runs[BASE]['cfg']['seed']}, {runs[BASE]['cfg']['epochs']} epochs, batch {runs[BASE]['cfg']['batch_size']}, "
      f"hidden {runs[BASE]['cfg']['hidden']}, w_ce2 {runs[BASE]['cfg']['w_ce2']}, ego {runs[BASE]['cfg']['ego']}.\n")

    # ---- 2. thresholded metrics
    w("## 2. F1, precision, recall\n")
    for pr in PROTOS:
        w(f"**{pr} protocol**\n")
        rows = []
        for s in SPLITS:
            for nm, pr_ in scored:
                if pr_ != pr: continue
                k = (nm, pr); c = P[s][k]; b = (BASE, pr) if nm != BASE else None
                rows.append({"split": s, "run": nm, "epoch": runs[nm]["epoch"][pr], "thr": f2(thr[k]),
                             "F1": f2(c["F1"]), "95% CI": ci_s(bf1[s][k] * 100), "P": f1_(c["P"]), "R": f1_(c["R"]),
                             "flagged": num(c["flagged"]), "TP": num(c["TP"]), "FP": num(c["FP"]), "FN": num(c["FN"]),
                             "ΔF1": f"{c['F1'] - P[s][b]['F1']:+.2f}" if b else "",
                             "Δ 95% CI": dci_s((bf1[s][k] - bf1[s][b]) * 100) if b else "",
                             "P(better)": f"{((bf1[s][k] - bf1[s][b]) > 0).mean():.2f}" if b else ""})
        w(md_table(rows) + "\n")

    # ---- 3. threshold-free
    w("## 3. Threshold-free metrics\n")
    w("AP = average precision (area under the precision-recall curve). R@P80 = best recall with precision ≥ 80%. "
      "Best F1 = F1 at the threshold that is best on that split (an upper bound on test).\n")
    for s in SPLITS:
        w(f"**{s}**\n")
        rows = []
        for nm, pr in scored:
            k = (nm, pr); c = cs[s][k]; b = (BASE, pr) if nm != BASE else None
            rows.append({"run": nm, "protocol": f"{pr} (ep {runs[nm]['epoch'][pr]})", "AP": f1_(100 * ap[s][k]),
                         "95% CI": ci_s(bap[s][k] * 100),
                         "ΔAP": f"{100 * (ap[s][k] - ap[s][b]):+.1f}" if b else "",
                         "Δ 95% CI": dci_s((bap[s][k] - bap[s][b]) * 100) if b else "",
                         "ROC-AUC": f"{c['ROC-AUC']:.4f}",
                         **{t: f1_(c[t]) for t in ("R@P70", "R@P80", "R@P90", "P@R60", "P@R70", "P@R80")},
                         "best F1": f1_(c["best F1"]), "at thr": f2(c["best thr"])})
        w(md_table(rows) + "\n")

    # ---- 4. figures
    log("figures")
    w("## 4. Curves (our-protocol epochs)\n")
    leg_runs = lambda: [Line2D([], [], color=color[nm], ls=ls_of(nm), label=nm) for nm in done]
    # PR
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, s in zip(axs, SPLITS):
        for f in (0.5, 0.6, 0.7, 0.8):
            r_ = np.linspace(f / (2 - f) + 1e-4, 1, 200); ax.plot(r_, f * r_ / (2 * r_ - f), color=GRID, lw=0.8, zorder=0)
            ax.text(0.895, f * 0.895 / (2 * 0.895 - f), f"F1 {f:.1f}", color=MUTED, fontsize=7, va="bottom", ha="right")
        for nm in done:
            k = (nm, "ours"); pp, rr, _ = precision_recall_curve(Y[s], score[s][k])
            keep = np.r_[True, rr[1:] != rr[:-1]] | np.r_[rr[1:] != rr[:-1], True]
            ax.plot(rr[keep], pp[keep], color=color[nm], ls=ls_of(nm), lw=1.5)
            c, c5 = P[s][k], counts(Y[s], score[s][k] >= 0.5)
            ax.plot(c["R"] / 100, c["P"] / 100, "o", ms=7, color=color[nm], mec=SURF, mew=1.5, zorder=5)
            ax.plot(c5["R"] / 100, c5["P"] / 100, "o", ms=7, mfc=SURF, mec=color[nm], mew=1.5, zorder=5)
        ax.set(xlim=(0.3, 0.9), ylim=(0.2, 1.0), xlabel="recall", ylabel="precision", title=f"{s}: precision-recall (zoomed)")
    marks = [Line2D([], [], ls="", marker="o", ms=7, color=INK2, mec=SURF, label="val-tuned threshold"),
             Line2D([], [], ls="", marker="o", ms=7, mfc=SURF, mec=INK2, label="threshold 0.5")]
    fig.legend(handles=leg_runs() + marks, loc="lower center", ncol=len(done) + 2, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(figdir, "pr.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![precision-recall](figures/pr.png)\n")
    w("Filled dot: the val-tuned threshold. Hollow: 0.5. Grey arcs: equal F1.\n")
    # ROC
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, s in zip(axs, SPLITS):
        for nm in done:
            fpr, tpr, _ = roc_curve(Y[s], score[s][(nm, "ours")])
            ax.plot(fpr, tpr, color=color[nm], ls=ls_of(nm), label=f"{nm} (AUC {cs[s][(nm, 'ours')]['ROC-AUC']:.4f})")
        ax.set_xscale("log"); ax.set(xlim=(1e-6, 1), ylim=(0, 1), xlabel="false-positive rate (log)", ylabel="recall (TPR)",
                                     title=f"{s}: ROC"); ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "roc.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![ROC](figures/roc.png)\n")
    w("Log x-axis: at 0.1% illicit every linear ROC sits in the top-left corner.\n")
    # F1 vs threshold
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    grid = 1 / (1 + np.exp(-np.linspace(logit(0.01), logit(0.99995), 1500)))
    for ax, s in zip(axs, SPLITS):
        ax.axvline(0.5, color=AXIS, lw=0.8)
        for nm in done:
            k = (nm, "ours"); pp, rr, tt = precision_recall_curve(Y[s], score[s][k])
            f1 = 2 * pp * rr / np.clip(pp + rr, 1e-12, None); i = np.clip(np.searchsorted(tt, grid), 0, len(tt) - 1)
            ax.plot(tt[i], 100 * f1[i], color=color[nm], ls=ls_of(nm))
            ax.plot(thr[k], P[s][k]["F1"], "o", ms=7, color=color[nm], mec=SURF, mew=1.5, zorder=5)
        ax.set_xscale("logit"); ax.set(xlim=(0.01, 0.99995), ylim=(0, 85), xlabel="threshold (logit scale)", ylabel="F1 (%)",
                                       title=f"{s}: F1 vs threshold")
    fig.legend(handles=leg_runs() + marks[:1], loc="lower center", ncol=len(done) + 1, bbox_to_anchor=(0.5, -0.05))
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(os.path.join(figdir, "f1_threshold.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![F1 vs threshold](figures/f1_threshold.png)\n")
    w("Dot: each run's val-tuned threshold. On test, the dot's distance below the curve's peak is what the threshold transfer costs.\n")
    # training curves
    panels = [("loss", lambda m: m["loss"], None), ("train F1 (%)", lambda m: 100 * m["train_f1"], None),
              ("val F1, tuned threshold (%)", lambda m: 100 * m["val"]["f1"], "ours"),
              ("val F1 at 0.5 (%)", lambda m: 100 * m["val_05"]["f1"], "paper"),
              ("test F1, val-tuned threshold (%)", lambda m: 100 * m["test"]["f1"], "ours"),
              ("test F1 at 0.5 (%)", lambda m: 100 * m["test_05"]["f1"], "paper")]
    fig, axs = plt.subplots(2, 3, figsize=(13, 7)); axs = axs.ravel()
    for ax, (title, get, pr) in zip(axs, panels):
        for nm in curves:
            m = runs[nm]["metrics"]
            if not m: continue
            ep = [x["epoch"] for x in m]; v = [get(x) for x in m]
            ax.plot(ep, v, color=color[nm], ls=ls_of(nm), lw=1.5, alpha=1 if runs[nm]["probs"] else 0.55)
            if pr and pr in runs[nm]["epoch"]:
                e = runs[nm]["epoch"][pr]; ax.plot(e, v[ep.index(e)], "o", ms=6, color=color[nm], mec=SURF, mew=1.2, zorder=5)
        ax.set(title=title, xlabel="epoch")
    hand = [Line2D([], [], color=color[nm], ls=ls_of(nm), alpha=1 if runs[nm]["probs"] else 0.55,
                   label=nm + ("" if runs[nm]["probs"] else " (training)")) for nm in curves if runs[nm]["metrics"]]
    fig.legend(handles=hand, loc="lower center", ncol=len(hand), bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(figdir, "training.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![training curves](figures/training.png)\n")
    w("Dots: the epoch each protocol picked (ours on the tuned-threshold panels, paper on the 0.5 panels). Faded lines: still training.\n")
    # score distributions
    bins = np.linspace(logit(0.0) - 0.25, logit(1.0) + 0.25, 131); ticks = [1e-4, 0.01, 0.5, 0.99, 0.9999]
    fig, axs = plt.subplots(len(done), 2, figsize=(11, 1.7 * len(done) + 0.6), sharex=True, squeeze=False)
    for i, nm in enumerate(done):
        for j, s in enumerate(SPLITS):
            ax = axs[i, j]; z = logit(score[s][(nm, "ours")])
            for cls, col, lab in ((~Y[s], MUTED, "licit"), (Y[s], color[nm], "illicit")):
                ax.stairs(np.histogram(z[cls], bins)[0] / cls.sum(), bins, color=col, lw=1.3, label=lab)
            ax.axvline(logit(thr[(nm, "ours")]), color=INK, lw=0.8)
            ax.set_yscale("log"); ax.set_ylim(1e-6, 1)
            if j == 0: ax.set_ylabel(nm, color=INK, fontsize=10)
            if i == 0: ax.set_title(f"{s}: score distribution (share of class per bin)")
            ax.legend(loc="upper left", fontsize=7, ncol=2)
    for ax in axs[-1]:
        ax.set_xticks([float(logit(0.0))] + logit(ticks).tolist() + [float(logit(1.0))], ["0"] + [str(t) for t in ticks] + ["1"]); ax.set_xlabel("predicted probability (logit scale)")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "scores.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![score distributions](figures/scores.png)\n")
    w("Black line: the val-tuned threshold. The end bins hold scores saturated at 0 or 1 in float32.\n")

    # ---- 5. patterns
    log("patterns")
    w("## 5. Recall per laundering pattern (our-protocol epochs)\n")
    pnames = list(d["pattern_names"]) + [NOT_IN]
    att = {s: {} for s in ("train", "val", "test")}; cnt = {s: {} for s in att}
    rng_ = {"train": np.arange(0, d["n_tr"]), **ids}
    for s, ix in rng_.items():
        code, at, yy = d["pattern"][ix], d["attempt"][ix], y[ix]
        nm_ = np.where(code >= 0, d["pattern_names"][np.maximum(code, 0)], NOT_IN)
        for pn in pnames:
            m = yy & (nm_ == pn); cnt[s][pn] = int(m.sum()); att[s][pn] = len(np.unique(at[m & (at >= 0)]))
    fig, axs = plt.subplots(2, 2, figsize=(4 + 1.1 * len(done) * 2, 9.5), layout="constrained")
    for row, how in enumerate(("own threshold", "matched precision")):
        for col, s in enumerate(SPLITS):
            target = P[s][(BASE, "ours")]["P"] / 100; R_ = np.full((len(pnames), len(done)), np.nan)
            for j, nm in enumerate(done):
                sc = score[s][(nm, "ours")]
                f = pred[s][(nm, "ours")] if how == "own threshold" else sc >= thr_at_precision(Y[s], sc, target)
                pr_ = E.pattern_recall(d, ids[s], f)["recall"] * 100
                R_[:, j] = [pr_.get(pn, np.nan) for pn in pnames]
            lab = [f"{pn} ({cnt[s][pn]} / {att[s][pn]})" if pn != NOT_IN else f"not in a pattern ({cnt[s][pn]})" for pn in pnames]
            im = heat(axs[row, col], R_ - R_[:, [0]], R_, lab, done, DIV, -25, 25, lambda v: f"{v:.0f}")
            axs[row, col].set_title(f"{s}, {how}" + (f" (precision {100 * target:.1f}%)" if how != "own threshold" else ""))
    cb = fig.colorbar(im, ax=axs, shrink=0.5, location="right", pad=0.02); cb.set_label("recall minus r0's (points)"); cb.outline.set_visible(False)
    fig.savefig(os.path.join(figdir, "patterns.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![recall per pattern](figures/patterns.png)\n")
    w("Numbers: recall (%). Colour: difference from r0. Row labels: illicit txns / laundering attempts. "
      "Bottom row: every run cut at r0's precision on that split, so recall is compared at equal precision.\n")

    # ---- 6. reruns
    w("## 6. Rerun variation: b2 vs b2_shared (same settings and seed)\n")
    if "b2" in runs and "b2_shared" in runs and runs["b2_shared"]["metrics"]:
        rows = []
        for nm in ("b2_shared", "b2"):
            k = (nm, "paper")
            rows.append({"run": nm, "epoch": runs[nm]["epoch"]["paper"], "val F1": f2(P["val"][k]["F1"]),
                         "test F1": f2(P["test"][k]["F1"]), "test P": f1_(P["test"][k]["P"]), "test R": f1_(P["test"][k]["R"]),
                         "val AP": f1_(100 * ap["val"][k]), "test AP": f1_(100 * ap["test"][k])})
        w("Paper protocol (b2_shared predates our protocol's saved epoch):\n")
        w(md_table(rows) + "\n")
        fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
        for ax, (title, get, pr) in zip(axs, [panels[2], panels[3], panels[5]]):
            for nm, col in (("b2_shared", MUTED), ("b2", color["b2"])):
                m = runs[nm]["metrics"]; ep = [x["epoch"] for x in m]; v = [get(x) for x in m]
                ax.plot(ep, v, color=col, label=nm)
                if pr in runs[nm]["epoch"]:
                    e = runs[nm]["epoch"][pr]; ax.plot(e, v[ep.index(e)], "o", ms=6, color=col, mec=SURF, mew=1.2, zorder=5)
            ax.set(title=title, xlabel="epoch")
        axs[0].legend(loc="lower right")
        fig.tight_layout(); fig.savefig(os.path.join(figdir, "rerun.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
        w("![rerun](figures/rerun.png)\n")
    else:
        w("_(needs both b2 and b2_shared)_\n")

    # ---- 7. B1 quick check
    w("## 7. B1 quick check: shared vs disjoint evaluation of a trained checkpoint\n")
    w("Same weights re-scored 3× per mode (sampling differs per pass): mean ± std over passes. Checkpoint = the paper-protocol epoch.\n")
    rows, crow = [], []
    for nm in names:
        qc = runs[nm]["qc"]
        if not qc: continue
        t = pd.DataFrame(qc["f1"]); t["mode"] = t["pass"].str.split("#").str[0]
        g = t.groupby(["split", "rule", "mode"]).F1.agg(["mean", "std"])
        for s in SPLITS:
            for rule in ("@0.5", "tuned"):
                sh, dj = g.loc[(s, rule, "shared")], g.loc[(s, rule, "disjoint")]
                rows.append({"run": nm, "checkpoint": f"{qc['ckpt']} (ep {qc['epoch']})", "split": s, "rule": rule,
                             "shared F1": f"{sh['mean']:.2f} ± {sh['std']:.2f}", "disjoint F1": f"{dj['mean']:.2f} ± {dj['std']:.2f}",
                             "Δ": f"{dj['mean'] - sh['mean']:+.2f}"})
        c = pd.DataFrame(qc["contamination"]); c["mode"] = c["pass"].str.split("#").str[0]
        g = c.groupby(["split", "group", "mode"])[["illicit", "recall", "precision"]].mean()
        for s in SPLITS:
            for grp in ("contaminated", "clean"):
                sh, dj = g.loc[(s, grp, "shared")], g.loc[(s, grp, "disjoint")]
                crow.append({"run": nm, "split": s, "group": grp, "illicit": int(sh["illicit"]),
                             "recall shared": f1_(sh["recall"]), "recall disjoint": f1_(dj["recall"]),
                             "Δ recall": f"{dj['recall'] - sh['recall']:+.1f}",
                             "precision shared": f1_(sh["precision"]), "precision disjoint": f1_(dj["precision"])})
    w(md_table(rows) + "\n")
    w("At 0.5, by contamination (an illicit seed is contaminated if it shares an account with another seed of its evaluation batch):\n")
    w(md_table(crow) + "\n")

    # ---- 8. data
    w("## 8. Data: illicit transactions per split\n")
    rows = []
    for s, ix in rng_.items():
        yy, at = y[ix], d["attempt"][ix]
        rows.append({"split": s, "txns": num(len(ix)), "illicit": num(int(yy.sum())), "illicit %": f"{100 * yy.mean():.3f}",
                     "attempts": num(len(np.unique(at[yy & (at >= 0)]))),
                     "not in a pattern %": f1_(100 * cnt[s][NOT_IN] / max(yy.sum(), 1))})
    w(md_table(rows) + "\n")
    rows = [{"pattern": pn, **{f"{s} txns / attempts": f"{cnt[s][pn]} / {att[s][pn]}" if pn != NOT_IN else f"{cnt[s][pn]}"
                               for s in rng_}} for pn in pnames]
    w(md_table(rows) + "\n")

    # ---- 9. overlap and ensembles
    log("overlap")
    w(f"## 9. Overlap between runs and ensembles (our-protocol epochs; runs: {', '.join(done)})\n")
    fig, axs = plt.subplots(1, 2, figsize=(2.5 + 1.6 * len(done), 0.9 * len(done) + 1.2))
    for ax, s in zip(axs, SPLITS):
        J = np.array([[(pred[s][(a_, "ours")] & pred[s][(b_, "ours")]).sum() / max((pred[s][(a_, "ours")] | pred[s][(b_, "ours")]).sum(), 1)
                       for b_ in done] for a_ in done])
        heat(ax, J, J, done, done, SEQ, 0.4, 1, lambda v: f"{v:.2f}"); ax.set_title(f"{s}: overlap of flagged sets (Jaccard)")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "overlap.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    w("![overlap](figures/overlap.png)\n")
    rows = []
    for k_ in range(len(done) + 1):
        rows.append({"caught by": f"{k_} of {len(done)} runs",
                     **{f"{s} illicit": num(int((votes[s][Y[s]] == k_).sum())) for s in SPLITS},
                     **{f"{s} %": f1_(100 * (votes[s][Y[s]] == k_).mean()) for s in SPLITS}})
    w("Illicit txns by how many runs flag them:\n"); w(md_table(rows) + "\n")
    rows = []
    for nm in done:
        r_ = {"run": nm}
        for s in SPLITS:
            f = pred[s][(nm, "ours")] & Y[s]
            r_[f"{s} TP"] = num(int(f.sum())); r_[f"{s} only this run"] = num(int((f & (votes[s] == 1)).sum()))
            r_[f"{s} missed, caught by another"] = num(int((~pred[s][(nm, 'ours')] & Y[s] & (votes[s] > 0)).sum()))
        rows.append(r_)
    w(md_table(rows) + "\n")
    w("Ensembles of the runs above, threshold tuned on val (majority vote: flagged by more than half the runs):\n")
    rows = []
    for k in [(BASE, "ours")] + ens_keys:
        b = (BASE, "ours") if k[0] != BASE else None; has = k in score["test"]
        rows.append({"ensemble": k[0].replace("ens: ", "") if b else f"{BASE} (single run)",
                     "thr": f2(thr[k]) if k in thr else "", "val F1": f2(P["val"][k]["F1"]),
                     "val AP": f1_(100 * ap["val"][k]) if has else "", "test F1": f2(P["test"][k]["F1"]),
                     "95% CI": ci_s(bf1["test"][k] * 100), "test P": f1_(P["test"][k]["P"]), "test R": f1_(P["test"][k]["R"]),
                     "test AP": f1_(100 * ap["test"][k]) if has else "",
                     "ΔF1 test": f"{P['test'][k]['F1'] - P['test'][b]['F1']:+.2f}" if b else "",
                     "Δ 95% CI": dci_s((bf1["test"][k] - bf1["test"][b]) * 100) if b else "",
                     "ΔF1 val": f"{P['val'][k]['F1'] - P['val'][b]['F1']:+.2f}" if b else ""})
    w(md_table(rows) + "\n")

    path = os.path.join(a.out, "report.md")
    with open(path, "w") as f: f.write("\n".join(md))
    log(f"wrote {path} and {figdir}/")


if __name__ == "__main__":
    main()
