#!/usr/bin/env python
"""Train the node-only bipartite GNN on IBM AML (script version of multignn_bipartite_pyg_nodeonly.ipynb).

Defaults reproduce the notebook. Everything a run writes goes to OUT/RUN_NAME/:
  config.json    settings of the run (a checkpoint only resumes a run with identical settings)
  ckpt.pt        written every epoch; rerunning the same command resumes from it
  metrics.jsonl  one line per finished epoch
  results.json   both protocols, recall per laundering pattern
  probs_best05.npz, best05.pt   val/test probabilities and weights of the epoch with the best val F1 at threshold 0.5
                                (the paper's protocol, IMPROVEMENTS A1)
  probs_best.npz, best.pt       the same for the epoch with the best val F1 at its val-tuned threshold (our protocol)
Score and compare finished runs with analyze.py.

Examples:
  python train.py --run-name r0                                      # the notebook's model
  python train.py --run-name smoke --max-edges 200000 --epochs 2     # quick test
  python train.py --run-name b1b2 --ego disjoint --readout txn_acc
  python train.py --run-name c2 --entity                             # entity nodes (C2)
"""
import argparse, json, os, socket, sys, time, warnings
import numpy as np, pandas as pd
import torch, torch.nn as nn
from sklearn.metrics import f1_score
from tqdm.auto import tqdm

warnings.filterwarnings("ignore", message=".*can be accelerated via the 'torch-scatter' package.*")
from aml import data as D, graph as G, model as M
from aml.evaluate import scores, best_threshold, pattern_recall

NOT_CFG = {"run_name", "data", "out", "cache", "resume", "workers"}     # settings that don't change the result
ADDED = {"recency": False, "entity": False, "entity_fan": 10,          # settings newer than some runs: their value in older configs
         "pair_feats": False, "window_feats": False, "calendar": False, "oop_weight": 1.0, "three_class": False,
         "parent_links": False, "direction": "none"}


def same_cfg(a, b):                         # compare configs, reading settings an older config lacks as their defaults
    return {**ADDED, **a} == {**ADDED, **b}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    io = p.add_argument_group("run and paths")
    io.add_argument("--run-name", required=True, help="outputs go to OUT/RUN_NAME/")
    io.add_argument("--data", default="data", help="folder with DATASET_Trans.csv, _Patterns.txt, _accounts.csv")
    io.add_argument("--dataset", default="HI-Small")
    io.add_argument("--out", default="outputs")
    io.add_argument("--cache", default="cache", help="preprocessed arrays, shared by all runs")
    io.add_argument("--no-resume", dest="resume", action="store_false", help="start over even if a checkpoint exists")
    io.add_argument("--workers", type=int, default=None, help="sampling processes (default: allocated CPUs - 1)")
    m = p.add_argument_group("model and features")
    m.add_argument("--fan", type=int, nargs="+", default=[25, 10], help="neighbours sampled per account-hop; layers = 2*len(fan)")
    m.add_argument("--agg", choices=["pna", "sum"], default="pna", help="aggregation at account nodes")
    m.add_argument("--ego", choices=G.EGO_MODES, default="shared",
                   help="ego flags: off | shared (one merged batch graph, as in Multi-GNN) | disjoint (per-seed subgraphs, B1)")
    m.add_argument("--readout", choices=["txn", "txn_acc"], default="txn", help="txn_acc: also read out the seed's two accounts (B2)")
    m.add_argument("--meta", action=argparse.BooleanOptionalAction, default=True, help="account-metadata txn features")
    m.add_argument("--time", action=argparse.BooleanOptionalAction, default=True, help="absolute timestamp as a txn feature")
    m.add_argument("--recency", action=argparse.BooleanOptionalAction, default=False,
                   help="C1: time since the sender's and receiver's previous txn and since the sender last received (earlier rows only)")
    m.add_argument("--entity", action=argparse.BooleanOptionalAction, default=False,
                   help="C2: entity nodes (account owners, from DATASET_accounts.csv) linked to their accounts")
    m.add_argument("--entity-fan", type=int, default=10, help="C2: accounts sampled per entity")
    m.add_argument("--pair-feats", action=argparse.BooleanOptionalAction, default=False,
                   help="txns of the same pair in the last day / week, time since the pair's previous txn, reverse txns in the last week")
    m.add_argument("--window-feats", action=argparse.BooleanOptionalAction, default=False,
                   help="per sender and receiver: txns, incoming and outgoing txns in the last hour / day / week, amount received in the last day")
    m.add_argument("--calendar", action=argparse.BooleanOptionalAction, default=False, help="hour of day (sin, cos) and weekday")
    m.add_argument("--parent-links", action=argparse.BooleanOptionalAction, default=False,
                   help="every sampled account->txn link also carries a message back (txn->account), as in a teammate's notebook")
    m.add_argument("--direction", choices=G.DIRECTIONS, default="none",
                   help="acc: separate message weights into accounts from txns closer to / farther from the seed (not with --entity)")
    t = p.add_argument_group("training")
    t.add_argument("--lr", type=float, default=0.006213)
    t.add_argument("--hidden", type=int, default=66)
    t.add_argument("--w-ce1", type=float, default=1.0, help="class weight, licit")
    t.add_argument("--w-ce2", type=float, default=6.275, help="class weight, illicit")
    t.add_argument("--oop-weight", type=float, default=1.0,
                   help="extra loss weight of illicit training txns outside every laundering pattern (uses the patterns file in training only)")
    t.add_argument("--three-class", action=argparse.BooleanOptionalAction, default=False,
                   help="train licit / in-pattern / out-of-pattern classes (patterns file in training only); P(illicit) = sum of the last two")
    t.add_argument("--dropout", type=float, default=0.105, help="dropout in the readout MLP")
    t.add_argument("--batch-size", type=int, default=1024, help="seeds per training batch; evaluation uses 2x")
    t.add_argument("--epochs", type=int, default=30, help="also the length of the cosine LR schedule")
    t.add_argument("--clip", type=float, default=1.0, help="gradient-norm clipping")
    t.add_argument("--seed", type=int, default=1)
    t.add_argument("--max-edges", type=int, default=None,
                   help="quick tests: keep every k-th transaction (at most N, all days kept, so the temporal split still works)")
    return p.parse_args(argv)


def forward(model, b, device):
    b = b.to(device); bs = b["txn"].batch_size
    return model(b.x_dict, b.edge_index_dict, bs, b.seed_acc, G.rev_flags(b)), b["txn"].y[:bs], b["txn"].n_id[:bs].cpu()


@torch.no_grad()
def evaluate(model, ld, device, logits=False):
    """P(illicit) and transaction ids (and, with logits=True, the log-odds of illicit, which unlike float32
    probabilities don't saturate at 1). With three classes, illicit = in-pattern or out-of-pattern."""
    model.eval(); probs, ids, lgs = [], [], []
    for b in ld:
        out, _, n_id = forward(model, b, device); out = out.float()
        probs.append(out.softmax(-1)[:, 1:].sum(-1).cpu()); ids.append(n_id)
        lgs.append((torch.logsumexp(out[:, 1:], -1) - out[:, 0]).cpu())
    res = torch.cat(probs).numpy(), torch.cat(ids).numpy()
    return (*res, torch.cat(lgs).numpy()) if logits else res


def save_atomic(write, path):               # a job killed mid-write never leaves a truncated file behind
    tmp = f"{path}.tmp"; write(tmp); os.replace(tmp, path)


def write_text(path, text):
    with open(path, "w") as f: f.write(text)


def main(argv=None):
    a = parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)
    ncpu = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)   # CPUs Slurm gave us, not the node's
    workers = a.workers if a.workers is not None else (0 if sys.platform == "darwin" else max(1, ncpu - 1))
    torch.set_num_threads(ncpu)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    run_dir = os.path.join(a.out, a.run_name); os.makedirs(run_dir, exist_ok=True)
    if a.entity and a.direction != "none": sys.exit("--direction doesn't count hops through entity nodes, so it can't be used with --entity")
    cfg = {k: v for k, v in vars(a).items() if k not in NOT_CFG}
    if a.entity: cfg["entity_version"] = D.ENTITY_VERSION     # C2 runs before v2 lack it (v1); a v1 checkpoint won't resume
    ck = os.path.join(run_dir, "ckpt.pt")
    print(f"run {a.run_name} | host {socket.gethostname()} | slurm job {os.environ.get('SLURM_JOB_ID', '-')} | "
          f"device {torch.cuda.get_device_name() if device.type == 'cuda' else 'cpu'} | cpus {ncpu} | workers {workers}")
    print("config:", json.dumps(cfg))
    st = torch.load(ck, map_location="cpu", weights_only=False) if a.resume and os.path.exists(ck) else None
    if st is not None and not same_cfg(st["cfg"], cfg):
        sys.exit(f"{ck} was written with different settings; use another --run-name, or --no-resume to overwrite it.\n"
                 f"  checkpoint: {json.dumps(st['cfg'])}\n  this run:   {json.dumps(cfg)}")

    # data and graphs
    t0 = time.time(); d = D.load(a.data, a.dataset, a.max_edges, a.cache)
    y, n_tr, n_trval = d["y"], d["n_tr"], d["n_trval"]; n_all = len(y)
    print(f"{n_all:,} transactions | {d['n_acc']:,} accounts | illicit: {y.sum():,} ({y.mean()*100:.3f}%) | "
          f"train {n_tr:,} | val {n_trval-n_tr:,} | test {n_all-n_trval:,} | loaded in {time.time()-t0:.0f}s")
    X = G.features(d, a.time, a.meta, a.recency, a.pair_feats, a.window_feats, a.calendar); Y = torch.from_numpy(y)
    ent = D.entities(a.data, d, a.dataset, a.max_edges, a.cache) if a.entity else None
    if ent is not None: print(f"entities: {ent['x'].shape[0]:,} owners of {d['n_acc']:,} accounts | entity inputs: {ent['x'].shape[1]}")
    graphs = {k: G.make_graph(X, Y, d["src"], d["dst"], d["n_acc"], n, ent) for k, n in (("tr", n_tr), ("val", n_trval), ("te", n_all))}
    grouped = a.three_class or a.oop_weight != 1.0
    if grouped:     # training txns only: 0 licit, 1 illicit in a laundering pattern, 2 illicit outside every pattern
        grp = (y + (y.astype(bool) & (d["pattern"] < 0))).astype(np.int64); graphs["tr"]["txn"].grp = torch.from_numpy(grp[:n_tr])
        print(f"training groups: {np.bincount(grp[:n_tr], minlength=3).tolist()} (licit, in-pattern, out-of-pattern)")
    print(graphs["tr"], "| transaction inputs:", X.shape[1])

    # loaders and model
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    mk = lambda g, lo, hi, train: G.make_loader(g, lo, hi, train, a.batch_size, a.fan, a.ego, workers, device.type == "cuda",
                                                a.entity_fan if a.entity else None, a.parent_links, a.direction)
    tr_ld, val_ld, te_ld = mk(graphs["tr"], 0, n_tr, True), mk(graphs["val"], n_tr, n_trval, False), mk(graphs["te"], n_trval, n_all, False)
    model = M.Net(a.hidden, 2 * len(a.fan), a.dropout, a.agg, a.readout, a.entity, 3 if a.three_class else 2, a.direction).to(device)
    b0 = next(iter(tr_ld)); G.check_batch(b0, y)
    with torch.no_grad(): model.eval(); forward(model, b0, device)          # materialise lazy layers
    print("first batch:", {k: b0[k].num_nodes for k in b0.node_types}, "nodes |",
          sum(b0[e].num_edges for e in b0.edge_types), "edges | parameters:", sum(p.numel() for p in model.parameters()))
    del b0
    opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.epochs, eta_min=a.lr * 0.01)
    loss_fn = nn.CrossEntropyLoss(weight=torch.tensor([a.w_ce1, a.w_ce2], device=device))
    gw = torch.tensor([a.w_ce1, a.w_ce2, a.w_ce2 * a.oop_weight], device=device)    # per group, when grouped

    def batch_loss(out, lab, b):
        if not grouped: return loss_fn(out, lab)
        g = b["txn"].grp[:b["txn"].batch_size].to(device); w = gw[g]          # weighted mean, as CrossEntropyLoss does
        nll = nn.functional.cross_entropy(out, g if a.three_class else lab, reduction="none")
        return (w * nll).sum() / w.sum()
    VI, TI = np.arange(n_tr, n_trval), np.arange(n_trval, n_all)             # evaluation order (loaders do not shuffle)

    # best: epoch with the best val F1 at its val-tuned threshold (our protocol). best05: epoch with the best val F1 at 0.5
    # (paper's protocol). Their probabilities and weights live in the checkpoint, so they always agree with it after a resume.
    best, best05, hist, start = dict(val_f1=-1), dict(val_f1=-1), [], 0
    if st is not None:
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"]); sched.load_state_dict(st["sched"])
        best, best05, hist, start = st["best"], st["best05"], st["hist"], st["epoch"]; print(f"resumed from epoch {start}")
        del st
    keep = lambda ep, vp, tp_, **kw: dict(epoch=ep + 1, val_prob=vp, test_prob=tp_, val_logit=vl, test_logit=tl, **kw,
                                          model={k: w.detach().cpu().clone() for k, w in model.state_dict().items()})
    write_text(os.path.join(run_dir, "config.json"), json.dumps(cfg, indent=2))

    for ep in range(start, a.epochs):
        model.train(); t0 = time.time(); losses, tp, tt = [], [], []
        if device.type == "cuda": torch.cuda.reset_peak_memory_stats()
        tty, nb = sys.stderr.isatty(), len(tr_ld)
        for i, b in enumerate(tqdm(tr_ld, desc=f"epoch {ep+1}", leave=False, disable=not tty)):
            out, lab, _ = forward(model, b, device); loss = batch_loss(out, lab, b)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(), a.clip); opt.step()
            losses.append(loss.item()); tp.append((out.argmax(-1) > 0).long().cpu()); tt.append(lab.cpu())
            if not tty and (i + 1) % max(1, nb // 10) == 0 and i + 1 < nb:     # progress in batch logs, every ~10%
                print(f"  epoch {ep+1}: {i+1}/{nb} batches, {time.time()-t0:.0f}s, loss {np.mean(losses[-(nb // 10):]):.4f}")
        sched.step(); tr_f1 = f1_score(torch.cat(tt).numpy(), torch.cat(tp).numpy(), zero_division=0); t_train = time.time() - t0
        vp, vi, vl = evaluate(model, val_ld, device, logits=True); tp_, ti, tl = evaluate(model, te_ld, device, logits=True)
        assert np.array_equal(vi, VI) and np.array_equal(ti, TI)
        thr, _ = best_threshold(y[vi], vp)                                   # tuned on validation only
        v, t = scores(y[vi], vp >= thr), scores(y[ti], tp_ >= thr)
        v05, t05 = scores(y[vi], vp >= 0.5), scores(y[ti], tp_ >= 0.5)    # plain argmax
        if v["f1"] > best["val_f1"]: best = keep(ep, vp, tp_, val_f1=v["f1"], thr=thr, test=t)
        if v05["f1"] > best05["val_f1"]: best05 = keep(ep, vp, tp_, val_f1=v05["f1"], thr=0.5, test=t05)
        mem = torch.cuda.max_memory_allocated() / 2**30 if device.type == "cuda" else 0.0
        hist.append(dict(epoch=ep + 1, loss=float(np.mean(losses)), train_f1=tr_f1, thr=thr, val=v, test=t, val_05=v05, test_05=t05,
                         train_s=t_train, total_s=time.time() - t0, peak_gpu_gb=mem))
        print(f"epoch {ep+1:3d} | loss {np.mean(losses):.4f} | train F1 {tr_f1:.3f} | val F1 {v['f1']:.3f} "
              f"| thr {thr:.2f} | test F1 {t['f1']:.3f} (P {t['prec']:.3f} R {t['rec']:.3f}) | @0.5 val {v05['f1']:.3f} test {t05['f1']:.3f} "
              f"| {t_train:.0f}s train, {time.time()-t0:.0f}s total | peak GPU {mem:.1f} GB")
        state = dict(cfg=cfg, model=model.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(),
                     best=best, best05=best05, hist=hist, epoch=ep + 1)
        save_atomic(lambda p: torch.save(state, p), ck)
        save_atomic(lambda p: write_text(p, "".join(json.dumps(h) + "\n" for h in hist)), os.path.join(run_dir, "metrics.jsonl"))

    summary = {}
    for name, label, b in (("best05", "paper", best05), ("best", "ours", best)):
        lg = {k: b[k] for k in ("val_logit", "test_logit") if k in b}        # absent when resumed from an older checkpoint
        np.savez_compressed(os.path.join(run_dir, f"probs_{name}.npz"), val_prob=b["val_prob"], test_prob=b["test_prob"],
                            val_ids=VI, test_ids=TI, epoch=b["epoch"], **lg)
        torch.save(dict(cfg=cfg, epoch=b["epoch"], model=b["model"]), os.path.join(run_dir, f"{name}.pt"))
        summary[label] = {k: b[k] for k in ("epoch", "val_f1", "thr", "test")}
        print(f"{label} protocol: best val F1 at {'threshold 0.5' if label == 'paper' else 'the val-tuned threshold'} "
              f"{b['val_f1']:.4f} at epoch {b['epoch']} -> test F1 {b['test']['f1']:.4f} (P {b['test']['prec']:.3f}, "
              f"R {b['test']['rec']:.3f}) at threshold {b['thr']:.2f}")

    # recall per laundering pattern on test, under both protocols
    rec = pd.concat({"paper": pattern_recall(d, TI, best05["test_prob"] >= 0.5),
                     "ours": pattern_recall(d, TI, best["test_prob"] >= best["thr"])}, axis=1)
    print(rec.round(3))
    rec_rows = [dict(pattern=k, n=int(r[("ours", "n")]), recall_paper=r[("paper", "recall")], recall_ours=r[("ours", "recall")])
                for k, r in rec.iterrows()]
    write_text(os.path.join(run_dir, "results.json"),
               json.dumps(dict(paper_protocol=summary["paper"], ours=summary["ours"], pattern_recall=rec_rows), indent=2, default=float))

if __name__ == "__main__":
    main()
