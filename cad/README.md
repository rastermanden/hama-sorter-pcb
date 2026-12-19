# Hama Midi Bead Color Sorter — Style B Mechanical CAD (Modules 1 & 2)

100% parametric **CadQuery** mechanical CAD for **Module 1 (Hybrid Bowl Feeder)** and **Module 2 (Anti-Jam Dark-Chamber Color Module + Bead Wheel)** in **Style B (Compact Lab Style)** — matte white/light-grey housings, anthracite/matte-black functional accents, and 3 mm smoked acrylic windows.

All parts are verified **watertight/manifold** (`trimesh.is_watertight == True`, `0` degenerate faces), fit comfortably inside a **Bambu Lab P1S** (`<= 250 × 250 × 250 mm`), and match the verified v1 PCBs (`sensor-board/` and `main-controller/`) to **`0.00 mm`**.

---

## Visual Previews

| Combined Assembly (M1 + M2) | Module 1 Exploded View |
|---|---|
| ![M1+M2 Assembly](renders/m1_m2_assembly_iso.png) | ![M1 Exploded](renders/m1_bowl_feeder_exploded.png) |

| Module 2 Optical Dark-Chamber Cutaway | 3 mm Smoked Acrylic Laser Panels |
|---|---|
| ![M2 Cutaway](renders/m2_color_module_section.png) | ![Laser Panels](renders/laser_cut_panels_preview.png) |

---

## Part List & Bambu Lab P1S Print Settings (0.4 mm Nozzle)

| File | Qty | Bounding Box (mm) | Watertight | Material & Color | Print Settings |
|---|---|---|---|---|---|
| `module1_bowl_feeder/m1_cast_base_shell.step/.stl` | 1 | `190.0 × 190.0 × 62.0` | Pass (0 degen) | Matte White PLA / PETG | 0.20 mm, 3 walls, 15% gyroid, no supports (cast concrete/plaster + steel scrap from bottom cavity!) |
| `module1_bowl_feeder/m1_rubber_foot_tpu.step/.stl` | 4 | `18.0 × 18.0 × 6.0` | Pass (0 degen) | Anthracite **TPU 95A** | 0.20 mm, 2 walls, 20% gyroid, no supports |
| `module1_bowl_feeder/m1_magnet_adapter_ring.step/.stl` | 1 | `51.6 × 51.6 × 18.0` | Pass (0 degen) | Anthracite PETG | 0.20 mm, 3 walls, 25% infill (adapts Ø40×20 pot magnet to Ø52 pocket; omit for Ø50×22) |
| `module1_bowl_feeder/m1_flexure_leg.step/.stl` | 3 | `16.0 × 34.1 × 20.0` | Pass (0 degen) | Anthracite **PETG** | **Print flat on side** (layers along leaf length!), 0.20 mm, 100% infill / 4 walls, no supports |
| `module1_bowl_feeder/m1_spiral_bowl.step/.stl` | 1 | `185.0 × 191.9 × 60.0` | Pass (0 degen) | Matte White PLA / PETG | 0.16–0.20 mm, 3 walls, 20% gyroid, **no supports** (45° tapered underside ramp) |
| `module1_bowl_feeder/m1_exit_chute.step/.stl` | 1 | `122.5 × 18.5 × 29.0` | Pass (0 degen) | Matte White PLA / PETG | 0.16 mm, 3 walls, 20% infill, print upright or on side |
| `module2_color_module/m2_housing_body.step/.stl` | 1 | `116.0 × 44.0 × 112.0` | Pass (0 degen) | Matte White PLA / PETG | 0.20 mm, 3 walls, 20% gyroid, print flat on rear (-Y) NEMA face |
| `module2_color_module/m2_dark_chamber_cover.step/.stl` | 1 | `17.4 × 44.0 × 44.0` | Pass (0 degen) | **Matte Black PLA** | 0.16 mm, 4 walls, 100% infill (strictly opaque — zero ambient light bleed!) |
| `module2_color_module/m2_bead_wheel.step/.stl` | 1 | `75.8 × 14.7 × 75.8` | Pass (0 degen) | **Matte Black PLA / PETG** | 0.16 mm, 4 walls, 30% infill, print flat on front (+Y) face |
| `module2_color_module/m2_tpu_wiper.step/.stl` | 1 | `13.0 × 6.0 × 11.2` | Pass (0 degen) | **TPU 95A** | 0.16 mm, 2 walls, 100% infill, no supports |
| `module2_color_module/m2_controller_tray.step/.stl` | 1 | `116.0 × 78.0 × 20.0` | Pass (0 degen) | Matte White PLA / PETG | 0.20 mm, 3 walls, 20% gyroid, no supports |

---

## Atomstack A40 Max Laser-Cut Panels (3.0 mm Smoked Acrylic)

| File | Size | Layers | Notes |
|---|---|---|---|
| `module1_bowl_feeder/m1_lid_acrylic.svg/.dxf` | `Ø185.0 mm` (Ø96 mm refill hole) | Black = Cut Outer, Blue = Cut Inner, Red = 3× Ø3.2 mm alignment holes | 1:1 mm scale; typical 40 W diode kerf `~0.15 mm` (cast smoked acrylic cuts cleanly; use air assist) |
| `module2_color_module/m2_side_panel_acrylic.svg/.dxf` | `90.0 × 104.0 mm` | Black = Cut Outer, Red = 4× M3 (Ø3.4 mm), Green = Engrave Ø78 mm inspection ring | 1:1 mm scale; mounts on +Y front face of `m2_housing_body` |

---

## Master Mating Coordinates (Global Origin: Bowl Center X=0, Y=0, Tabletop Z=0)

- **Module 1 Exit Chute → Module 2 Inlet Funnel:**
  - M1 exit chute end: `X = 122.50 mm, Y = -84.90 mm, Z_floor = 104.00 mm`
  - M2 inlet funnel start: `X = 124.00 mm, Y = -84.90 mm, Z_floor = 103.50 mm`
  - **Vibration-isolation air gap:** `1.50 mm` in X (`0.00 mm` Y offset, `0.50 mm` anti-snag Z step-down) so bowl vibrations never transfer to the color sensor.
- **`sensor-board/` (`36.0 × 26.0 mm`) Optical Alignment in Module 2:**
  - 4× M2.5 mounting bosses: exact `30.00 × 20.00 mm` pitch (`0.00 mm` error vs `hama_sensor_board.kicad_pcb`).
  - `U1` (`AS7341-DLGM` at PCB `(18.0, 15.5)`): global `(216.00, -84.90, 56.00)` → aims dead-center at 3:00 bead outer sidewall (`dY = 0.00 mm, dZ = 0.00 mm`, working distance **`7.00 mm`**).
  - `D1` / `D2` (Cree 5000K CRI90 LEDs at `(10.0, 15.5)` & `(26.0, 15.5)`): symmetric `Y = -92.90 / -76.90 mm` (`±8.00 mm`, ~48.8° oblique glare-free lighting).
  - `U3` (`ITR8307/TR8` IR gate at `(18.0, 22.0)`): global `(216.00, -84.90, 62.50)` → isolated by a 1.5 mm matte-black optical divider rib, viewing beads `+10.86°` upstream (2:40 position) before stepping into the 3:00 spectral station.
  - `J1` (7-pin JST-XH): isolated below optical floor with dedicated bottom cable exit slot.
- **Module 2 Drop Chute Exit (for Module 3 XY Bin Frame):**
  - **Centerline:** `X = 172.00 mm, Y = -84.90 mm, Z = 0.00 mm` (flush bottom exit, smooth **`Ø6.8 mm`** gravity bore).
  - **Base mounting holes (4× M3):** `X = 122.0 / 216.0 mm`, `Y = -100.9 / -72.9 mm` (`94.0 × 28.0 mm` pattern on `116 × 44 mm` flanged base).
- **`main-controller/` (`108.0 × 70.0 mm`) Tray:**
  - Centered behind Module 2 at `X = 172.00 mm, Y = -180.90 mm, Z_pcb = 8.00 mm` (`5.00 mm` clear behind NEMA 17); exact `100.0 × 62.0 mm` M3 standoffs; open top & rear window keeping the ESP32-S3 antenna keepout completely clear of metal.

---

## Mechanical Hardware BOM (Modules 1 & 2)

| Qty | Item | Where Used |
|---|---|---|
| 1 | 24 V Pot Electromagnet (`Ø40 × 20 mm` or `Ø50 × 22 mm`, M6 mount) | Module 1 center pedestal (driven by `DRV8870DDAR` bipolar H-bridge) |
| 1 | Mild steel armature disc (`Ø45 × 3.0 mm` washer/plate, M6 center hole) | Module 1 bowl underside (`1.50 mm` nominal air gap above electromagnet) |
| 1 | NEMA 17 Stepper Motor (`42 × 42 × 40 mm`, `Ø5 mm` D-shaft) | Module 2 bead wheel drive (TMC2209 `FEED` socket, StallGuard auto-unjam) |
| 1 | Optical or microswitch endstop (`9.5 mm` M2.5 pitch) | Module 2 9:00 `WHEEL_HOME` mount |
| 28 | M3 × 4.2 × 5 mm brass heat-set inserts | M1 base/bowl/chute (14), M2 housing/window/dark chamber (10), controller tray (4) |
| 6 | M2.5 × 3.5 × 4 mm brass heat-set inserts | Sensor board dark chamber (4), `WHEEL_HOME` endstop (2) |
| ~32 | M3 socket-head screws (8–12 mm) + 1× M3×6 set screw | Flexure legs, chute, NEMA 17, acrylic window, dark chamber, wheel hub, main PCB |
| 6 | M2.5 × 6–8 mm screws | Sensor board (4), `WHEEL_HOME` endstop (2) |
| 2 | M6 × 16–20 mm bolt + nut | Pot electromagnet + steel armature disc |
| ~1.5 kg | Plaster / fine concrete + steel scrap/bolts | Poured into `m1_cast_base_shell` bottom cavity for high inertial mass |

---

## Regenerating Locally

```bash
python3 cad/build_module1.py
python3 cad/build_module2.py
xvfb-run -a python3 cad/verify_and_render.py
```
