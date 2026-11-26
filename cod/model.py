"""Modelul formal al experimentelor: vederea observatorului, euristicile de legare, metricile.

Notații (vezi capitolul „Modelarea părții experimentale”):
  D = depunerile observate pe lanțul sursă, d = (t_d, tok_d, a_d, addr_d)
  W = plățile observate pe lanțul destinație, w = (t_w, tok_w, a_w, addr_w)
  Δt(d,w) = t_w - t_d                (latența)
  φ(d,w)  = (a_d - a_w) / a_d        (comisionul relativ)
  C(d) = { w ∈ W : tok_w = tok_d, 0 <= Δt <= Δ, 0 <= φ <= ε }   (mulțimea de candidați)
  Euristica produce o potrivire M ⊆ D × W, unu-la-unu, comparată cu ground truth G.
"""

import bisect
import random
from dataclasses import dataclass, replace

from across import ARBITRUM, ETHEREUM, token_info

INF = float("inf")


@dataclass(frozen=True)
class Transfer:
    uid: str            # identificator intern (hash tx + log index)
    t: int              # timestamp (s)
    token: str          # simbol normalizat
    amount: float       # sumă în unități ale tokenului
    addr: str           # depositor (sursă) / destinatar (destinație)
    key: tuple          # (lanț sursă, depositId) – DOAR pentru evaluare, ascuns euristicii


def build_view(deposits, fills):
    """Construiește vederea observatorului (D, W) și ground truth-ul G din evenimentele decodate."""
    D, W = [], []
    for r in deposits:
        tin, tout = token_info(ETHEREUM, r["input_token"]), token_info(ARBITRUM, r["output_token"])
        if not tin or not tout:
            continue
        D.append(Transfer(f"{r['tx']}:{r['log_index']}", r["ts"], tin[0],
                          r["input_amount"] / 10 ** tin[1], r["depositor"], (ETHEREUM, r["deposit_id"])))
    for r in fills:
        tout = token_info(ARBITRUM, r["output_token"])
        if not tout:
            continue
        W.append(Transfer(f"{r['tx']}:{r['log_index']}", r["ts"], tout[0],
                          r["updated_output_amount"] / 10 ** tout[1], r["updated_recipient"],
                          (r["origin_chain"], r["deposit_id"])))
    G = ground_truth(D, W)
    return D, W, G


def ground_truth(D, W):
    by_key = {w.key: w.uid for w in W}
    return {(d.uid, by_key[d.key]) for d in D if d.key in by_key}


@dataclass(frozen=True)
class Params:
    delta: float = 600.0     # Δ, fereastra de timp (s)
    eps: float = 0.01        # ε, comisionul relativ maxim
    alpha: float = 0.5       # ponderea timpului în cost
    beta: float = 0.0        # bonusul pentru reutilizarea adresei (0 = dezactivat)


class Index:
    """Plățile grupate pe token și sortate după timp, pentru căutarea rapidă a candidaților."""

    def __init__(self, W):
        self.by_token = {}
        for w in sorted(W, key=lambda x: x.t):
            self.by_token.setdefault(w.token, []).append(w)
        self.times = {k: [w.t for w in v] for k, v in self.by_token.items()}

    def candidates(self, d, p: Params):
        lst = self.by_token.get(d.token, [])
        ts = self.times.get(d.token, [])
        lo = bisect.bisect_left(ts, d.t)
        hi = len(ts) if p.delta == INF else bisect.bisect_right(ts, d.t + p.delta)
        out = []
        for w in lst[lo:hi]:
            phi = (d.amount - w.amount) / d.amount if d.amount > 0 else INF
            if 0 <= phi <= p.eps:
                out.append((w, w.t - d.t, phi))
        return out


def cost(d, w, dt, phi, p: Params):
    nt = 0.0 if p.delta == INF else dt / p.delta
    nf = 0.0 if p.eps == INF else phi / p.eps
    c = p.alpha * nt + (1 - p.alpha) * nf
    if p.beta and d.addr == w.addr:
        c -= p.beta
    return c


def greedy_assignment(edges):
    """Asignare unu-la-unu: muchiile se acceptă în ordinea crescătoare a costului."""
    used_d, used_w, M = set(), set(), set()
    for c, du, wu in sorted(edges):
        if du not in used_d and wu not in used_w:
            used_d.add(du)
            used_w.add(wu)
            M.add((du, wu))
    return M


def match(D, W, p: Params, strategy: str = "H1", seed: int = 0):
    """Strategii:
    B0 random  – candidat aleator (fără criteriu de cost)
    B1 amount  – doar suma: cel mai mic comision, fereastră de timp nelimitată
    B2 time    – doar timpul: cea mai apropiată plată, sumă ignorată (a_w <= a_d)
    H1         – sumă + timp, cost combinat, asignare globală
    H2         – H1 + reutilizarea adresei între lanțuri
    """
    rng = random.Random(seed)
    if strategy == "B1":
        p = replace(p, delta=24 * 3600, alpha=0.0, beta=0.0)
    elif strategy == "B2":
        p = replace(p, eps=1.0, alpha=1.0, beta=0.0)
    elif strategy == "H1":
        p = replace(p, beta=0.0)
    elif strategy == "H2":
        p = replace(p, beta=p.beta or 1.0)
    idx = Index(W)
    edges = []
    for d in D:
        for w, dt, phi in idx.candidates(d, p):
            c = rng.random() if strategy == "B0" else cost(d, w, dt, phi, p)
            edges.append((c, d.uid, w.uid))
    return greedy_assignment(edges)


def metrics(M, G):
    tp = len(M & G)
    prec = tp / len(M) if M else 0.0
    rec = tp / len(G) if G else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "predicted": len(M), "ground_truth": len(G),
            "precision": prec, "recall": rec, "f1": f1}


def ambiguity(D, W, p: Params):
    """Statistici despre mulțimile de candidați C(d) (cât de „aglomerat” e spațiul de căutare)."""
    idx = Index(W)
    sizes = [len(idx.candidates(d, p)) for d in D]
    n = len(sizes) or 1
    return {"mean_candidates": sum(sizes) / n,
            "share_unique": sum(1 for s in sizes if s == 1) / n,
            "share_empty": sum(1 for s in sizes if s == 0) / n}


def split_adversary(D, W, G, k: int, n_flows: int, spread: float, seed: int = 0):
    """Modelul adversarului (E2): n_flows perechi reale devin fluxuri „ilicite” împărțite în k bucăți.

    Pentru fiecare pereche reală (d, w) cu latența L și comisionul φ:
      - suma a_d se împarte după ponderi Dirichlet(1,...,1): a_i = a_d * π_i
      - bucata i se depune la t_d + U(0, spread) (sortate), din adrese noi (fără reutilizare)
      - plata bucății i: t_i + L, sumă a_i * (1 - φ), către o adresă nouă
    Returnează (D', W', G', flows), unde flows mapează fiecare flux la perechile lui și la sume.
    """
    rng = random.Random(seed)
    dmap, wmap = {d.uid: d for d in D}, {w.uid: w for w in W}
    chosen = rng.sample(sorted(G), min(n_flows, len(G)))
    drop_d = {du for du, _ in chosen}
    drop_w = {wu for _, wu in chosen}
    D2 = [d for d in D if d.uid not in drop_d]
    W2 = [w for w in W if w.uid not in drop_w]
    G2 = {g for g in G if g[0] not in drop_d}
    flows = {}
    for fi, (du, wu) in enumerate(chosen):
        d, w = dmap[du], wmap[wu]
        lat, phi = w.t - d.t, (d.amount - w.amount) / d.amount
        weights = [rng.gammavariate(1.0, 1.0) for _ in range(k)]
        s = sum(weights)
        offsets = sorted(rng.uniform(0, spread) for _ in range(k)) if k > 1 else [0.0]
        pairs = []
        for i in range(k):
            ai = d.amount * weights[i] / s
            key = ("adv", fi, i)
            di = Transfer(f"adv-d-{fi}-{i}", int(d.t + offsets[i]), d.token, ai,
                          f"adv-src-{fi}-{i}", key)
            wi = Transfer(f"adv-w-{fi}-{i}", int(d.t + offsets[i] + lat), w.token, ai * (1 - phi),
                          f"adv-dst-{fi}-{i}", key)
            D2.append(di)
            W2.append(wi)
            G2.add((di.uid, wi.uid))
            pairs.append((di.uid, wi.uid, ai))
        flows[fi] = {"amount": d.amount, "pairs": pairs}
    return D2, W2, G2, flows


def flow_metrics(M, flows):
    """Ce fracțiune din valoarea fluxurilor ilicite este legată corect (recall ponderat cu valoarea)."""
    total = traced = 0.0
    pair_tp = pair_n = 0
    for f in flows.values():
        total += f["amount"]
        for du, wu, ai in f["pairs"]:
            pair_n += 1
            if (du, wu) in M:
                pair_tp += 1
                traced += ai
    return {"value_traced": traced / total if total else 0.0,
            "pair_recall": pair_tp / pair_n if pair_n else 0.0}
