"""Colectarea datelor: depuneri Across Ethereum -> Arbitrum și toate plățile (fills) de pe Arbitrum.

Exemplu (studiul de caz, 24h):
    python3 cod/collect.py --start 2026-11-24T00:00:00 --hours 24

Pe Arbitrum se colectează TOATE plățile Across (din orice lanț sursă), plus o marjă de timp după
fereastră: un observator real nu știe din ce lanț vine o plată, deci acestea sunt zgomot realist.
Ieșire: data/raw/deposits_<tag>.jsonl, data/raw/fills_<tag>.jsonl, data/raw/meta_<tag>.json
"""

import argparse
import json
import os
from datetime import datetime, timezone

from across import ARBITRUM, DEPOSIT_TOPIC, ETHEREUM, FILL_TOPIC, SPOKE_POOL, decode_deposit, decode_fill
from rpc import LOG_ENDPOINTS, Rpc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def topic_uint(value: int) -> str:
    return "0x" + format(value, "064x")


def fix_timestamps(rpc, rows):
    """Unele noduri întorc blockTimestamp = 0 pentru log-uri vechi; îl citim din blocuri."""
    missing = {r["block"] for r in rows if not r["ts"]}
    if missing:
        print(f"citesc timestamp-urile a {len(missing)} blocuri", flush=True)
        ts = rpc.block_timestamps(missing)
        for r in rows:
            if not r["ts"]:
                r["ts"] = ts[r["block"]]


def repair(tag):
    """Completează timestamp-urile lipsă într-un set deja descărcat."""
    raw = os.path.join(ROOT, "data", "raw")
    for name, chain in (("deposits", ETHEREUM), ("fills", ARBITRUM)):
        path = os.path.join(raw, f"{name}_{tag}.jsonl")
        with open(path) as f:
            rows = [json.loads(line) for line in f]
        fix_timestamps(Rpc(chain), rows)
        with open(path, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", required=True, help="ISO, UTC, ex. 2026-11-24T00:00:00")
    p.add_argument("--hours", type=float, default=24)
    p.add_argument("--margin-hours", type=float, default=2, help="marjă pentru plățile întârziate")
    p.add_argument("--tag", default=None)
    p.add_argument("--repair", action="store_true", help="doar completează timestamp-urile lipsă")
    a = p.parse_args()
    if a.repair:
        repair(a.tag or f"{a.start[:10]}_{int(a.hours)}h")
        return

    start = int(datetime.fromisoformat(a.start).replace(tzinfo=timezone.utc).timestamp())
    end = start + int(a.hours * 3600)
    tag = a.tag or f"{a.start[:10]}_{int(a.hours)}h"
    eth, arb = Rpc(ETHEREUM), Rpc(ARBITRUM)

    eb0, eb1 = eth.block_at_or_after(start), eth.block_at_or_after(end) - 1
    ab0, ab1 = arb.block_at_or_after(start), arb.block_at_or_after(end + int(a.margin_hours * 3600)) - 1
    print(f"Ethereum blocuri {eb0}-{eb1}, Arbitrum blocuri {ab0}-{ab1}", flush=True)

    eth_urls, eth_chunk = LOG_ENDPOINTS[ETHEREUM]
    dep_logs = Rpc(ETHEREUM, eth_urls).get_logs(
        SPOKE_POOL[ETHEREUM], [DEPOSIT_TOPIC, topic_uint(ARBITRUM)], eb0, eb1, eth_chunk)
    deposits = [decode_deposit(l) for l in dep_logs if not l.get("removed")]
    print(f"{len(deposits)} depuneri Ethereum -> Arbitrum")

    arb_urls, arb_chunk = LOG_ENDPOINTS[ARBITRUM]
    fill_logs = Rpc(ARBITRUM, arb_urls).get_logs(SPOKE_POOL[ARBITRUM], [FILL_TOPIC], ab0, ab1, arb_chunk)
    fills = [decode_fill(l) for l in fill_logs if not l.get("removed")]
    print(f"{len(fills)} plăți pe Arbitrum (toate lanțurile sursă)")

    fix_timestamps(Rpc(ETHEREUM), deposits)
    fix_timestamps(arb, fills)

    raw = os.path.join(ROOT, "data", "raw")
    for name, rows in (("deposits", deposits), ("fills", fills)):
        with open(os.path.join(raw, f"{name}_{tag}.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    with open(os.path.join(raw, f"meta_{tag}.json"), "w") as f:
        json.dump({"start": start, "end": end, "margin_hours": a.margin_hours,
                   "eth_blocks": [eb0, eb1], "arb_blocks": [ab0, ab1],
                   "n_deposits": len(deposits), "n_fills": len(fills)}, f, indent=2)


if __name__ == "__main__":
    main()
