#!/usr/bin/env python3
"""
Harvest rolling codes for the gate from the PandwaRF Kaiju REST API.

You need a Kaiju account/plan that supports your remote (e.g. "Gate Openers" pack).
The plan caps codes per generation (often 20) and per day/month — this script loops
generations with increasing sync counters and retrieves each result, so you can stock
up months of codes for an *already-paired* serial without re-pairing.

Setup:
    export KAIJU_TOKEN="your_api_token"      # from your Kaiju profile — NEVER commit it
    python3 kaiju_harvest.py --serial 0x0ABCDEF --start 1 --batches 10 --out codes.json

The output JSON is the same shape Kaiju exports, ready for gen_kaiju_header.py.

⚠️ Use a FRESH serial you invented (not the serial of a real remote you still use),
   then enrol it once via P1. Reusing a real remote's serial desyncs that remote.
"""
import os, sys, json, time, argparse, urllib.request, urllib.error

TOKEN = os.environ.get("KAIJU_TOKEN")
if not TOKEN:
    sys.exit("Set KAIJU_TOKEN env var (your Kaiju API token).")

GEN = "https://rolling.pandwarf.com/api/v2/generate/rolling-code"
DEV = "https://rolling.pandwarf.com/api/v1/device/"

def req(url, method, body=None):
    data = json.dumps(body).encode() if body else None
    r = urllib.request.Request(url, data=data, method=method,
        headers={"Authorization": "Token " + TOKEN, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=25) as f:
            return f.getcode(), json.load(f)
    except urllib.error.HTTPError as e:
        try:    return e.code, json.loads(e.read().decode())
        except: return e.code, e.read().decode()[:200]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", default="Nice")
    ap.add_argument("--model", default="MHouse")
    ap.add_argument("--type", default="gate_opener")
    ap.add_argument("--serial", required=True, help="fresh serial, e.g. 0x0ABCDEF")
    ap.add_argument("--button", type=int, default=1)
    ap.add_argument("--start", type=int, default=1, help="starting sync counter")
    ap.add_argument("--per", type=int, default=20, help="codes per generation (plan cap)")
    ap.add_argument("--batches", type=int, default=10)
    ap.add_argument("--out", default="codes.json")
    a = ap.parse_args()

    codes = {}
    for i in range(a.batches):
        sc = a.start + i * a.per
        code, resp = req(GEN, "POST", {
            "type": a.type, "brand": a.brand, "model": a.model,
            "serialNumberHex": a.serial, "syncCounter": sc, "button": a.button,
            "ovr": 0, "seed": "", "numCodesRequested": a.per})
        if code not in (200, 201) or not isinstance(resp, dict) or not resp.get("id"):
            print(f"counter {sc}: stop ({code}) {str(resp)[:160]}")
            break
        time.sleep(2.5)  # generation is async
        c2, dev = req(DEV + resp["id"], "GET")
        rcs = dev.get("remoteData", dev).get("rollingCodes", []) if isinstance(dev, dict) else []
        if not rcs:
            print(f"counter {sc}: empty result ({c2})")
            break
        for c in rcs:
            codes[c["syncCounter"]] = c
        print(f"counter {sc}: +{len(rcs)} ({rcs[0]['syncCounter']}-{rcs[-1]['syncCounter']})")

    out = {"remoteData": {"serialNumberHex": a.serial,
                          "rollingCodes": [codes[k] for k in sorted(codes)]}}
    json.dump(out, open(a.out, "w"))
    print(f"\nTotal {len(codes)} codes -> {a.out}")

if __name__ == "__main__":
    main()
