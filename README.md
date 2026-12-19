# Hama Bead Color Sorter v1 — PCBs

> **Dansk trin-for-trin byggevejledning:** Læs den komplette print-, laser-, samle-, kablings- og kalibreringsguide i **[BYGGEVEJLEDNING.md](BYGGEVEJLEDNING.md)**!
> **Parametrisk 3D-CAD & Lasercut (Modul 1 + 2 + 3):** Se **[cad/README.md](cad/README.md)** (19× Bambu Lab P1S STLs/STEPs + 6× Atomstack A40 Max SVGs/DXFs).
> **ESP32-S3 Firmware & 1-klik Browser Flasher:** Flash direkte over USB-C fra Chrome/Edge på **[rastermanden.github.io/hama-sorter-pcb](https://rastermanden.github.io/hama-sorter-pcb/)** eller byg med PlatformIO i **[firmware/](firmware/README.md)**.

![Complete 3-Module Style B Hama Midi Color Sorter](cad/renders/full_machine_m1_m2_m3_iso.png)

Two single-sided **JLCPCB Economic PCBA** boards (all SMT on `F.Cu`) for a 3-module **Hama Midi (Ø5 mm × 5 mm)** bead color sorter with 24–36 color bins on an XY-moving frame and an electromagnetic vibratory bowl feeder.

---

## System Architecture

1. **`main-controller/` — Main Carrier-PCB (`108.0 × 70.0 mm`, 2-layer, 62 SMT + 12 THT)**
   - **MCU:** `ESP32-S3-WROOM-1-N16R8` (`C2913202`) with full Espressif ±15 mm copper-free antenna keepout on ALL layers (`x = 7.3..56.3 mm, y = 63.0..70.0 mm`), `EN` RC delay (`10k` + `1uF`), `EN` & `BOOT` tactile buttons.
   - **USB-C:** 16-pin `TYPE-C-31-M-12` (`C165948`), `5.1k` CC1/CC2 pull-downs, `USBLC6-2SC6` (`C7519`) ESD protection, native USB D+/D- to GPIO19/20, `SS34` (`C8678`) OR-ing diode so USB flashing never back-feeds 24 V.
   - **24 V Power Tree:** 5.08 mm screw terminal (`J1`) → `AOD4185` (`C400894`) P-MOSFET reverse-polarity protection + `SMBJ28A` (`C113997`) TVS → `TPS5430DDAR` (`C9864`, JLCPCB Basic) 24 V → 5 V 3 A buck → `AMS1117-3.3` (`C6186`, Basic) 1 A LDO.
   - **3× TMC2209 StepStick Sockets (`U4=X`, `U5=Y`, `U6=FEED`):** Standard 16-pin Pololu THT sockets, dedicated `100uF/35V` (`C970686`) + `100nF` per VMOT, `100nF` on VIO, unique `MS1/MS2` UART addresses (`00`, `01`, `10`), shared single-wire UART (`1k` series resistor), 4-pin motor headers (`J3/J4/J5`).
   - **24 V Bipolar H-Bridge Bowl-Feeder Driver (`U8 = DRV8870DDAR`, `C86590`):** 45 V / 3.6 A integrated MOSFET H-bridge driven by two ESP32-S3 MCPWM/LEDC GPIOs (`COIL_IN1` = IO13, `COIL_IN2` = IO40) for **60–120 Hz sinusoidal SPWM (DDS)** with active coil demagnetization (per Fraens Engineering), local `100uF/35V` + `100nF` bypass, `0.10 Ω 1W 1206` current-sense shunt (`C2903496`, `I_TRIP = 3.30 A @ VREF = 3.3 V`), 5.08 mm output terminal (`J2`).
   - **Endstops & Sensor Bus:** 3× 3-pin endstop headers (`J6=X_END`, `J7=Y_END`, `J8=WHEEL_HOME`) with `10k` pull-up + `100nF` debounce; 7-pin JST-XH (`J9`) with `4.7k` I2C pull-ups.

2. **`sensor-board/` — Dark-Chamber Color Sensor PCB (`36.0 × 26.0 mm`, 2-layer, 15 SMT + 1 THT)**
   - **Spectral Color Sensor:** ams `AS7341-DLGM` (`C2649486`, 11-channel spectral sensor, verified in stock at JLCPCB) powered by a dedicated 3.3 V → 1.8 V LDO `XC6206P182MR` (`C347373`); I2C lines are natively 3.3 V tolerant (abs max 3.6 V).
   - **Illumination:** 2× Cree `JB3030AWT-P-U50EA0000-N0000001` (`C17246500`, 5000K, >=90 CRI) placed symmetrically at `±8.0 mm` around `AS7341` for shadow-free 5 mm bead illumination, switched by `AO3400A` (`C20917`) via `LED_EN`.
   - **Optical Bead-Presence Gate:** Everlight `ITR8307/TR8` (`C67922`) SMD reflective IR sensor outputting `BEAD_GATE`.
   - **Interconnect:** Matching 7-pin JST-XH `B7B-XH-A` (`1=+5V, 2=+3V3, 3=GND, 4=I2C_SDA, 5=I2C_SCL, 6=LED_EN, 7=BEAD_GATE`).

---

## Mechanical Dimensions & Mounting Holes (for CAD Enclosure)

Origin `(0, 0)` is the **bottom-left corner** of each board (matching `AuxOrigin` and JLCPCB CPL coordinates).

| Board | Size (W × H) | Mounting Holes | Coordinates (mm) | Pitch (mm) |
|---|---|---|---|---|
| **Main Controller** | `108.0 × 70.0 mm` | 4× M3 (`Ø3.2 mm`) | `(4.0, 4.0)`, `(104.0, 4.0)`, `(4.0, 66.0)`, `(104.0, 66.0)` | `100.0 × 62.0 mm` |
| **Sensor Board** | `36.0 × 26.0 mm` | 4× M2.5 (`Ø2.7 mm`) | `(3.0, 3.0)`, `(33.0, 3.0)`, `(3.0, 23.0)`, `(33.0, 23.0)` | `30.0 × 20.0 mm` |

**Sensor Board Optical Reference Coordinates (from bottom-left `(0, 0)`):**
- `U1` (`AS7341-DLGM`): `(18.0, 15.5) mm`
- `D1` / `D2` (Cree 5000K CRI90 LEDs): `(10.0, 15.5) mm` and `(26.0, 15.5) mm`
- `U3` (`ITR8307/TR8` IR bead gate): `(18.0, 22.0) mm`

---

## Verification Summary

| Gate | Main Controller | Sensor Board |
|---|---|---|
| **KiCad 9 ERC** | **0 Errors, 0 Warnings** | **0 Errors, 0 Warnings** |
| **KiCad 9 DRC** | **0 Violations, 0 Unconnected, 0 Footprint Errors** | **0 Violations, 0 Unconnected, 0 Footprint Errors** |
| **BOM ↔ CPL Match** | **62 / 62 SMT parts (1:1)** | **15 / 15 SMT parts (1:1)** |
| **Gerber-to-CPL Offset** | **0.0000 mm** (inside `[0..108] × [0..70] mm`) | **0.0000 mm** (inside `[0..36] × [0..26] mm`) |
| **SPICE (`ngspice` 44.2)** | Bipolar H-bridge `±1.291 A` (`0.000 A` DC bias), Buck `38 °C`, LDO `65 °C` | `23.54 mA/LED` @ 5.0 V (`±10.1%` over ±5% rail) |

---

## Renders

### Main Controller (`108 × 70 mm`)
![Main Controller Top](renders/main_controller_top.png)
![Main Controller Bottom](renders/main_controller_bottom.png)

### Sensor Board (`36 × 26 mm`)
![Sensor Board Top](renders/sensor_board_top.png)
![Sensor Board Bottom](renders/sensor_board_bottom.png)

---

## Fabrication Files (JLCPCB Economic PCBA)

Upload directly to JLCPCB (2-layer, 1.6 mm FR-4, 1 oz Cu, Single-Sided Top SMT Assembly):
- **Main Controller:** `main-controller/fab/gerbers.zip`, `main-controller/fab/bom.csv`, `main-controller/fab/cpl.csv`
- **Sensor Board:** `sensor-board/fab/gerbers.zip`, `sensor-board/fab/bom.csv`, `sensor-board/fab/cpl.csv`

*(THT sockets, pin headers, JST-XH connectors, and 5.08 mm screw terminals are intentionally excluded from the SMT BOM/CPL for hand soldering.)*
