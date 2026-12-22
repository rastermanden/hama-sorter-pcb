# Hama Midi Bead Color Sorter — ESP32-S3 Firmware

PlatformIO (Arduino-ESP32) firmware for `main-controller/` (**ESP32-S3-WROOM-1-N16R8**, 16 MB QIO Flash + 8 MB Octal PSRAM).

## 1-Click Browser Flashing (Anbefalet)
Flash direkte fra Chrome eller Edge via USB-C (ingen installation):
👉 **https://rastermanden.github.io/hama-sorter-pcb/**

## Build & Flash fra terminal (PlatformIO)
```bash
cd firmware
pio run                  # Kompiler ESP32-S3 firmware
pio run -t upload        # Flash over USB-C (hold BOOT + tryk EN hvis nødvendigt)
pio device monitor       # Åbn USB-C Serial CLI (115200 baud)
```

## Kør C++17 Host Unit Tests
Tester 6×6 bakkekoordinater, 12-lommers ringbuffer (3-lommers 3:00→6:00 sporing + 0-drift step-akkumulator), normaliseret 8-kanals spektral klassificering, SPWM-sinustabel-symmetri (`DC avg == 0`) og DRV8870 slow-decay/brake-mapping:
```bash
g++ -std=c++17 -Wall -Wextra -Werror -Ifirmware/include firmware/test/test_sorter_math.cpp -lm -o /tmp/test_sorter_math && /tmp/test_sorter_math
pio test -e native       # Feed-sensor + eskalering (PlatformIO native)
```

## Verificeret ESP32-S3 Pinout (1:1 mod `main-controller/hama_main_controller.kicad_sch`)

| Net | ESP32-S3 GPIO | U1 Pin | Funktion / Polaritet |
|---|---|---|---|
| `X_STEP / X_DIR / X_EN` | `IO4 / IO5 / IO6` | 4 / 5 / 6 | TMC2209 X (`U4`, UART addr `0`, EN aktiv-LAV) |
| `Y_STEP / Y_DIR / Y_EN` | `IO7 / IO15 / IO16` | 7 / 8 / 9 | TMC2209 Y (`U5`, UART addr `1`, EN aktiv-LAV) |
| `FEED_STEP / FEED_DIR / FEED_EN` | `IO17 / IO18 / IO8` | 10 / 11 / 12 | TMC2209 FEED (`U6`, UART addr `2`, StallGuard4, EN aktiv-LAV) |
| `TMC_UART_TX / TMC_UART_RX` | `IO38 / IO39` | 31 / 32 | Fælles 1-tråds PDN_UART bus (1 kΩ `R10`) |
| `COIL_IN1 / COIL_IN2` | `IO13 / IO40` | 21 / 33 | `DRV8870DDAR` 24 V bipolær H-bro (20 kHz LEDC, 60–120 Hz DDS sinus) |
| `I2C_SDA / I2C_SCL` | `IO9 / IO10` | 17 / 18 | `AS7341` (0x39, 400 kHz, 4,7 kΩ pull-ups) |
| `LED_EN` | `IO11` | 19 | Aktiv-HØJ gate til `AO3400A` (2× Cree 5000K CRI90 LED'er) |
| `BEAD_GATE` | `IO12` | 20 | `ITR8307` IR-perlegate (10 kΩ pull-up, aktiv-LAV ved perle) |
| `FEED_GATE` | `IO1` | ADC1_CH0 | M1-udløb `PT334-6C` (analog; 10 kΩ pull-up + 100 nF på næste hovedkort-rev.) |
| `FEED_IR_EN` | `IO2` | — | M1-udløb `IR333-A` via 100 Ω (aktiv-HØJ). `J10` kommer i næste PCB-revision |
| `X_END / Y_END / WHEEL_HOME` | `IO14 / IO21 / IO47` | 22 / 23 / 24 | Endstops (10 kΩ pull-up + 100 nF debounce, aktiv-LAV) |
| `STATUS_LED` | `IO48` | 25 | Blå status-LED `D7` (aktiv-HØJ) |

## USB-C Serial CLI (115200 baud)
- `help`, `status`, `diag`
- `home`, `bin <0..35>`, `offset <x_mm> <y_mm>`
- `bowl <freq_hz> <amp_pct>`, `bowl off`
- `wheel step`, `wheel unjam`
- `led <on|off>`, `read`
- `cal <0..35> <name>`, `cal list`, `cal clear`
- `feed sensor`, `feed shake`, `feed sweep`
- `start`, `stop`
