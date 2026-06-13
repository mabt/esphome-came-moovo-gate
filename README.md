# ESPHome — CAME garage shutter + Moovo/mHouse KeeLoq gate → Home Assistant

Control a **CAME fixed-code garage roller shutter** *and* a **Moovo MT4 / mHouse KeeLoq rolling-code gate** from Home Assistant, using a single **ESP8266 + CC1101** 433.92 MHz transceiver.

This repo documents the **complete, reproducible process** — wiring, RF capture, protocol identification, code generation, ESPHome firmware, and HA integration — including all the subtle bugs that cost hours so you don't hit them.

> Built for / tested on: NodeMCU (ESP8266) + Ebyte **E07-M1101D** (CC1101) module.

---

## ⚠️ Disclaimer — responsible use

This project is for controlling **your own** equipment that **you own and are authorised to operate**.

- The **gate** part creates a **new authorised remote** for *your* receiver — it does **not** crack or bypass the rolling-code security. Enrolment **requires physical access to the receiver's pairing button (P1)**, exactly like adding any new remote. You cannot pair to a receiver you can't physically reach.
- Do **not** use this against equipment you don't own. Cloning/operating someone else's gate is illegal in most jurisdictions.
- The rolling-code generation relies on a **third-party commercial tool** (PandwaRF Kaiju) which holds the manufacturer key — this repo does **not** distribute any manufacturer key.

By using this you accept full responsibility for staying within the law.

---

## What it does

| Device | Protocol | How |
|---|---|---|
| 🪟 **Garage roller shutter** | CAME **fixed code** (433.92 MHz, OOK) | Capture each button (up / stop / down), replay the raw waveform |
| 🚪 **Gate** | Moovo MT4 = **mHouse KeeLoq** rolling code | Generate valid codes for a fresh virtual serial (via Kaiju), play them in sequence, enrol once via P1 |

Both end up as plain **buttons in Home Assistant** (auto-discovered ESPHome integration).

---

## Hardware (BOM)

| Part | ~Price | Notes |
|---|---|---|
| ESP8266 NodeMCU | ~3 € | Any ESP8266 board with accessible SPI pins |
| CC1101 433 MHz module (Ebyte E07-M1101D or "CC1101 V2.0") | ~5 € | **+ antenna** (RX is very antenna-sensitive) |
| Dupont wires | — | 6 wires |

One CC1101 handles **both** devices (they share 433.92 MHz).

---

## Wiring (the one that actually works)

⚠️ A popular blog wiring puts **GDO0 on GPIO2 (D4)** and **GDO2 on RX** — that **bricks the boot** (`boot mode:(2,6)` crash loop) and blocks flashing. Use this instead:

| CC1101 (E07-M1101D) | NodeMCU |
|---|---|
| 1 GND | GND |
| 2 VCC | **3V3** (never 5V) |
| 3 GDO0 | **D2** (GPIO4) |
| 4 CSN | D8 (GPIO15) |
| 5 SCK | D5 (GPIO14) |
| 6 MOSI | D7 (GPIO13) |
| 7 GDO1/MISO | D6 (GPIO12) |
| 8 GDO2 | **not connected** |

Full details + gotchas: **[docs/wiring.md](docs/wiring.md)**.

---

## Quick start

1. **Wire** the CC1101 (table above). Always unplug USB before touching the antenna/wires.
2. **Flash** the capture firmware: copy `firmware/secrets.yaml.example` → `secrets.yaml`, fill it, then
   `esphome run firmware/rf-gate-garage.yaml`.
3. **Garage:** capture each button with `tools/capture.py`, paste the timings into the firmware. → **[docs/garage-came.md](docs/garage-came.md)**
4. **Gate:** identify the protocol, generate codes for a fresh serial, build the compact header, enrol via P1. → **[docs/portail-moovo-keeloq.md](docs/portail-moovo-keeloq.md)**
5. **Home Assistant** auto-discovers the device — add the ESPHome integration and the buttons appear.

---

## How it works (the pipeline)

```
          ┌─────────── RX (capture) ───────────┐
real remote ──RF──► CC1101 ──► remote_receiver ──► raw timings ──► decode
                                                                     │
  CAME garage: idealise timings ──────────────────────────────┐     │
                                                               ▼     ▼
  Moovo gate: identify = KeeLoq mHouse ──► Kaiju generates codes for a
              fresh serial ──► compact header (hop + template) ──► ESP
                                                               │
          ┌─────────── TX (operate) ───────────┐              │
HA button ──► ESPHome ──► transmit_raw ──► CC1101 ──RF──► receiver
```

---

## Repo layout

```
firmware/
  rf-gate-garage.yaml      ESPHome config (capture + operate, both devices)
  kaiju_codes.h.example    Compact rolling-code storage + expander (with the sign-bug fixed)
  secrets.yaml.example     Template for WiFi / API key
tools/
  capture.py               Serial capture + CAME/raw decode
  kaiju_harvest.py         Pull rolling codes from the Kaiju REST API (token via env var)
  gen_kaiju_header.py      Build the compact kaiju_codes.h from a Kaiju JSON export
docs/
  wiring.md                Wiring + boot gotchas
  garage-came.md           CAME fixed-code capture/replay walkthrough
  portail-moovo-keeloq.md  Moovo/mHouse KeeLoq walkthrough (capture → Kaiju → enrol)
  troubleshooting.md       The bugs that cost hours (read this!)
```

---

## Credits / prior art

- [ESPHome](https://esphome.io) `cc1101` + `remote_transmitter`/`remote_receiver` components
- [PandwaRF Kaiju](https://rolling.pandwarf.com) — rolling-code analysis/generation (the gate part depends on it)
- KeeLoq protocol references: Flipper Zero firmware, rtl_433

## License

MIT — see [LICENSE](LICENSE). No warranty. Use on your own equipment only.
