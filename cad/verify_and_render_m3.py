"""
Programmatic verification & multi-angle Style B rendering for Module 3
(XY Moving 6x6 = 36-Bin Stage + Elevated M1/M2 Bridge) and the complete 3-module
Hama Midi (5 mm) Bead Color Sorter.

Outputs:
  cad/renders/full_machine_m1_m2_m3_iso.png
  cad/renders/m3_xy_frame_exploded.png
  cad/renders/m3_laser_cut_panels_preview.png
"""
import math
from pathlib import Path
import numpy as np
import trimesh
import ezdxf
import pyvista as pv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

import params as P
import params_m3 as M3
import verify_and_render as VR

CAD_DIR = Path(__file__).parent
M1_DIR = CAD_DIR / "module1_bowl_feeder"
M2_DIR = CAD_DIR / "module2_color_module"
M3_DIR = CAD_DIR / "module3_xy_frame"
RENDERS_DIR = CAD_DIR / "renders"
RENDERS_DIR.mkdir(exist_ok=True)

# Style B palette
COL_WHITE = "#F3F4F6"
COL_DARK = "#2B303A"
COL_TPU = "#1F242B"
COL_ACRYLIC = "#4A5568"
COL_MDF = "#C9A679"
COL_STEEL = "#B8C2CC"
COL_COPPER = "#B87333"
COL_NEMA = "#1A1D21"
COL_BELT = "#1E2229"
COL_PCB = "#1B5E3A"

# 36 Vibrant Hama Midi bead colors (6x6 rainbow palette for hero render!)
HAMA_36_COLORS = [
    "#E63946", "#D62828", "#F77F00", "#FCBF49", "#FFE66D", "#F4A261",
    "#2A9D8F", "#264653", "#06D6A0", "#52B788", "#8AC926", "#A7C957",
    "#118AB2", "#0077B6", "#00B4D8", "#48CAE4", "#023E8A", "#3A86FF",
    "#8338EC", "#7209B7", "#9B5DE5", "#C77DFF", "#F15BB5", "#FF006E",
    "#FF99C8", "#FFB5A7", "#E5989B", "#B5838D", "#6D6875", "#8D99AE",
    "#F8F9FA", "#E9ECEF", "#ADB5BD", "#495057", "#212529", "#7F4F24",
]


def verify_module3():
    print("=" * 72)
    print("1. MODULE 3 STL WATERTIGHT, MANIFOLD & BAMBU LAB P1S (<= 250 mm) CHECK")
    print("=" * 72)
    stls = sorted(M3_DIR.glob("*.stl"))
    assert len(stls) >= 8, f"Expected >= 8 Module 3 STLs, found {len(stls)}"

    all_ok = True
    for p in stls:
        mesh = trimesh.load(str(p))
        bb = mesh.bounds
        sz = bb[1] - bb[0]
        wt = bool(mesh.is_watertight)
        areas = mesh.area_faces
        degen = int(np.sum(areas < 1e-9))
        fits_p1s = bool(np.all(sz <= 250.0))
        ok = wt and (degen == 0) and fits_p1s
        all_ok = all_ok and ok
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {p.name:30s} | {sz[0]:6.2f} x {sz[1]:6.2f} x {sz[2]:6.2f} mm | watertight={wt} | degen={degen} | P1S={fits_p1s}")

    print("\n" + "=" * 72)
    print("2. ATOMSTACK A40 MAX (<= 800 x 400 mm) LASER-CUT DXF CHECK")
    print("=" * 72)
    dxfs = sorted(M3_DIR.glob("*.dxf"))
    assert len(dxfs) >= 4, f"Expected >= 4 Module 3 DXFs, found {len(dxfs)}"
    for p in dxfs:
        doc = ezdxf.readfile(str(p))
        msp = doc.modelspace()
        xs, ys = [], []
        for e in msp:
            if e.dxftype() == "LWPOLYLINE":
                for pt in e.get_points():
                    xs.append(pt[0]); ys.append(pt[1])
            elif e.dxftype() == "CIRCLE":
                cx, cy = e.dxf.center.x, e.dxf.center.y
                r = e.dxf.radius
                xs.extend([cx - r, cx + r]); ys.extend([cy - r, cy + r])
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        fits_a40 = (w <= 800.0 and h <= 400.0)
        all_ok = all_ok and fits_a40
        print(f"  [{'PASS' if fits_a40 else 'FAIL'}] {p.name:30s} | {w:6.2f} x {h:6.2f} mm | A40_Max={fits_a40}")

    print("\n" + "=" * 72)
    print("3. EXACT 36-BIN REACHABILITY, COLLISION & DROP-CLEARANCE PROOF")
    print("=" * 72)
    max_err = 0.0
    min_pillar_clear = 1e9
    xs_tray, ys_tray = [], []

    for row in range(M3.BIN_ROWS):
        for col in range(M3.BIN_COLS):
            xt, yt = M3.tray_center_for_bin(col, row)
            xs_tray.append(xt); ys_tray.append(yt)
            bx, by = M3.bin_center_in_global(col, row, xt, yt)
            err = math.hypot(bx - M3.X_DROP, by - M3.Y_DROP)
            max_err = max(max_err, err)

            # Check tray outer AABB against all 6 bridge pillars
            tx0, tx1 = xt - M3.TRAY_W / 2.0, xt + M3.TRAY_W / 2.0
            ty0, ty1 = yt - M3.TRAY_W / 2.0, yt + M3.TRAY_W / 2.0
            for (px, py) in M3.PILLAR_POSITIONS:
                px0, px1 = px - M3.PILLAR_W / 2.0, px + M3.PILLAR_W / 2.0
                py0, py1 = py - M3.PILLAR_D / 2.0, py + M3.PILLAR_D / 2.0
                dx = max(0.0, max(px0 - tx1, tx0 - px1))
                dy = max(0.0, max(py0 - ty1, ty0 - py1))
                dist = math.hypot(dx, dy)
                min_pillar_clear = min(min_pillar_clear, dist)

    req_x_stroke = max(xs_tray) - min(xs_tray)
    req_y_stroke = max(ys_tray) - min(ys_tray)
    # Mechanical available stroke along X and Y rods
    x_usable = M3.X_ROD_LEN - 30.0  # 15 mm clamp per side
    x_avail_stroke = x_usable - (72.0 + M3.LM8UU_LEN)  # 96 mm carriage span
    y_usable = M3.Y_ROD_LEN - 28.0  # 14 mm clamp per side
    y_avail_stroke = y_usable - (M3.Y_LM8UU_SPACING + M3.LM8UU_LEN)  # 88 mm carriage span

    drop_gap = M3.M3_DECK_Z_BOT - M3.M3_BIN_Z_TOP

    print(f"  Bins verified               : 36 / 36 (6 x 6 grid, pitch {M3.BIN_PITCH:.1f} mm)")
    print(f"  Max drop-center error       : {max_err:.4f} mm (target 0.0000 mm)")
    print(f"  Required XY stroke          : X = {req_x_stroke:.1f} mm, Y = {req_y_stroke:.1f} mm")
    print(f"  Available mechanical stroke : X = {x_avail_stroke:.1f} mm, Y = {y_avail_stroke:.1f} mm (nominal 168.0 mm)")
    print(f"  Min tray-to-pillar clearance: {min_pillar_clear:.2f} mm across all 36 bin positions (> 0 = zero collision)")
    print(f"  Vertical drop clearance     : {drop_gap:.2f} mm (bin rim Z={M3.M3_BIN_Z_TOP:.1f} to deck bottom Z={M3.M3_DECK_Z_BOT:.1f} mm)")

    assert max_err < 1e-6, f"Drop center error {max_err} > 0!"
    assert x_avail_stroke >= M3.STROKE_NOMINAL, "Insufficient X stroke!"
    assert y_avail_stroke >= M3.STROKE_NOMINAL, "Insufficient Y stroke!"
    assert min_pillar_clear >= 10.0, f"Pillar clearance too tight: {min_pillar_clear:.2f} mm"
    assert 6.0 <= drop_gap <= 8.0, f"Drop gap {drop_gap} out of 6..8 mm range"
    assert all_ok, "One or more Module 3 checks failed!"
    print("\nALL MODULE 3 VERIFICATION CHECKS PASSED!")


def pv_stl(path: Path) -> pv.PolyData:
    return pv.read(str(path))


def add_m3_stage(pl: pv.Plotter, x_tray: float, y_tray: float, z_explode: float = 0.0,
                 show_shields: bool = True, show_beads: bool = True, show_deck: bool = True):
    """Add full Module 3 XY stage, 36 bins, rods, motors, belts, pillars, and plates."""
    # 1. MDF Base Plate (Z = 0..3)
    base = pv.Box(bounds=(M3.BASE_X0, M3.BASE_X1, M3.BASE_Y0, M3.BASE_Y1, 0.0, M3.M3_BASE_T))
    pl.add_mesh(base, color=COL_MDF, smooth_shading=True, split_sharp_edges=True, roughness=0.7)

    # 2. X-Axis Corner Motor Mount & Idler Mount
    cm = pv_stl(M3_DIR / "m3_corner_motor_mount.stl")
    cm.translate((M3.X_ROD_X0, M3.Y_DROP, M3.M3_BASE_T), inplace=True)
    pl.add_mesh(cm, color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)

    ci = pv_stl(M3_DIR / "m3_corner_idler_mount.stl")
    ci.translate((M3.X_ROD_X1, M3.Y_DROP, M3.M3_BASE_T), inplace=True)
    pl.add_mesh(ci, color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)

    # X NEMA 17 Motor (mounted under/at corner motor mount, body Z = 13..51)
    xm = pv.Box(bounds=(M3.X_ROD_X0 - 23.15, M3.X_ROD_X0 + 19.15,
                        M3.Y_DROP - 21.15, M3.Y_DROP + 21.15,
                        13.0, 51.0))
    pl.add_mesh(xm, color=COL_NEMA, smooth_shading=True, split_sharp_edges=True)

    # 2x Ø8 mm Hardened Steel X-Rods
    for ry in (M3.X_ROD_Y0, M3.X_ROD_Y1):
        rod = pv.Cylinder(center=(M3.X_DROP, ry, M3.M3_X_ROD_Z), direction=(1, 0, 0),
                          radius=4.0, height=M3.X_ROD_LEN, resolution=24)
        pl.add_mesh(rod, color=COL_STEEL, metallic=0.85, roughness=0.2)

    # X GT2 Belt loop (visual band)
    for dy in (-6.0, 6.0):
        belt = pv.Box(bounds=(M3.X_ROD_X0, M3.X_ROD_X1,
                              M3.X_BELT_Y + dy - 0.8, M3.X_BELT_Y + dy + 0.8,
                              M3.M3_X_ROD_Z - 3.0, M3.M3_X_ROD_Z + 3.0))
        pl.add_mesh(belt, color=COL_BELT)

    # 3. X-Carriage Rail + MDF Y-Subframe + 2x Y-End Mounts + Y-Rods + Y NEMA 17
    z_xcar = z_explode * 0.35
    xc = pv_stl(M3_DIR / "m3_x_carriage_rail.stl")
    xc.translate((x_tray, M3.Y_DROP, 10.0 + z_xcar), inplace=True)
    pl.add_mesh(xc, color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.2)

    ysub = pv.Box(bounds=(x_tray - 52.0, x_tray + 52.0,
                          M3.Y_DROP - 163.0, M3.Y_DROP + 163.0,
                          36.0 + z_xcar, 39.0 + z_xcar))
    pl.add_mesh(ysub, color=COL_MDF, smooth_shading=True, split_sharp_edges=True, roughness=0.7)

    ye_base = pv_stl(M3_DIR / "m3_y_end_mount.stl")
    for dy in (-140.0, 140.0):
        ye = ye_base.copy()
        ye.translate((x_tray, M3.Y_DROP + dy, 39.0 + z_xcar), inplace=True)
        pl.add_mesh(ye, color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)

    # Y NEMA 17 (compact 34 mm pancake mounted under rear Y-end bracket)
    ym = pv.Box(bounds=(x_tray - 21.15, x_tray + 21.15,
                        M3.Y_DROP - 140.0 - 21.15, M3.Y_DROP - 140.0 + 21.15,
                        8.0 + z_xcar, 36.0 + z_xcar))
    pl.add_mesh(ym, color=COL_NEMA, smooth_shading=True, split_sharp_edges=True)

    # 2x Ø8 mm Y-Rods + Y GT2 Belt
    for rx in (-M3.Y_ROD_SPACING / 2.0, M3.Y_ROD_SPACING / 2.0):
        rod = pv.Cylinder(center=(x_tray + rx, M3.Y_DROP, M3.M3_Y_ROD_Z + z_xcar),
                          direction=(0, 1, 0), radius=4.0, height=M3.Y_ROD_LEN, resolution=24)
        pl.add_mesh(rod, color=COL_STEEL, metallic=0.85, roughness=0.2)
    for dx in (-5.5, 5.5):
        belt = pv.Box(bounds=(x_tray + dx - 0.8, x_tray + dx + 0.8,
                              M3.Y_DROP - 140.0, M3.Y_DROP + 140.0,
                              M3.M3_Y_ROD_Z - 3.0 + z_xcar, M3.M3_Y_ROD_Z + 3.0 + z_xcar))
        pl.add_mesh(belt, color=COL_BELT)

    # 4. Y-Carriage Block
    z_ycar = z_explode * 0.75
    yc = pv_stl(M3_DIR / "m3_y_carriage_block.stl")
    yc.translate((x_tray, y_tray, 40.0 + z_ycar), inplace=True)
    pl.add_mesh(yc, color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.2)

    # 5. 6x6 Bin Carrier Tray + 36 Removable Color Bins
    z_tray = z_explode * 1.15
    tray = pv_stl(M3_DIR / "m3_bin_tray.stl")
    tray.translate((x_tray, y_tray, M3.M3_TRAY_Z_BOT + z_tray), inplace=True)
    pl.add_mesh(tray, color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)

    bin_base = pv_stl(M3_DIR / "m3_color_bin.stl")
    z_bins = z_explode * 1.65
    idx = 0
    for r in range(M3.BIN_ROWS):
        for c in range(M3.BIN_COLS):
            bx, by = M3.bin_center_in_global(c, r, x_tray, y_tray)
            bm = bin_base.copy()
            bm.translate((bx, by, M3.M3_BIN_Z_BOT + z_bins), inplace=True)
            pl.add_mesh(bm, color="#E8ECEF", smooth_shading=True, split_sharp_edges=True, specular=0.12)
            if show_beads:
                # Add a neat colorful cluster of Hama Midi beads inside each bin!
                col_hex = HAMA_36_COLORS[idx % len(HAMA_36_COLORS)]
                for (ox, oy, oz) in [(-6, -5, 25), (6, -5, 26), (0, 6, 26), (-5, 5, 31), (5, 4, 31), (0, -3, 32)]:
                    bead = pv.Cylinder(
                        center=(bx + ox, by + oy, M3.M3_BIN_Z_BOT + z_bins + oz),
                        direction=(0.3, -0.2, 0.9), radius=2.5, height=5.0, resolution=12
                    )
                    pl.add_mesh(bead, color=col_hex, smooth_shading=True, specular=0.25)
            idx += 1

    # 6. 6x Style B Bridge Pillars
    pil_base = pv_stl(M3_DIR / "m3_m2_bridge_pillar.stl")
    for (px, py) in M3.PILLAR_POSITIONS:
        pm = pil_base.copy()
        pm.translate((px, py, M3.M3_BASE_T), inplace=True)
        pl.add_mesh(pm, color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.2)

    # 7. Style B Smoked Acrylic Bridge Deck (Z = 114..117)
    if show_deck:
        z_dk = z_explode * 2.25
        deck = pv.Box(bounds=(M3.DECK_X0, M3.DECK_X1, M3.DECK_Y0, M3.DECK_Y1,
                              M3.M3_DECK_Z_BOT + z_dk, M3.M3_DECK_Z_TOP + z_dk))
        pl.add_mesh(deck, color=COL_ACRYLIC, opacity=0.25, smooth_shading=True, split_sharp_edges=True, specular=0.5)

    # 8. Optional Style B Smoked Acrylic Side & Rear Shields
    if show_shields:
        # Left & Right & Rear shields
        sh_l = pv.Box(bounds=(M3.DECK_X0, M3.DECK_X0 + 3.0, M3.DECK_Y0, M3.DECK_Y1, M3.M3_BASE_T, M3.M3_DECK_Z_BOT))
        sh_r = pv.Box(bounds=(M3.DECK_X1 - 3.0, M3.DECK_X1, M3.DECK_Y0, M3.DECK_Y1, M3.M3_BASE_T, M3.M3_DECK_Z_BOT))
        sh_b = pv.Box(bounds=(M3.DECK_X0 + 3.0, M3.DECK_X1 - 3.0, M3.DECK_Y0, M3.DECK_Y0 + 3.0, M3.M3_BASE_T, M3.M3_DECK_Z_BOT))
        for sh in (sh_l, sh_r, sh_b):
            pl.add_mesh(sh, color=COL_ACRYLIC, opacity=0.24, smooth_shading=True, split_sharp_edges=True, specular=0.5)


def add_m1_m2_elevated(pl: pv.Plotter, z0: float):
    """Add Module 1 + Module 2 meshes elevated onto Module 3's bridge deck at Z = z0."""
    def put(mesh: pv.PolyData, **kwargs):
        m = mesh.copy()
        m.translate((0.0, 0.0, z0), inplace=True)
        pl.add_mesh(m, **kwargs)

    # Module 1
    put(pv_stl(M1_DIR / "m1_cast_base_shell.stl"), color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    for ft in VR.place_rubber_feet_pv(M1_DIR / "m1_rubber_foot_tpu.stl"):
        put(ft, color=COL_TPU, smooth_shading=True, split_sharp_edges=True)
    for lg in VR.place_flexure_legs_pv(M1_DIR / "m1_flexure_leg.stl"):
        put(lg, color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.2)
    put(VR.make_pot_magnet_pv(), color=COL_COPPER, smooth_shading=True, split_sharp_edges=True, metallic=0.6, roughness=0.3)
    put(VR.make_armature_disc_pv(), color=COL_STEEL, smooth_shading=True, split_sharp_edges=True, metallic=0.7, roughness=0.25)
    put(pv_stl(M1_DIR / "m1_spiral_bowl.stl"), color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    put(pv_stl(M1_DIR / "m1_exit_chute.stl"), color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    put(VR.make_acrylic_lid_pv(P.M1_BOWL_Z1), color=COL_ACRYLIC, opacity=0.35, smooth_shading=True, split_sharp_edges=True, specular=0.5)

    # Module 2
    put(pv_stl(M2_DIR / "m2_housing_body.stl"), color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    put(pv_stl(M2_DIR / "m2_dark_chamber_cover.stl"), color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    put(pv_stl(M2_DIR / "m2_bead_wheel.stl"), color=COL_DARK, smooth_shading=True, split_sharp_edges=True, specular=0.2)
    put(pv_stl(M2_DIR / "m2_tpu_wiper.stl"), color=COL_TPU, smooth_shading=True, split_sharp_edges=True)
    put(VR.make_side_acrylic_pv(), color=COL_ACRYLIC, opacity=0.32, smooth_shading=True, split_sharp_edges=True, specular=0.5)
    nema_body, nema_shaft = VR.make_nema17_pv()
    put(nema_body, color=COL_NEMA, smooth_shading=True, split_sharp_edges=True)
    put(nema_shaft, color=COL_STEEL, smooth_shading=True, split_sharp_edges=True, metallic=0.8)

    # Main Controller Tray + PCB stand-in
    put(pv_stl(M2_DIR / "m2_controller_tray.stl"), color=COL_WHITE, smooth_shading=True, split_sharp_edges=True, specular=0.15)
    mpcb, esp, tmcs = VR.make_main_pcb_pv()
    put(mpcb, color=COL_PCB)
    put(esp, color=COL_STEEL, metallic=0.7)
    for t in tmcs:
        put(t, color="#2D3436")


def render_full_machine_iso():
    pl = VR.setup_plotter((1800, 1250))
    # Place tray slightly forward-right (+X, +Y) so all 36 colorful bins are gloriously visible from the front-isometric angle!
    add_m3_stage(pl, x_tray=M3.X_DROP + 32.0, y_tray=M3.Y_DROP + 48.0, z_explode=0.0,
                 show_shields=True, show_beads=True, show_deck=True)
    add_m1_m2_elevated(pl, z0=M3.M3_DECK_Z_TOP)

    pl.camera_position = [
        (650.0, 560.0, 540.0),    # front-right-elevated hero view
        (135.0, -55.0, 120.0),    # focal center of full 3-module machine
        (0.0, 0.0, 1.0),
    ]
    pl.add_text("Hama Midi Color Sorter — Complete Style B Machine (M1 Bowl + M2 Dark Chamber + M3 36-Bin XY)",
                position="upper_left", font_size=13, color="#1A202C")
    out = RENDERS_DIR / "full_machine_m1_m2_m3_iso.png"
    pl.screenshot(str(out))
    pl.close()
    print(f"Rendered {out}")


def render_m3_exploded():
    pl = VR.setup_plotter((1800, 1250))
    add_m3_stage(pl, x_tray=M3.X_DROP, y_tray=M3.Y_DROP, z_explode=52.0,
                 show_shields=False, show_beads=True, show_deck=True)

    pl.camera_position = [
        (680.0, 520.0, 520.0),
        (150.0, -80.0, 130.0),
        (0.0, 0.0, 1.0),
    ]
    pl.add_text("Module 3 — XY Moving 6x6 (36-Bin) Stage & Bridge Deck (Exploded View)",
                position="upper_left", font_size=13, color="#1A202C")
    out = RENDERS_DIR / "m3_xy_frame_exploded.png"
    pl.screenshot(str(out))
    pl.close()
    print(f"Rendered {out}")


def render_m3_laser_preview():
    panels = [
        ("m3_base_plate_mdf.dxf", "MDF Base Plate (3 mm MDF, 500 x 390 mm)", "#D4B483"),
        ("m3_bridge_deck_acrylic.dxf", "Bridge Deck (3 mm Smoked Acrylic, 500 x 340 mm)", "#4A5568"),
        ("m3_side_shields_acrylic.dxf", "Side & Rear Shields (3 mm Smoked Acrylic, 680 x 230 mm)", "#4A5568"),
        ("m3_y_subframe_mdf.dxf", "Y-Subframe Stiffener (3 mm MDF, 104 x 326 mm)", "#D4B483"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=140)
    fig.patch.set_facecolor("#F8FAFC")
    fig.suptitle("Module 3 — Atomstack A40 Max Laser-Cut Panels (All <= 800 x 400 mm)",
                 fontsize=15, fontweight="bold", color="#1E293B", y=0.97)

    for ax, (fname, title, fill_col) in zip(axes.flat, panels):
        doc = ezdxf.readfile(str(M3_DIR / fname))
        msp = doc.modelspace()
        ax.set_facecolor("#FFFFFF")
        ax.set_aspect("equal", "box")
        xs, ys = [], []
        for e in msp:
            if e.dxftype() == "LWPOLYLINE":
                pts = [(pt[0], pt[1]) for pt in e.get_points()]
                px = [p[0] for p in pts]; py = [p[1] for p in pts]
                xs.extend(px); ys.extend(py)
                ax.fill(px, py, facecolor=fill_col, alpha=0.22, edgecolor="#DC2626", linewidth=1.2)
            elif e.dxftype() == "CIRCLE":
                cx, cy, r = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
                xs.extend([cx - r, cx + r]); ys.extend([cy - r, cy + r])
                circ = patches.Circle((cx, cy), r, facecolor="#FFFFFF", edgecolor="#DC2626", linewidth=1.1)
                ax.add_patch(circ)
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        ax.set_xlim(min(xs) - 20, max(xs) + 20)
        ax.set_ylim(min(ys) - 20, max(ys) + 20)
        ax.set_title(f"{title}", fontsize=11, fontweight="bold", color="#1E293B", pad=8)
        ax.set_xlabel("X (mm)", fontsize=9, color="#475569")
        ax.set_ylabel("Y (mm)", fontsize=9, color="#475569")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.text(0.98, 0.04, f"{w:.0f} x {h:.0f} mm (PASS A40 Max)",
                transform=ax.transAxes, ha="right", va="bottom",
                fontsize=9, fontweight="bold", color="#047857",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#ECFDF5", edgecolor="#10B981"))

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = RENDERS_DIR / "m3_laser_cut_panels_preview.png"
    plt.savefig(str(out), dpi=140)
    plt.close()
    print(f"Rendered {out}")


def main():
    verify_module3()
    render_full_machine_iso()
    render_m3_exploded()
    render_m3_laser_preview()


if __name__ == "__main__":
    main()
