# Wiring & boot gotchas

## The wiring that works

| CC1101 (E07-M1101D pinout) | NodeMCU (ESP8266) | GPIO |
|---|---|---|
| 1 GND | GND | — |
| 2 VCC | **3V3** | — (never 5V!) |
| 3 GDO0 | **D2** | GPIO4 |
| 4 CSN  | D8 | GPIO15 |
| 5 SCK  | D5 | GPIO14 |
| 6 MOSI | D7 | GPIO13 |
| 7 GDO1/MISO | D6 | GPIO12 |
| 8 GDO2 | **not connected** | — |

- **Always unplug USB before touching the antenna or wires.**
- RX is **very** antenna-sensitive — keep the antenna attached and the remote close when capturing.

## ⚠️ Do NOT follow the common blog wiring

A widely-copied tutorial wires **GDO0 → D4 (GPIO2)** and **GDO2 → RX (GPIO3)**. On ESP8266 this fails hard:

- **GDO0 on GPIO2**: GPIO2 is a boot strapping pin. The CC1101 pulls it at power-up → `boot mode:(2,6)` → crash loop, can't boot or flash.
- **GDO2 on RX (GPIO3)**: collides with the serial RX → `esptool` can't connect ("No serial data received").

Use **GDO0 → D2 (GPIO4)** and leave **GDO2 unconnected**.

## Verifying it works

After flashing, the serial log should show:

```
[D][cc1101:xxx]: CC1101 found! Chip ID: 0x0014
[I][app:xxx]: setup() finished successfully!
```

`Chip ID: 0x0014` = the CC1101 is detected over SPI. If you see `SPIDevice not initialised`
or `Failed to enter RX state`, your `on_boot` is missing `priority: -100`.

## If auto-flashing fails (some NodeMCU)

Hold **FLASH**, tap **RST**, release **FLASH** — the chip stays in download mode until the
next reset, then flash.
