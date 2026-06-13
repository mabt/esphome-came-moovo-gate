# Gate — Moovo MT4 / mHouse KeeLoq (rolling code)

Moovo MT4 remotes are **mHouse**, which is **KeeLoq** (HCS-style) rolling code: every press
sends a different, encrypted code, so you **cannot** just replay a capture.

The approach here does **not** break the encryption. Instead:

1. Pick a **fresh virtual serial** you invent.
2. Use **PandwaRF Kaiju** (which holds the mHouse manufacturer key) to generate a sequence
   of valid codes for that serial.
3. Play them in order from the ESP.
4. **Enrol** the virtual remote into your receiver **once**, via the receiver's pairing
   button (P1) — same as adding any new remote. This is why physical access is required and
   why nothing is "hacked": you're creating an *authorised* remote.

> The mHouse manufacturer key is **not** in this repo and is not needed — Kaiju keeps it.

## 1. Identify the protocol (optional but reassuring)

Capture your real remote (`tools/capture.py`), and feed the demodulated bitstream to Kaiju's
"Rolling code data analysis". It should report **Nice / MHouse / KeeLoq** and your remote's
serial + counter. This confirms compatibility.

## 2. Generate codes for a fresh serial

```bash
export KAIJU_TOKEN="..."      # your Kaiju API token
python3 tools/kaiju_harvest.py --serial 0x0ABCDEF --start 1 --batches 20 --out codes.json
```

- Use a serial **different** from any real remote you still use (reusing a real serial and
  advancing its counter desyncs that physical remote).
- Plans cap codes/generation and per day — the script loops generations to stock up. A KeeLoq
  counter is 16-bit (65535), i.e. years of presses; harvest as many as your plan allows.

## 3. Build the compact header & flash

```bash
python3 tools/gen_kaiju_header.py codes.json firmware/kaiju_codes.h
```

Set `max_value` on the `kaiju_index` number in the YAML to `CODE_COUNT - 1`, then
`esphome run firmware/rf-gate-garage.yaml`.

## 4. Enrol via P1

The receiver board (e.g. Moovo **MCI1**) has a **P1/MEMO** button and **two LEDs**:
**red = power** (often on/blinking), **green = status/learn**. Watch the **GREEN** one.

1. Trigger the **Gate Pairing** button (it waits 12 s, then emits ~10 s — light enough not to
   crash the ESP8266).
2. Walk to the receiver, press **P1 once (short!)** — a long hold enters *erase* mode instead.
3. Keep watching the **GREEN** LED: **3 slow blinks = enrolled.** ✅

Then the **Gate** button operates it. Each press sends the next counter; the index persists in
flash and the receiver accepts forward counters (resync window), so occasional missed presses
are fine.

## Counter management

- The `kaiju_index` number = which code is next. It auto-increments per press and survives
  reboots.
- After (re)enrolling, set the index so the next code's counter is **just ahead** of what the
  receiver learned. The receiver accepts a forward window (~16), so you don't need to be exact.
- Running low on codes? Harvest a new batch (continue the sync counter), regenerate the header,
  re-flash — no re-pairing needed (same serial).

## Limitations / honesty

- This depends on **Kaiju** (a paid/trial commercial service). Without the manufacturer key
  there's no fully-offline path for mHouse.
- Long emissions can crash the ESP8266 (Wi-Fi + intense TX). The pairing script is deliberately
  short/light; see troubleshooting.md.
