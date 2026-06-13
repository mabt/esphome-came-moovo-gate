# Troubleshooting — the bugs that cost hours

Real bugs from building this. Each one looked like "RF doesn't work" but had a concrete cause.

## 1. ESP won't boot / can't flash after wiring the CC1101

`boot mode:(2,6)` crash loop, or `esptool` "No serial data received".
→ **Wrong wiring.** GDO0 must not be on GPIO2 (strapping pin), GDO2 must not be on RX (GPIO3).
Use **GDO0 → D2 (GPIO4)**, leave **GDO2 unconnected**. See wiring.md.

## 2. `SPIDevice not initialised` / `Failed to enter RX state`

The CC1101 is talked to before SPI is up.
→ `on_boot` needs **`priority: -100`** so `cc1101.begin_rx` runs after components init.

## 3. Capture returns 0 frames

- You weren't pressing *during* the window (latency: run a background/long window, then press).
- The remote is too far — hold it **against the antenna**.
- You reset the ESP first and pressed during the ~8 s boot — don't reset, just capture.
- You tried to capture over the **WiFi API log stream** — that doesn't carry raw dumps. Use USB serial.

## 4. CAME button transmits but the device doesn't move

→ **Wrong timing.** You used another remote's short/long values. Capture *that* device's remote
and use its median timing (e.g. 290/590 vs 320/640 µs). A ~10% base-timing mismatch is enough
for the receiver to ignore you.

## 5. KeeLoq gate: pairing "almost works" (LED reacts) but the gate never operates

The single most painful bug. The receiver blinks (hears RF) but never operates, even after a
seemingly-successful enrol.
→ **Sign corruption in the compact code storage.** `pgm_read_word()` returns a **uint16**.
A negative int16 timing (e.g. `-440` = `0xFE48`) read unsigned becomes `65096` — every *low*
pulse of the frame becomes a huge positive → garbage frame the receiver can't decode.
**FIX:** cast to int16 first: `(int)(int16_t)pgm_read_word(...)`. (The example header and
`gen_kaiju_header.py` already do this.)

## 6. ESP becomes unreachable / reboots during gate pairing

Long, intense transmissions (28 s of back-to-back frames) + Wi-Fi on a single-core ESP8266 →
watchdog/heap crash. The ESP reboots (~10 s) and rejoins.
→ Keep emissions **short and yielding**: the `pair_gate` script uses ~14 bursts of 6 frames
with 120 ms gaps (~10 s total). Even if it still hiccups, it usually enrols before crashing.

## 7. Watching the wrong LED during pairing

On the MCI1 board, **red = power** (always on / slow blink) and **green = learn/status**.
Watching red tells you nothing. **Watch green — 3 slow blinks = enrolled.** Also: **press P1
briefly**; holding it enters *erase/reset* mode.

## 8. Gate desyncs (worked, then stopped)

The receiver tracks a counter per serial. If you transmit many out-of-window counters, it stops
accepting. Just **re-enrol** (P1 + Gate Pairing) — it rebaselines the counter — then set the
`kaiju_index` so the next code is just ahead of the learned counter.
