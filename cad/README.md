# Hama Midi Bead Color Sorter — Style B Parametric CAD (Modules 1, 2 & 3)

100% parametric **CadQuery 2.8** mechanical design for Martin's complete 3-module Hama Midi (5 mm) Bead Color Sorter in **Style B** (matte white + anthracite 3D-printed parts + 3 mm smoked acrylic & 3 mm MDF laser-cut panels).

- **3D Printer:** Bambu Lab P1S (all 19 STL parts verified watertight, `0` degenerate faces, and `<= 250 × 250 × 250 mm`).
- **Laser Cutter:** Atomstack A40 Max (all 6 SVG/DXF panels verified `<= 800 × 400 mm`).
- **Step-by-step Danish build guide:** See [`../BYGGEVEJLEDNING.md`](../BYGGEVEJLEDNING.md).

![Full 3-Module Style B Machine](renders/full_machine_m1_m2_m3_iso.png)

---

## Global Coordinate System (`params.py` & `params_m3.py`)

| Reference | X (mm) | Y (mm) | Z (mm) | Notes |
|---|---:|---:|---:|---|
| Tabletop (bottom of M3 MDF base) | — | — | `0.0` | Global datum |
| Elevated M1/M2 Bridge Deck top | `[-105, 395]` | `[-235, 105]` | `117.0` | M1 & M2 sit at `Z = 117.0 mm` |
| Module 1 Bowl Center | `0.0` | `0.0` | `117.0..248.0` | Ø190 mm cast base + Ø185 mm bowl |
| Module 2 Bead Wheel & Drop Tube | `172.0` | `-84.9` | `117.0` exit | Ø6.8 mm bore through Ø12 mm deck hole |
| Module 3 Bin Rim Top | `172.0 ± 80` | `-84.9 ± 80` | `107.0` | **`7.00 mm`** drop clearance to deck bottom (`114.0 mm`) |

---

## Module 3 — XY Moving 6×6 (36-Bin) Stage & Bridge (`module3_xy_frame/`)

![Module 3 Exploded View](renders/m3_xy_frame_exploded.png)
![Module 3 Laser-Cut Panels](renders/m3_laser_cut_panels_preview.png)

### 3D-Printed Parts (8 STLs + STEPs — all verified watertight & P1S-ready)
- `m3_color_bin.step/.stl` (×36): `30.5 × 30.5 × 36.0 mm` (~26.1 cm³, ~160 Hama Midi beads/bin, rounded bottom fillets + front label recess)
- `m3_bin_tray.step/.stl` (×1): `200.0 × 200.0 × 13.0 mm` (6×6 grid carrier tray, 32.0 mm pitch)
- `m3_corner_motor_mount.step/.stl` (×1): `47.0 × 166.0 × 29.0 mm` (X NEMA 17 + 2× Ø8 mm rod clamps + `X_END`)
- `m3_corner_idler_mount.step/.stl` (×1): `40.0 × 166.0 × 30.0 mm` (GT2 idler + M3 belt tensioner + 2× Ø8 mm rod clamps)
- `m3_x_carriage_rail.step/.stl` (×1): `100.0 × 164.0 × 26.0 mm` (4× X LM8UU + GT2 clamp)
- `m3_y_end_mount.step/.stl` (×2): `104.0 × 46.0 × 18.0 mm` (Y NEMA 17 / idler + 2× Ø8 mm Y-rod clamps + `Y_END`)
- `m3_y_carriage_block.step/.stl` (×1): `104.0 × 96.0 × 28.0 mm` (4× Y LM8UU + GT2 clamp + 80×80 mm tray mount)
- `m3_m2_bridge_pillar.step/.stl` (×6): `24.0 × 28.0 × 111.0 mm` (fluted Style B columns supporting the M1/M2 bridge deck)

### Laser-Cut Panels (4 SVGs + DXFs — all verified `<= 800 × 400 mm`)
- `m3_base_plate_mdf.svg/.dxf`: `500.0 × 390.0 mm` (3 mm MDF main chassis base)
- `m3_y_subframe_mdf.svg/.dxf`: `104.0 × 326.0 mm` (3 mm MDF Y-axis stiffener rail)
- `m3_bridge_deck_acrylic.svg/.dxf`: `500.0 × 340.0 mm` (3 mm smoked acrylic M1/M2 bridge deck)
- `m3_side_shields_acrylic.svg/.dxf`: `680.0 × 230.0 mm` (3 mm smoked acrylic left, right & rear shields)

### Verification Proof
- **36/36 bins reachable:** `0.0000 mm` max drop-tube center error across all `(col 0..5, row 0..5)`.
- **Available mechanical stroke:** `X = 194.0 mm`, `Y = 184.0 mm` (vs `160.0 mm` active / `168.0 mm` nominal).
- **Zero collisions:** Minimum `14.00 mm` clearance between moving tray and all 6 bridge pillars; `7.00 mm` vertical drop clearance.
