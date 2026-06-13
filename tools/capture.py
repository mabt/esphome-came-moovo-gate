#!/usr/bin/env python3
"""
Capture 433 MHz OOK remotes via the ESP's serial log (remote_receiver dump:raw).

Usage:
    python3 capture.py [SERIAL_PORT] [SECONDS]
    # e.g. python3 capture.py /dev/ttyUSB0 16

While it runs, press the remote button you want, *continuously*, right next to the
antenna, for the whole window. It prints:
  - the decoded fixed-code value (for CAME-style remotes)
  - the median raw timing array, ready to paste into rf-gate-garage.yaml

Tips that save time:
  - Don't reset the ESP first; just let it run booted. Short windows + a reset eat
    into the boot time and you miss the press.
  - Capturing over the ESPHome WiFi API log stream does NOT work for raw dumps —
    use the USB serial port.
"""
import sys, re, time, statistics
from collections import Counter

try:
    import serial  # pyserial
except ImportError:
    sys.exit("pip install pyserial")

PORT = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB0"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 16.0

s = serial.Serial(PORT, 115200, timeout=1)
buf, t0 = [], time.time()
while time.time() - t0 < SECS:
    line = s.readline()
    if line:
        d = re.sub(r"\x1b\[[0-9;]*m", "", line.decode("ascii", "replace"))
        if "remote.raw" in d:
            buf.append(d)

# reconstruct frames (a frame can span several log lines)
chunks = "".join(buf).split("Received Raw:")
frames = []
for c in chunks[1:]:
    c = re.sub(r"\[[A-Z]\]\[remote\.raw:\d+\]:", "", c)
    nums = [int(x) for x in re.findall(r"-?\d+", c)]
    if len(nums) > 20:
        frames.append(nums)

def decode_fixed(f):
    """Decode a CAME-style fixed code: pairs (high, low), short-high => 1."""
    bits, i = "", 0
    while i + 1 < len(f):
        if f[i] > 0:
            bits += "1" if abs(f[i]) < 450 else "0"
            i += 2
        else:
            i += 1
    return bits

groups = {}
for f in frames:
    b = decode_fixed(f)
    if 20 <= len(b) <= 28:
        groups.setdefault((b, len(f)), []).append(f)

print(f"{len(frames)} frames captured")
if not groups:
    print("Nothing decodable — press the button continuously, close to the antenna.")
    sys.exit(0)

(code, flen), fl = max(groups.items(), key=lambda kv: len(kv[1]))
median = [round(statistics.median(v)) for v in zip(*fl)]
pos = sorted(abs(v) for v in median if v > 0)
neg = sorted(abs(v) for v in median if v < 0)
print(f"\nDominant code: 0x{int(code, 2):X}  ({len(code)} bits, {flen} elements, x{len(fl)})")
print(f"short high ~{pos[0]}-{pos[len(pos)//2]} us | long high ~{pos[-1]} us")
print(f"\nRaw median timing (paste this as the transmit_raw `code:`):")
print(median)
