"""Rulează experimentele studiului de caz și scrie rezultatele în rezultate/.

    python3 cod/experiments.py --tag 2026-11-24_24h

E0 – descrierea datelor (latență, comision, distribuția pe tokeni) din ground truth
E1 – RQ1: cât de bine leagă euristicile transferurile (B0, B1, B2 vs. H1, H2)
E2 – RQ2: cât scade performanța când sumele sunt împărțite în k = 1..5 bucăți
E3 – RQ3: sensibilitatea la fereastra de timp Δ și la toleranța de comision ε
"""

import argparse
import json
import os
import statistics
from collections import Counter

import svgplot
from model import (Params, ambiguity, build_view, fit_fee_model, flow_metrics, match, metrics,
                   split_adversary)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "rezultate")

DEFAULT = Params(delta=600, eps=0.01)          # fixați a priori, înainte de a vedea rezultatele
STRATEGIES = ["B0", "B1", "B2", "H1", "H2"]
NAMES = {"B0": "B0 aleator", "B1": "B1 doar sumă", "B2": "B2 doar timp",
         "H1": "H1 sumă+timp", "H2": "H2 +adresă"}


def load(tag):
    def rd(name):
        with open(os.path.join(ROOT, "data", "raw", f"{name}_{tag}.jsonl")) as f:
            return [json.loads(line) for line in f]
    return rd("deposits"), rd("fills")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def describe(D, W, G):
    dm, wm = {d.uid: d for d in D}, {w.uid: w for w in W}
    lat = [wm[w].t - dm[d].t for d, w in G]
    fee = [(dm[d].amount - wm[w].amount) / dm[d].amount for d, w in G]
    reuse = sum(1 for d, w in G if dm[d].addr == wm[w].addr) / len(G)
    return {
        "n_deposits": len(D), "n_fills": len(W), "n_ground_truth": len(G),
        "fills_from_ethereum": sum(1 for w in W if w.key[0] == 1),
        "tokens_deposits": dict(Counter(d.token for d in D)),
        "latency_s": {q: pct(lat, p) for q, p in
                      (("p05", .05), ("p50", .5), ("p90", .9), ("p99", .99), ("max", 1.0))},
        "latency_mean_s": statistics.mean(lat),
        "fee_rel": {q: pct(fee, p) for q, p in
                    (("min", 0.0), ("p05", .05), ("p50", .5), ("p90", .9), ("p99", .99), ("max", 1.0))},
        "share_negative_fee": sum(1 for f in fee if f < 0) / len(fee),
        "share_address_reuse": reuse,
    }


def e1(D, W, G):
    res = {}
    for s in STRATEGIES:
        m = metrics(match(D, W, DEFAULT, s), G)
        if s == "B0":   # media pe 10 rulări aleatoare
            runs = [metrics(match(D, W, DEFAULT, s, seed=i), G) for i in range(10)]
            for k in ("precision", "recall", "f1"):
                m[k] = statistics.mean(r[k] for r in runs)
        res[s] = m
    res["ambiguity"] = ambiguity(D, W, DEFAULT)
    return res


def e1b(D, W, G):
    """E1b – robustețea la ambiguitate: lărgim artificial Δ și ε ca să crească numărul de candidați."""
    regimes = [(600, 0.01), (3600, 0.05), (6 * 3600, 0.05), (6 * 3600, 0.2)]
    out = []
    for dl, ep in regimes:
        prm = Params(delta=dl, eps=ep)
        row = {"delta_s": dl, "eps": ep, **ambiguity(D, W, prm)}
        for st in ("B0", "B2", "H1", "H2"):
            row[st] = metrics(match(D, W, prm, st), G)
        out.append(row)
    return out


def misses(D, W, G):
    """De ce rămân nelegate perechile reale în configurația implicită (H1)."""
    dm, wm = {d.uid: d for d in D}, {w.uid: w for w in W}
    M = match(D, W, DEFAULT, "H1")
    c = Counter()
    for du, wu in G - M:
        d, w = dm[du], wm[wu]
        phi = (d.amount - w.amount) / d.amount
        if d.token != w.token:
            c["token diferit (swap cross-chain)"] += 1
        elif phi < 0:
            c["comision negativ"] += 1
        elif phi > DEFAULT.eps:
            c["comision > ε"] += 1
        elif w.t - d.t > DEFAULT.delta:
            c["latență > Δ"] += 1
        else:
            c["pierdută în asignare (conflict)"] += 1
    return dict(c)


def e2(D, W, G, n_flows=50, spread=1800, seeds=10):
    ks = [1, 2, 3, 4, 5, 8, 10]
    fee = fit_fee_model(D, W, G)
    keys = ("value_traced", "flow_detected", "pair_recall", "precision")
    variants = {"H1": DEFAULT, "H1 ε=5%": Params(delta=DEFAULT.delta, eps=0.05)}
    res = {v: {k: [] for k in keys} for v in variants}
    for k in ks:
        for v, prm in variants.items():
            acc = {key: [] for key in keys}
            for seed in range(seeds):
                D2, W2, G2, flows = split_adversary(D, W, G, k, n_flows, spread, seed, fee)
                M = match(D2, W2, prm, "H1")
                fm = flow_metrics(M, flows)
                for key in keys[:3]:
                    acc[key].append(fm[key])
                acc["precision"].append(metrics(M, G2)["precision"])
            for key in acc:
                res[v][key].append(statistics.mean(acc[key]))
    return {"k": ks, "n_flows": n_flows, "spread_s": spread, "seeds": seeds,
            "fee_model": fee, "results": res}


def e3(D, W, G):
    deltas = [30, 60, 120, 300, 600, 1800, 3600]
    epss = [0.001, 0.0025, 0.005, 0.01, 0.02, 0.05]
    grid = [[metrics(match(D, W, Params(delta=dl, eps=ep), "H1"), G)["f1"] for dl in deltas]
            for ep in epss]
    # cât variază F1 când modificăm un singur parametru (celălalt fixat la valoarea implicită)
    row = grid[epss.index(DEFAULT.eps)]
    col = [grid[i][deltas.index(DEFAULT.delta)] for i in range(len(epss))]
    return {"deltas": deltas, "eps": epss, "f1": grid,
            "f1_range_over_delta": max(row) - min(row), "f1_range_over_eps": max(col) - min(col),
            "best": max(((grid[i][j], deltas[j], epss[i]) for i in range(len(epss))
                         for j in range(len(deltas))))}


def save(name, obj):
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        if name.endswith(".json"):
            json.dump(obj, f, indent=2)
        else:
            f.write(obj)
    print("scris", os.path.relpath(path, ROOT))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tag", default="2026-11-24_24h")
    a = p.parse_args()
    D, W, G = build_view(*load(a.tag))

    d0 = describe(D, W, G)
    save("e0_descriere.json", d0)

    r1 = e1(D, W, G)
    r1["misses"] = misses(D, W, G)
    save("e1_euristici.json", r1)
    save("e1b_ambiguitate.json", e1b(D, W, G))
    save("e1_euristici.svg", svgplot.grouped_bars(
        "E1 – legarea transferurilor (Δ=600 s, ε=1%)", ["Precision", "Recall", "F1"],
        [NAMES[s] for s in STRATEGIES],
        {NAMES[s]: [r1[s]["precision"], r1[s]["recall"], r1[s]["f1"]] for s in STRATEGIES}))

    r2 = e2(D, W, G)
    save("e2_split.json", r2)
    series = {"H1 valoare": r2["results"]["H1"]["value_traced"],
              "H1 flux detectat": r2["results"]["H1"]["flow_detected"],
              "ε=5% valoare": r2["results"]["H1 ε=5%"]["value_traced"],
              "ε=5% precizie": r2["results"]["H1 ε=5%"]["precision"]}
    save("e2_split.svg", svgplot.lines(
        "E2 – împărțirea sumei în k bucăți (50 fluxuri, 10 rulări)", r2["k"], list(series), series,
        "k (numărul de bucăți)", "fracțiune", ymin=0.8))

    r3 = e3(D, W, G)
    save("e3_sensibilitate.json", r3)
    save("e3_sensibilitate.svg", svgplot.heatmap(
        "E3 – F1 pentru H1 în funcție de Δ și ε", [f"{d}s" for d in r3["deltas"]],
        [f"{e * 100:g}%" for e in r3["eps"]], r3["f1"], "fereastra de timp Δ", "toleranța ε"))


if __name__ == "__main__":
    main()
