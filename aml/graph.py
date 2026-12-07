"""Bipartite heterogeneous graph, neighbour loaders and ego IDs (notebook sections 2-3), plus optional entity nodes (C2)."""
import numpy as np, torch
from torch_geometric.data import HeteroData
from torch_geometric.loader import NeighborLoader
from .data import onehot, recency
from . import history as H

S2T, R2T = ("account", "sends", "txn"),    ("account", "receives", "txn")
T2S, T2R = ("txn", "sent_by", "account"), ("txn", "received_by", "account")
PAIRS = [(S2T, T2S), (R2T, T2R)]; ETS = [e for p in PAIRS for e in p]
E2A, A2E = ("entity", "owns", "account"), ("account", "owned_by", "entity")     # C2: an account's owner, an owner's accounts
EGO_MODES = ("off", "shared", "disjoint")
DIRECTIONS = ("none", "acc")    # direction-aware messages: none, or on the relations into accounts (txn -> account)


def zs(a, ref):                                     # z-score `a` with the mean/std of the reference (training) rows
    sd = ref.std(0); return ((a - ref.mean(0)) / np.where(sd == 0, 1, sd)).astype(np.float32)


def _with_missing(A, n_tr):
    """z-score columns on training rows, after filling NaN with the training median; adds a 0/1 column per column with NaN."""
    nan = np.isnan(A); has = nan.any(0)
    A = np.where(nan, np.nanmedian(A[:n_tr], 0), A)
    return [zs(A, A[:n_tr]), nan[:, has].astype(np.float32)]


def features(d, use_time=True, use_meta=True, use_recency=False, use_pair=False, use_window=False, use_calendar=False):
    """Transaction inputs: [timestamp, log-amount] and the ports z-scored on training rows, one-hot currency and
    payment format, the 0/1 account-metadata flags, then (C1) the z-scored recency gaps and their no-earlier-event flags,
    then (round 5) pair-history and account-window features (aml/history.py) and hour-of-day / weekday encodings.
    Every history feature uses earlier rows only; see aml/history.py."""
    n_tr, num, port = d["n_tr"], d["num"], d["port"].astype(np.float64)
    cols = [0, 1] if use_time else [1]
    parts = [zs(num[:, cols], num[:n_tr, cols]), onehot(d["recv_cur"]), onehot(d["fmt"]), zs(port, port[:n_tr])]
    if use_meta: parts.append(d["meta"].astype(np.float32))
    if use_recency:
        gap, none = recency(d["src"], d["dst"], num[:, 0]); parts += [zs(gap, gap[:n_tr]), none.astype(np.float32)]
    if use_pair: parts += _with_missing(H.pair_features(d["src"], d["dst"], num[:, 0])[1], n_tr)
    if use_window: parts += _with_missing(H.window_features(d["src"], d["dst"], num[:, 0], np.expm1(num[:, 1]))[1], n_tr)
    if use_calendar:                                # time of day and weekday (relative to the first day): periodic, no drift
        t = num[:, 0].astype(np.int64); h = 2 * np.pi * (t % H.DAY) / H.DAY
        parts += [np.stack([np.sin(h), np.cos(h)], 1).astype(np.float32), onehot((t // H.DAY) % 7, 7)]
    return torch.from_numpy(np.concatenate(parts, 1))


def make_graph(X, Y, src, dst, n_acc, n, ent=None):  # graph of the first n (time-ordered) transactions
    g = HeteroData()
    g["account"].x = torch.zeros(n_acc, 1)          # placeholder, as in Multi-GNN
    g["txn"].x, g["txn"].y = X[:n], Y[:n]
    t = torch.arange(n)
    for (fw, bw), acc_id in zip(PAIRS, (src, dst)):  # sender links, then receiver links, in both directions
        a = torch.as_tensor(acc_id[:n]); g[fw].edge_index, g[bw].edge_index = torch.stack([a, t]), torch.stack([t, a])
    if ent is not None:                             # C2: ownership is static, so every graph has all of it (ent: entities())
        g["entity"].x = torch.from_numpy(ent["x"])
        a, e = torch.arange(n_acc), torch.from_numpy(ent["acc_entity"])
        g[E2A].edge_index, g[A2E].edge_index = torch.stack([e, a]), torch.stack([a, e])
    return g


def num_neighbors(fan, entity_fan=None):
    """Hops alternate txn->account (all: exactly one sender, one receiver) and account->txn (subsampled to `fan`).
    With entity_fan (C2), an account fetches its owner, and the owner up to entity_fan of its accounts, except near the
    end, where those accounts would arrive too late to bring their own txns. With fan [25, 10] only the seed's two accounts
    fetch owners: seed -> its accounts -> their owners -> the owners' other accounts -> those accounts' txns (4 layers)."""
    L = 2 * len(fan)
    nn_ = {**{e: [-1] * L for e in (S2T, R2T)}, **{e: [f for f in fan for _ in (0, 1)] for e in (T2S, T2R)}}
    if entity_fan is not None: nn_[E2A], nn_[A2E] = [-1] * (L - 2) + [0, 0], [entity_fan] * L
    return nn_


class Prep:
    """Loader transform. Re-inserts each seed's own txn->account links (sampling may drop them), records each seed's
    sender/receiver as `b.seed_acc` (bs x 2 local account indices), and adds ego flags on the seed txn and its two
    accounts unless ego == "off". In "shared" mode every seed's flags live in one merged graph (as in Multi-GNN); with a
    disjoint loader each seed has its own copy of its neighbourhood, so the flags only mark that seed's own nodes.
    parent_links: every sampled account->txn link also gets its txn->account reverse, so an account hears from the txn
    that brought it into the sample (otherwise only the seed links are re-inserted). direction="acc": each link into an
    account gets `rev` = its txn is closer to a seed (in hops, within the batch graph) than the account, for the model's
    separate forward / reverse message weights (a teammate's notebook, multignn_bipartite_pyg_multiseed.ipynb). `hops`:
    the sampling depth (2 * len(fan)), which is as far as distances need counting."""
    FAR = 1 << 20                                   # distance of nodes not reached (yet)

    def __init__(self, ego, parent_links=False, direction="none", hops=4):
        assert ego in EGO_MODES and direction in DIRECTIONS
        self.ego, self.parent_links, self.direction, self.hops = ego, parent_links, direction, hops

    def __call__(self, b):
        bs, n_acc = b["txn"].batch_size, b["account"].num_nodes
        seed_acc = torch.full((bs, 2), -1, dtype=torch.long)
        flags = {k: torch.zeros(b[k].num_nodes, 1) for k in ("account", "txn")}
        flags["txn"][:bs] = 1
        for i, (fw, bw) in enumerate(PAIRS):
            a, t = b[fw].edge_index; m = t < bs
            seed_acc[t[m], i] = a[m]; flags["account"][a[m]] = 1
            keep = b[bw].edge_index[0] >= bs        # drop sampled copies of seed links, append the full set
            b[bw].edge_index = torch.cat([b[bw].edge_index[:, keep], b[fw].edge_index[:, m].flip(0)], 1)
            if self.parent_links:                   # the reverse of every account->txn link, without duplicates
                ei = torch.cat([b[bw].edge_index, b[fw].edge_index.flip(0)], 1)
                u = torch.unique(ei[0] * n_acc + ei[1]); b[bw].edge_index = torch.stack([u // n_acc, u % n_acc])
        if self.direction != "none":
            # hops from the nearest seed, over links in either direction: accounts at odd, txns at even distances
            at = torch.cat([torch.cat([b[fw].edge_index, b[bw].edge_index.flip(0)], 1) for fw, bw in PAIRS], 1)
            dist = {k: torch.full((b[k].num_nodes,), self.FAR, dtype=torch.long) for k in ("account", "txn")}
            dist["txn"][:bs] = 0
            for h in range(self.hops):
                if h % 2 == 0: dist["account"].scatter_reduce_(0, at[0], dist["txn"][at[1]] + 1, reduce="amin")
                else:          dist["txn"].scatter_reduce_(0, at[1], dist["account"][at[0]] + 1, reduce="amin")
            for _, bw in PAIRS:
                t, a = b[bw].edge_index; b[bw].rev = dist["txn"][t] < dist["account"][a]
        if self.ego != "off":
            for k in flags: b[k].x = torch.cat([b[k].x, flags[k]], 1)
        b.seed_acc = seed_acc
        return b


def make_loader(g, lo, hi, train, batch_size, fan, ego, workers=0, pin_memory=False, entity_fan=None,
                parent_links=False, direction="none"):
    """Seeds are txns lo..hi-1. Training shuffles; evaluation keeps time order with 2x larger batches."""
    return NeighborLoader(g, num_neighbors=num_neighbors(fan, entity_fan), input_nodes=("txn", torch.arange(lo, hi)),
                          batch_size=batch_size * (1 if train else 2), shuffle=train,
                          transform=Prep(ego, parent_links, direction, 2 * len(fan)),
                          disjoint=ego == "disjoint", num_workers=workers,
                          persistent_workers=train and workers > 0, pin_memory=pin_memory)


def rev_flags(b):
    """The batch's `rev` flags per relation (direction-aware runs), or None."""
    r = {bw: b[bw].rev for _, bw in PAIRS if "rev" in b[bw]}
    return r or None


def check_batch(b, y):
    """Seeds come first, labels line up, every seed has both account links in both directions."""
    bs = b["txn"].batch_size
    assert torch.equal(b["txn"].y[:bs], torch.as_tensor(y)[b["txn"].n_id[:bs]])
    for et in ETS:
        t = b[et].edge_index[1 if et in (S2T, R2T) else 0]       # txn end of the link
        assert torch.equal(torch.bincount(t[t < bs], minlength=bs), torch.ones(bs, dtype=torch.long)), et
    assert (b.seed_acc >= 0).all()
    for fw, bw in PAIRS:
        if "rev" in b[bw]:                          # links from a seed are reverse links; other links into seed accounts aren't
            t, a = b[bw].edge_index; r = b[bw].rev; seed_acct = torch.zeros(b["account"].num_nodes, dtype=torch.bool)
            seed_acct[b.seed_acc.flatten()] = True
            assert r[t < bs].all() and not r[(t >= bs) & seed_acct[a]].any(), bw
