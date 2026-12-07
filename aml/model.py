"""Model (notebook section 4). Parameter names match the notebook, so its checkpoints load into Net(readout="txn")."""
import torch, torch.nn as nn, torch.nn.functional as F
from torch_geometric.nn import BatchNorm, Linear
from torch_geometric.utils import scatter
from .graph import ETS, E2A, A2E, T2S, T2R


class Conv(nn.Module):
    # message = plain source state h_j, or with direction=True W_fwd h_j / W_rev h_j (rev: the source is closer to a seed).
    # pna=False: GIN sum. pna=True: [sum, mean, min, max, std] x [identity, amplification, attenuation]
    def __init__(self, h, pna, direction=False):
        super().__init__()
        self.pna = pna
        if direction: self.W = nn.ModuleList([nn.Linear(h, h), nn.Linear(h, h)])                     # [forward, reverse]
        self.mlp = nn.Sequential(nn.Linear((16 if pna else 1) * h, h), nn.ReLU(), nn.Linear(h, h))   # pna: own state + 5 aggregators x 3 scalers
        self.register_buffer("delta", torch.tensor(-1.0))                                           # mean log(deg+1), measured once on the first batch
        self._delta_set = False             # Python-side cache of `delta >= 0`, so forward() doesn't sync with the GPU every call

    def forward(self, x_src, x_dst, edge_index, rev=None):
        src, dst = edge_index; n = x_dst.size(0)
        m = torch.where(rev[:, None], self.W[1](x_src)[src], self.W[0](x_src)[src]) if hasattr(self, "W") else x_src[src]
        red = lambda t, r: scatter(t, dst, dim=0, dim_size=n, reduce=r)
        if not self.pna: return self.mlp(x_dst + red(m, "sum"))
        deg = red(torch.ones(m.size(0), 1, device=m.device), "sum"); dc = deg.clamp(min=1)
        s_ = red(m, "sum"); mean = s_ / dc
        std = (red(m * m, "sum") / dc - mean ** 2).clamp(min=0).add(1e-5).sqrt() * (deg > 0)      # 0 for nodes without neighbours
        a = torch.cat([s_, mean, red(m, "min"), red(m, "max"), std], -1)
        logd = torch.log(deg + 1)
        if not self._delta_set:             # also covers a delta loaded from a checkpoint (>= 0): then it is kept
            if self.delta.item() < 0: self.delta.fill_(logd[deg > 0].mean().item())
            self._delta_set = True
        return self.mlp(torch.cat([x_dst, a, a * logd / self.delta, a * self.delta / logd.clamp(min=1e-2)], -1))


class Net(nn.Module):
    """Every relation has its own Conv per layer; each node type mixes its incoming relations jointly (concat + MLP), then
    h <- (h + ReLU(BN(.))) / 2. readout="txn": head on the seed txn state (notebook). readout="txn_acc": head on
    [h_txn, h_sender, h_receiver] of the seed (IMPROVEMENTS B2). entity=True (C2): entity nodes; accounts also take their
    owner's state (one message, summed), and entities aggregate their accounts (PNA). direction="acc": the txn->account
    relations transform each message with a forward or reverse matrix (see graph.Prep). Without these options, the
    parameters are exactly those of earlier runs, so their checkpoints load."""
    def __init__(self, h, n_layers, final_dropout, agg="pna", readout="txn", entity=False, n_out=2, direction="none"):
        super().__init__()
        assert agg in ("pna", "sum") and readout in ("txn", "txn_acc") and direction in ("none", "acc")
        assert not (entity and direction != "none"), "direction-aware messages don't count hops through entity nodes"
        NT = ("account", "txn") + (("entity",) if entity else ()); self.readout = readout
        self.ets = ETS + ([E2A, A2E] if entity else [])
        n_in = {k: sum(e[2] == k for e in self.ets) for k in NT}                          # relations into each node type
        pna = lambda e: agg == "pna" and e[2] in ("account", "entity") and e != E2A       # an account has exactly one owner
        self.emb   = nn.ModuleDict({k: Linear(-1, h) for k in NT})                       # lazy: feature dims differ
        self.dir_ets = {T2S, T2R} if direction == "acc" else set()
        self.convs = nn.ModuleList([nn.ModuleDict({"_".join(e): Conv(h, pna(e), e in self.dir_ets) for e in self.ets}) for _ in range(n_layers)])
        self.mix   = nn.ModuleList([nn.ModuleDict({k: nn.Sequential(nn.Linear(n_in[k] * h, h), nn.ReLU(), nn.Linear(h, h)) for k in NT}) for _ in range(n_layers)])
        self.bns   = nn.ModuleList([nn.ModuleDict({k: BatchNorm(h) for k in NT}) for _ in range(n_layers)])
        self.head  = nn.Sequential(Linear((3 if readout == "txn_acc" else 1) * h, 50), nn.ReLU(), nn.Dropout(final_dropout),
                                   Linear(50, 25), nn.ReLU(), nn.Dropout(final_dropout), Linear(25, n_out))   # n_out=3: licit / in-pattern / out-of-pattern

    def forward(self, x, edge_index, bs, seed_acc=None, rev=None):
        assert not self.dir_ets or rev is not None, "a direction-aware model needs the batch's rev flags (loader direction='acc')"
        x = {k: self.emb[k](v) for k, v in x.items()}
        for convs, mix, bn in zip(self.convs, self.mix, self.bns):
            outs = {k: [] for k in x}
            for e in self.ets:                              # fixed order: txn gets [sender, receiver], account [sent, received(, owner)]
                outs[e[2]].append(convs["_".join(e)](x[e[0]], x[e[2]], edge_index[e], rev[e] if e in self.dir_ets else None))
            x = {k: (x[k] + F.relu(bn[k](mix[k](torch.cat(outs[k], -1))))) / 2 for k in x}
        z = x["txn"][:bs]
        if self.readout == "txn_acc": z = torch.cat([z, x["account"][seed_acc[:, 0]], x["account"][seed_acc[:, 1]]], -1)
        return self.head(z)
