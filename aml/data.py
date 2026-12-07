"""Raw IBM AML files -> time-sorted numpy arrays (notebook section 1), cached as .npz so jobs don't re-parse the CSV.

Row i of every array is transaction node i (transactions sorted by timestamp, stable).
"""
import itertools, os
import numpy as np, pandas as pd

COLS = ["timestamp", "from_bank", "from_account", "to_bank", "to_account", "amount_received", "receiving_currency",
        "amount_paid", "payment_currency", "payment_format", "is_laundering"]
KEY, TS = COLS[:10], "%Y/%m/%d %H:%M"
CACHE_VERSION = 2                     # bump whenever `preprocess` changes what it returns


def read_patterns(path):              # pattern (e.g. "Fan-Out") and attempt id (0, 1, ... in file order) of each illicit txn
    rows, kind, att = [], None, -1
    for line in open(path):
        line = line.strip()
        if line.startswith("BEGIN LAUNDERING ATTEMPT"): kind = line.split(" - ", 1)[1].split(":")[0].strip().title(); att += 1
        elif line and not line.startswith("END LAUNDERING ATTEMPT"): rows.append(line.split(",") + [kind, att])
    p = pd.DataFrame(rows, columns=COLS + ["pattern", "attempt"])
    p["timestamp"] = pd.to_datetime(p["timestamp"], format=TS)
    p[["from_bank", "to_bank"]] = p[["from_bank", "to_bank"]].astype(np.int64)
    p[["amount_received", "amount_paid"]] = p[["amount_received", "amount_paid"]].astype(float)
    return p.drop_duplicates(KEY)[KEY + ["pattern", "attempt"]]


def fac(*cols):                       # integer-encode several columns with one shared vocabulary
    codes, _ = pd.factorize(pd.concat(cols, ignore_index=True)); return np.split(codes, len(cols))


def onehot(c, k=None):
    return np.eye(k or c.max() + 1, dtype=np.float32)[c]


def neighbor_ports(node, nbr, n):     # each node numbers its neighbours by first transaction; parallel edges share a port
    pair = node.astype(np.int64) * n + nbr
    uniq, first, inv = np.unique(pair, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    u_node = uniq // n; order = np.lexsort((first, u_node)); sn = u_node[order]
    start = np.r_[0, np.flatnonzero(np.diff(sn)) + 1]; ln = np.diff(np.r_[start, len(order)])
    port = np.empty(len(uniq), dtype=np.int64); port[order] = np.arange(len(order)) - np.repeat(start, ln)
    return port[inv]


def temporal_split(t_sec, unit, props=(0.6, 0.2, 0.2)):   # day-boundary cuts closest to 60/20/20
    idx = (t_sec // unit).astype(int); counts = np.bincount(idx, minlength=idx.max() + 1)
    total, cs, best, err_b = counts.sum(), np.r_[0, np.cumsum(counts)], None, np.inf
    for i, j in itertools.combinations(range(len(counts)), 2):
        err = np.max(np.abs(np.array([cs[i], cs[j] - cs[i], total - cs[j]]) / total - props) / props)
        if err < err_b: best, err_b = (i, j), err
    return int(cs[best[0]]), int(cs[best[1]])               # number of txns in train / train+val


def recency(src, dst, t):
    """IMPROVEMENTS C1. Per txn: time since the sender's previous txn (any role), since the receiver's previous txn,
    and since the sender last received money, as log1p(minutes). Only strictly earlier rows count; rows are in time
    order, and within a minute the file's row order follows event order (a receipt is listed before the payment it
    funds). Returns gaps (n, 3) and 0/1 flags (n, 3) for "no earlier event", whose gap is set to the data's time span."""
    n = len(src); rows = np.arange(n)
    def last_before(ev_acc, ev_row, q_acc):         # row of the query account's last event before the query row, or -1
        key = ev_acc.astype(np.int64) * n + ev_row; o = np.argsort(key, kind="stable"); key, ev_row = key[o], ev_row[o]
        i = np.searchsorted(key, q_acc.astype(np.int64) * n + rows) - 1; j = np.maximum(i, 0)
        return np.where((i >= 0) & (key[j] // n == q_acc), ev_row[j], -1)
    both, both_rows = np.r_[src, dst], np.r_[rows, rows]
    prev = np.stack([last_before(both, both_rows, src), last_before(both, both_rows, dst), last_before(dst, rows, src)], 1)
    none = prev < 0
    gap = np.where(none, t.max() - t.min(), t[:, None] - t[np.maximum(prev, 0)])
    return np.log1p(gap / 60).astype(np.float32), none.astype(np.uint8)


def account_meta(path, df, src, dst, n_acc):
    """Pairwise 0/1 txn features from the accounts file: same_bank, same_entity, self_transfer, same_country,
    cross_currency, then one-hot sender and receiver entity type."""
    acc = pd.read_csv(path, dtype={"Account Number": str, "Entity ID": str}); acc.columns = ["bank_name", "bank", "acct", "entity", "entity_name"]
    acc["country"] = acc.bank_name.str.extract(r"^(.*?) Bank #\d+$")[0].fillna("US/other")    # "Germany Bank #4815" -> Germany; US banks have no prefix
    acc["etype"] = acc.entity_name.str.replace(r" #\d+$", "", regex=True)                     # Corporation, Partnership, Sole Proprietorship, ...
    tab = pd.DataFrame({"id": np.r_[src, dst], "bank": np.r_[df.from_bank.to_numpy(), df.to_bank.to_numpy()],
                        "acct": np.r_[df.from_account.to_numpy(), df.to_account.to_numpy()]}).drop_duplicates("id").sort_values("id")
    tab = tab.merge(acc.drop_duplicates(["bank", "acct"])[["bank", "acct", "entity", "country", "etype"]], on=["bank", "acct"], how="left")
    assert len(tab) == n_acc and tab.entity.notna().all() and (tab.id.to_numpy() == np.arange(n_acc)).all(), "account missing from the accounts file"
    ent, ctry, ety = (pd.factorize(tab[c])[0] for c in ("entity", "country", "etype"))        # one code per account, indexed by account id
    pair = np.stack([df.from_bank.to_numpy() == df.to_bank.to_numpy(), ent[src] == ent[dst], src == dst, ctry[src] == ctry[dst],
                     df.receiving_currency.to_numpy() != df.payment_currency.to_numpy()], 1)
    return np.concatenate([pair.astype(np.uint8), onehot(ety[src], ety.max() + 1).astype(np.uint8),
                           onehot(ety[dst], ety.max() + 1).astype(np.uint8)], 1)


def preprocess(data_dir, dataset="HI-Small", max_edges=None):
    trans, patterns, accounts = (os.path.join(data_dir, f"{dataset}_{n}") for n in ("Trans.csv", "Patterns.txt", "accounts.csv"))
    df = pd.read_csv(trans, header=0, names=COLS, dtype=dict(from_bank=np.int64, to_bank=np.int64, from_account=str,
                     to_account=str, is_laundering=np.int8))
    df["timestamp"] = pd.to_datetime(df["timestamp"], format=TS)
    df = df.sort_values("timestamp", kind="stable").reset_index(drop=True)      # row i == transaction node i
    if max_edges and max_edges < len(df):   # quick tests: every k-th txn. (The first N rows would not work: the first 200k
        k = -(-len(df) // max_edges)        # span only 18 minutes, so the day-based split has nothing to cut.)
        df = df.iloc[::k].reset_index(drop=True)

    pats = read_patterns(patterns)
    names = np.array(sorted(pats.pattern.dropna().unique()))
    ill = df.index[df.is_laundering == 1]                                       # only ~5k rows need a pattern lookup
    hit = df.loc[ill, KEY].merge(pats, on=KEY, how="left")
    pattern = np.full(len(df), -1, dtype=np.int8)                               # index into `names`, -1 = none
    pattern[ill] = pd.Categorical(hit["pattern"], categories=names).codes
    attempt = np.full(len(df), -1, dtype=np.int32)                              # laundering attempt id, -1 = none
    attempt[ill] = hit["attempt"].fillna(-1).to_numpy().astype(np.int32)

    fa, ta = fac(df.from_account, df.to_account); n_str = max(fa.max(), ta.max()) + 1
    src, dst = fac(pd.Series(df.from_bank.to_numpy() * n_str + fa), pd.Series(df.to_bank.to_numpy() * n_str + ta))   # account = (bank, number)
    n_acc = int(max(src.max(), dst.max())) + 1
    recv_cur, _ = fac(df.receiving_currency, df.payment_currency)
    fmt = pd.factorize(df.payment_format)[0]
    t_sec = (df.timestamp - df.timestamp.min()).dt.total_seconds().to_numpy()
    num = np.stack([t_sec, np.log1p(df.amount_received.to_numpy(float))], axis=1)        # timestamp, log-amount (heavy-tailed)
    meta = account_meta(accounts, df, src, dst, n_acc)
    n_tr, n_trval = temporal_split(t_sec, 86400 if t_sec.max() >= 10 * 86400 else 3600)
    # in_port = receiver's number for the sender, out_port = sender's number for the receiver. A pair's port is fixed when the pair
    # first transacts, so later transactions never change it: computing it once on all data leaks no future information.
    port = np.stack([neighbor_ports(dst, src, n_acc), neighbor_ports(src, dst, n_acc)], 1)
    return dict(y=df.is_laundering.to_numpy().astype(np.int8), src=src.astype(np.int64), dst=dst.astype(np.int64),
                recv_cur=recv_cur.astype(np.int64), fmt=fmt.astype(np.int64), num=num, port=port.astype(np.int64), meta=meta,
                pattern=pattern, pattern_names=names, attempt=attempt, n_tr=np.int64(n_tr), n_trval=np.int64(n_trval), n_acc=np.int64(n_acc))


ENTITY_VERSION = 2                    # bump whenever `entities` changes what it returns (v1: owner counts over accounts
                                      # that ever transact, which looks at val/test; v2: over the accounts file)


def entities(data_dir, d, dataset="HI-Small", max_edges=None, cache_dir="cache"):
    """C2: the owner (entity) of every account of `d` (arrays from `load`) and per-entity features from DATASET_accounts.csv:
    one-hot entity type, then log(1 + number of the entity's accounts, banks and bank countries), counted over all of the
    entity's accounts in the accounts file: static customer data, like the account-metadata flags. (Counting only accounts
    that appear in the transactions, as v1 did, would tell the model which accounts become active in val and test.)
    Account ids are rebuilt exactly as `preprocess` builds them, and checked against `d`.
    Returns acc_entity (one entity id per account) and x (one row per entity); cached in its own file next to `load`'s."""
    path = os.path.join(cache_dir, f"{dataset}_{max_edges or 'all'}_entities_v{ENTITY_VERSION}.npz")
    if os.path.exists(path):
        with np.load(path, allow_pickle=False) as z: return {k: z[k] for k in z.files}
    df = pd.read_csv(os.path.join(data_dir, f"{dataset}_Trans.csv"), header=0, names=COLS, usecols=range(5),
                     dtype=dict(from_bank=np.int64, to_bank=np.int64, from_account=str, to_account=str))
    df["timestamp"] = pd.to_datetime(df["timestamp"], format=TS)
    df = df.sort_values("timestamp", kind="stable").reset_index(drop=True)
    if max_edges and max_edges < len(df):
        k = -(-len(df) // max_edges); df = df.iloc[::k].reset_index(drop=True)
    fa, ta = fac(df.from_account, df.to_account); n_str = max(fa.max(), ta.max()) + 1
    src, dst = fac(pd.Series(df.from_bank.to_numpy() * n_str + fa), pd.Series(df.to_bank.to_numpy() * n_str + ta))
    assert np.array_equal(src, d["src"]) and np.array_equal(dst, d["dst"]), "account ids differ from load()'s"
    acc = pd.read_csv(os.path.join(data_dir, f"{dataset}_accounts.csv"), dtype={"Account Number": str, "Entity ID": str})
    acc.columns = ["bank_name", "bank", "acct", "entity", "entity_name"]
    tab = pd.DataFrame({"id": np.r_[src, dst], "bank": np.r_[df.from_bank.to_numpy(), df.to_bank.to_numpy()],
                        "acct": np.r_[df.from_account.to_numpy(), df.to_account.to_numpy()]}).drop_duplicates("id").sort_values("id")
    tab = tab.merge(acc.drop_duplicates(["bank", "acct"]), on=["bank", "acct"], how="left")
    assert len(tab) == d["n_acc"] and tab.entity.notna().all() and (tab.id.to_numpy() == np.arange(d["n_acc"])).all()
    ent, ent_ids = pd.factorize(tab.entity)
    tab["ent"], tab["etype"] = ent, tab.entity_name.str.replace(r" #\d+$", "", regex=True)
    allacc = acc.drop_duplicates(["bank", "acct"]).copy()
    allacc["country"] = allacc.bank_name.str.extract(r"^(.*?) Bank #\d+$")[0].fillna("US/other")
    ga = allacc.groupby("entity")
    counts = pd.DataFrame({"n": ga.size(), "banks": ga.bank.nunique(), "countries": ga.country.nunique()})
    counts = counts.loc[ent_ids].to_numpy(np.float32)          # row i: entity ent_ids[i], the ids used in acc_entity
    etype = pd.factorize(tab.groupby("ent").etype.first())[0]
    x = np.concatenate([onehot(etype), np.log1p(counts)], 1).astype(np.float32)
    out = dict(acc_entity=ent.astype(np.int64), x=x)
    os.makedirs(cache_dir, exist_ok=True)
    tmp = f"{path[:-4]}.{os.getpid()}.tmp.npz"; np.savez(tmp, **out); os.replace(tmp, path)
    return out


def load(data_dir, dataset="HI-Small", max_edges=None, cache_dir="cache"):
    """`preprocess`, cached in cache_dir. Concurrent jobs may both build the cache; the atomic rename makes that harmless."""
    path = os.path.join(cache_dir, f"{dataset}_{max_edges or 'all'}_v{CACHE_VERSION}.npz")
    if os.path.exists(path):
        with np.load(path, allow_pickle=False) as z: d = {k: z[k] for k in z.files}
    else:
        d = preprocess(data_dir, dataset, max_edges)
        os.makedirs(cache_dir, exist_ok=True)
        tmp = f"{path[:-4]}.{os.getpid()}.tmp.npz"
        np.savez(tmp, **d); os.replace(tmp, path)
    for k in ("n_tr", "n_trval", "n_acc"): d[k] = int(d[k])
    d["y"] = d["y"].astype(np.int64)
    return d
