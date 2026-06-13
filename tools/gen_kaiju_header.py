#!/usr/bin/env python3
"""
Build the compact firmware/kaiju_codes.h from a Kaiju JSON export (or kaiju_harvest.py
output). Stores 4 bytes/code (the 32-bit hop) + two small constant templates, and a
kaiju_expand(idx) that rebuilds the full waveform.

Usage:
    python3 gen_kaiju_header.py codes.json [out.h]
    # default out: ../firmware/kaiju_codes.h

The frame timing is reconstructed to match the REAL remote you captured. Defaults below
fit a Moovo MT4 / mHouse remote (short 440 us, long 880 us, sync 4278 us, 12-pulse
preamble). If your capture differs, measure with tools/capture.py and tweak SHORT/LONG/SYNC.
"""
import sys, json, os

SHORT, LONG, SYNC, PREAMBLE_PULSES = 440, 880, 4278, 12

JSON = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
    os.path.dirname(__file__), "..", "firmware", "kaiju_codes.h")

rc = json.load(open(JSON))["remoteData"]["rollingCodes"]
serial = json.load(open(JSON))["remoteData"].get("serialNumberHex", "?")

def runs_of(hexc):
    bits = bin(int(hexc, 16))[2:].zfill(len(hexc) * 4)
    r, cur, n = [], bits[0], 0
    for b in bits:
        if b == cur: n += 1
        else: r.append((cur, n)); cur, n = b, 1
    r.append((cur, n)); return r

def build_direct(hexc):
    """Reference full-waveform builder (used to validate the compact reconstruction)."""
    r = runs_of(hexc); i = 0
    while i < len(r) and r[i][1] < 5: i += 1          # skip preamble pulses
    data = r[i + 1:]                                   # after the sync gap
    if data and data[-1][0] == '0' and data[-1][1] >= 3: data = data[:-1]  # drop trailing gap
    t = []
    for k in range(PREAMBLE_PULSES):
        t.append(SHORT); t.append(-SHORT if k < PREAMBLE_PULSES - 1 else -SYNC)
    for sg, ns in data:
        t.append((1 if sg == '1' else -1) * (SHORT if ns == 1 else LONG))
    return t

def hop_val(hexc):
    """First 32 data bits = the encrypted hopping code (MSB = first transmitted bit)."""
    r = runs_of(hexc); i = 0
    while i < len(r) and r[i][1] < 5: i += 1
    drs, out, j = r[i + 1:], [], 0
    while j + 1 < len(drs) and len(out) < 32:
        out.append('1' if drs[j][1] == 1 else '0'); j += 2
    return int(''.join(out), 2)

PRE = []
for k in range(PREAMBLE_PULSES):
    PRE.append(SHORT); PRE.append(-SHORT if k < PREAMBLE_PULSES - 1 else -SYNC)
TAIL = build_direct(rc[0]["dataHex"])[len(PRE) + 64:]   # constant part after the 32 hop bits

def pwm32(v):
    t = []
    for b in range(31, -1, -1):
        t += [SHORT, -LONG] if (v >> b) & 1 else [LONG, -SHORT]
    return t

# integrity check: compact reconstruction must equal the reference, for every code
for c in rc:
    assert PRE + pwm32(hop_val(c["dataHex"])) + TAIL == build_direct(c["dataHex"]), "MISMATCH"

hops = [hop_val(c["dataHex"]) for c in rc]
N = len(hops)
lines = [
    "#pragma once",
    "#include <vector>",
    "#include <pgmspace.h>",
    "",
    f"// {N} KeeLoq codes (serial {serial}) — compact: hop + templates. Generated, do not edit.",
    f"static const int KAIJU_CODE_COUNT = {N};",
    "static const int16_t KAIJU_PRE[]  PROGMEM = {%s};" % ",".join(map(str, PRE)),
    "static const int16_t KAIJU_TAIL[] PROGMEM = {%s};" % ",".join(map(str, TAIL)),
    f"static const int KAIJU_PRE_LEN  = {len(PRE)};",
    f"static const int KAIJU_TAIL_LEN = {len(TAIL)};",
    "static const uint32_t KAIJU_HOPS[] PROGMEM = {%s};" % ",".join("0x%08X" % v for v in hops),
    "",
    "inline std::vector<int> kaiju_expand(int idx){",
    "  std::vector<int> o;",
    "  if(idx<0||idx>=KAIJU_CODE_COUNT) return o;",
    "  o.reserve(KAIJU_PRE_LEN+64+KAIJU_TAIL_LEN);",
    "  // (int16_t) cast is REQUIRED — pgm_read_word is unsigned, would corrupt negatives:",
    "  for(int i=0;i<KAIJU_PRE_LEN;i++)  o.push_back((int)(int16_t)pgm_read_word(&KAIJU_PRE[i]));",
    "  uint32_t v=pgm_read_dword(&KAIJU_HOPS[idx]);",
    "  for(int b=31;b>=0;b--){ if((v>>b)&1){o.push_back(440);o.push_back(-880);} else {o.push_back(880);o.push_back(-440);} }",
    "  for(int i=0;i<KAIJU_TAIL_LEN;i++) o.push_back((int)(int16_t)pgm_read_word(&KAIJU_TAIL[i]));",
    "  return o;",
    "}",
]
open(OUT, "w").write("\n".join(lines) + "\n")
print(f"OK: {N} codes -> {OUT}  (HOPS {N*4} bytes)")
print("Remember to set max_value: %d on the kaiju_index number in the YAML." % (N - 1))
