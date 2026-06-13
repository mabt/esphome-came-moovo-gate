# Garage roller shutter — CAME fixed code

CAME remotes (and many similar 433.92 MHz OOK remotes) send a **fixed code** — the same
waveform every press. So you just **capture and replay** it. A roller-shutter remote
typically has 3 buttons: **Up / Stop / Down**, each a distinct code (often differing only
in the last bits).

## 1. Capture each button

With the firmware flashed and the ESP booted (don't reset it), run:

```bash
python3 tools/capture.py /dev/ttyUSB0 16
```

Press **one** button continuously, right against the antenna, for the whole 16 s. You get:

```
Dominant code: 0x9ABCDEF  (24 bits, 49 elements, x130)
short high ~280-300 us | long high ~570 us
Raw median timing (paste this ...):
[292, -349, 566, -323, ... ]
```

Repeat for **Up** and **Down** (Stop is optional). Save each median array.

## 2. Paste the timings into the firmware

In `firmware/rf-gate-garage.yaml`, replace the example `code:` arrays in `send_garage_up`
and `send_garage_down` with your captured medians. Re-flash.

## 3. Add to Home Assistant

The ESPHome integration auto-discovers the device. The **Garage Up** / **Garage Down**
buttons appear; add them to a dashboard.

## ⚠️ The timing trap

Different remotes use different base timings. One remote may be **short 320 / long 640 µs**,
another **short 290 / long 590 µs**. If you reuse the wrong remote's timing, the receiver
**ignores** your transmission entirely (no movement) even though everything else looks fine.
**Always use the timing captured from the remote that controls *that* device.**

(In our build, the garage opener and the roller shutter were two *different* remotes with
two *different* timings — using one for the other silently failed. See troubleshooting.md.)
