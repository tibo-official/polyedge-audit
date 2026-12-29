#!/usr/bin/env python3
"""Verify the Wave-1 3-wallet sample bundle (SKU-A ledger reconciliation, SKU-B maker rebate audit).

Offline (default): JSON/CSV integrity, arithmetic identities, tier table, keccak256 topic0 labels.
--verify-live: re-fetch every sampled eth_getTransactionReceipt on Polygon and diff against the bundle.
Python 3.9+, stdlib only.
"""
import argparse
import collections
import csv
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# publicnode serves only recent state; older receipts need an archive-capable public endpoint.
RPCS = ["https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org"]
TOL = 1e-4

_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def keccak256(data):
    # hashlib.sha3_256 is NIST SHA-3, not Ethereum keccak256 (different padding), so it is implemented here.
    rate = 136
    p = bytearray(data) + b"\x01"
    p += b"\x00" * ((-len(p)) % rate)
    p[-1] |= 0x80
    A = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            A[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        for rnd in range(24):
            C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
            D = [C[(x - 1) % 5] ^ (((C[(x + 1) % 5] << 1) | (C[(x + 1) % 5] >> 63)) & _M) for x in range(5)]
            A = [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
            B = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    r = _ROT[x][y]
                    B[y][(2 * x + 3 * y) % 5] = (((A[x][y] << r) | (A[x][y] >> (64 - r))) & _M) if r else A[x][y]
            A = [[B[x][y] ^ ((~B[(x + 1) % 5][y]) & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            A[0][0] ^= _RC[rnd]
    return "0x" + b"".join(A[i % 5][i // 5].to_bytes(8, "little") for i in range(4)).hex()


def tier_for(wv):
    for lim, t in ((200000, 0), (1000000, 1), (4000000, 2), (10000000, 3)):
        if wv < lim:
            return t
    return 4


BPS = {0: 0, 1: 300, 2: 700, 3: 1000, 4: 1500}


class Check:
    def __init__(self):
        self.n = 0
        self.fail = []

    def __call__(self, ok, msg):
        self.n += 1
        if not ok:
            self.fail.append(msg)


def load_csv(name):
    with open(os.path.join(HERE, name), newline="") as fh:
        return list(csv.DictReader(fh))


def near(a, b):
    return abs(float(a) - float(b)) <= TOL


def offline(ck):
    a = json.load(open(os.path.join(HERE, "sku_a_3wallet_v1_v2_reconciliation.json")))
    b = json.load(open(os.path.join(HERE, "sku_b_3wallet_maker_rebate_audit.json")))
    cut = a["meta"]["cutoff_block_number"]
    ck(cut == b["meta"]["cutoff_block_number"], "cutoff block differs between SKU-A and SKU-B")
    ck(len(a["wallets"]) == 3 and len(b["wallets"]) == 3, "expected 3 wallets per SKU")

    rec_a = {r["tx_hash"]: r for r in a["receipts"]}
    for w in a["wallets"]:
        tag = "SKU-A " + w["wallet"]
        ck(near(w["reconciled_cashflow_usdc"], w["v1_only_naive_cashflow_usdc"] + w["v2_cashflow_usdc"] + w["rebate_reward_cashflow_usdc"]), tag + " reconciled cashflow identity")
        ck(near(w["cashflow_missed_by_v1_only_usdc"], w["v2_cashflow_usdc"] + w["rebate_reward_cashflow_usdc"]), tag + " missed cashflow identity")
        ck(near(w["positions_total_pnl_delta_usdc"], w["official_positions_total_pnl_usdc"] - w["v1_only_positions_total_pnl_usdc"]), tag + " positions pnl delta")
        ck(near(w["positions_current_value_delta_usdc"], w["official_positions_current_value_usdc"] - w["v1_only_positions_current_value_usdc"]), tag + " positions value delta")
        pm = w["positions_by_module"]
        ck(sum(v["rows"] for v in pm.values()) == w["positions_rows_fetched"], tag + " positions row count")
        ck(near(sum(v["total_pnl"] for v in pm.values()), w["official_positions_total_pnl_usdc"]), tag + " positions pnl sum")
        ck(w["v2_binary_event_count"] + w["v2_negrisk_event_count"] + w["v2_combo_event_count"]
           >= w["v2_trade_count"] + w["v2_merge_count"] + w["v2_redeem_count"], tag + " v2 event count")
        ck(w["v1_ctf_event_count"] >= w["v1_ctf_trade_count"] + w["v1_ctf_merge_count"] + w["v1_ctf_redeem_count"], tag + " v1 event count")
        ck(w["v1_ctf_event_count"] + w["v2_binary_event_count"] + w["v2_negrisk_event_count"] + w["v2_combo_event_count"] + w["rebate_reward_rows"]
           == w["activity_rows_in_window"], tag + " activity rows partition")
        recs = [rec_a.get(h["tx_hash"]) for h in w["sample_tx_hashes"]]
        ck(all(recs), tag + " sample tx missing from receipts")
        ok = sum(1 for r in recs if r and r["expected_ledger_seen"])
        ck(w["sample_receipts_ledger_match"] == "%d/%d" % (ok, len(recs)), tag + " ledger match string")
        ck(w["cutoff_block_number"] == cut, tag + " cutoff")
    for r in a["receipts"]:
        ck(r["block_number"] <= cut, "receipt after cutoff " + r["tx_hash"])
        ck(r["status"] == "0x1", "receipt not successful " + r["tx_hash"])

    for w in b["wallets"]:
        tag = "SKU-B " + w["wallet"]
        ck(w["meets_200k_threshold"] == (w["maker_weighted_volume_30d"] >= 200000), tag + " threshold flag")
        ck(tier_for(w["maker_weighted_volume_30d"]) == w["maker_tier"], tag + " tier vs maker-rebates.md table")
        ck(BPS[w["maker_tier"]] == w["maker_rebate_bps"], tag + " rebate bps vs tier")
        ck(near(w["sampled_rebate_if_all_maker_usdc"], w["sampled_fee_equivalent_usdc"] * w["maker_rebate_bps"] / 10000), tag + " rebate estimate")
        ck(w["sampled_fee_bearing_rows"] + w["sampled_zero_fee_rows"] + w["sampled_unmapped_rows"] == w["sampled_trade_rows"], tag + " sampled rows partition")
    for r in b["receipts"]:
        ck(r["pusd_amount_matches_api"], "pUSD payout amount mismatch " + r["tx_hash"])
        ck(abs(r["pusd_transfer_to_wallet_raw"] / 1e6 - float(r["api_usdc_size"])) < 1e-6, "pUSD raw amount " + r["tx_hash"])

    for name, data in (("sku_a_3wallet_v1_v2_reconciliation.csv", a["wallets"]), ("sku_b_3wallet_maker_rebate_audit.csv", b["wallets"])):
        rows = load_csv(name)
        ck(len(rows) == len(data), name + " row count")
        for row, w in zip(rows, data):
            ck(row["wallet"] == w["wallet"], name + " wallet order")
            for k, v in row.items():
                if k in w and not isinstance(w[k], (dict, list)):
                    jv = w[k]
                    if isinstance(jv, bool) or jv is None:
                        ck(str(jv) == v, "%s %s %s" % (name, w["wallet"], k))
                    elif isinstance(jv, (int, float)):
                        ck(near(v, jv), "%s %s %s" % (name, w["wallet"], k))
                    else:
                        ck(str(jv) == v, "%s %s %s" % (name, w["wallet"], k))
            ck(row["sample_tx_hashes"] == "|".join("tx_hash=" + h["tx_hash"] for h in w["sample_tx_hashes"]), name + " tx list " + w["wallet"])

    labels = 0
    for r in a["receipts"] + b["receipts"]:
        for e in r["emitters"]:
            if not e["event"].startswith("unlabeled"):
                labels += 1
                ck(keccak256(e["event"].encode()) == e["topic0"], "topic0 label mismatch %s %s" % (e["event"], e["topic0"]))
    return a, b, labels


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for attempt in range(4):
        url = RPCS[attempt % len(RPCS)]
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "polyedge-audit-sample-verify"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                d = json.loads(resp.read().decode())
            if d.get("result") is not None:
                return d["result"]
            last = d.get("error")
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(0.5)
    raise RuntimeError("rpc %s failed: %s" % (method, last))


def live(a, b):
    mism = []
    head = int(rpc("eth_blockNumber", []), 16)
    if head < a["meta"]["cutoff_block_number"]:
        mism.append("chain head %d below cutoff" % head)
    seen = set()
    for r in a["receipts"] + b["receipts"]:
        if r["tx_hash"] in seen:
            continue
        seen.add(r["tx_hash"])
        rc = rpc("eth_getTransactionReceipt", [r["tx_hash"]])
        c = collections.Counter((lg["address"].lower(), lg["topics"][0]) for lg in rc["logs"])
        want = {(e["address"], e["topic0"]): e["count"] for e in r["emitters"]}
        if int(rc["blockNumber"], 16) != r["block_number"]:
            mism.append(r["tx_hash"] + " block")
        if rc["status"] != r["status"]:
            mism.append(r["tx_hash"] + " status")
        if len(rc["logs"]) != r["log_count"] or dict(c) != want:
            mism.append(r["tx_hash"] + " logs")
    return head, len(seen), mism


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-live", action="store_true")
    args = ap.parse_args()
    ck = Check()
    a, b, labels = offline(ck)
    print("offline checks: %d run, %d failed, %d topic0 labels re-hashed" % (ck.n, len(ck.fail), labels))
    for f in ck.fail:
        print("  FAIL", f)
    rc = 1 if ck.fail else 0
    if args.verify_live:
        head, n, mism = live(a, b)
        print("live: head block %d, %d receipts re-fetched, %d mismatches" % (head, n, len(mism)))
        for m in mism:
            print("  MISMATCH", m)
        rc = rc or (1 if mism else 0)
    sys.exit(rc)


if __name__ == "__main__":
    main()
