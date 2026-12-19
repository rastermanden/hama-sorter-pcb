"""
Build all Module 3 (Style B XY Moving 6x6 = 36-Bin Frame + Elevated M1/M2 Bridge)
3D-printed STEP/STL parts (Bambu Lab P1S <= 250 mm) and laser-cut SVG/DXF panels
(Atomstack A40 Max <= 800 x 400 mm).
"""
import os
import math
import cadquery as cq
import ezdxf
import svgwrite

import params as P
import params_m3 as M3

OUT_DIR = os.path.join(os.path.dirname(__file__), "module3_xy_frame")
os.makedirs(OUT_DIR, exist_ok=True)


def export_part(solid: cq.Workplane, name: str):
    step_path = os.path.join(OUT_DIR, f"{name}.step")
    stl_path = os.path.join(OUT_DIR, f"{name}.stl")
    cq.exporters.export(solid, step_path)
    cq.exporters.export(solid, stl_path, tolerance=0.04, angularTolerance=0.1)
    print(f"Exported {name}.step & {name}.stl")


# =============================================================================
# 1. Removable Color Bin (print 36x): 30.5 x 30.5 x 36.0 mm
# =============================================================================
def build_color_bin() -> cq.Workplane:
    w = M3.BIN_OUTER_W
    h = M3.BIN_H
    t = M3.BIN_WALL
    fl = M3.BIN_FLOOR_T
    iw = w - 2 * t

    # Outer shell centered at (0, 0), Z = 0..h
    outer = (
        cq.Workplane("XY")
        .rect(w, w)
        .extrude(h)
        .edges("|Z")
        .fillet(1.6)
    )
    # Inner cavity with smooth rounded bottom for easy pouring (fillet vertical >= bottom to avoid tessellation slivers)
    cavity = (
        cq.Workplane("XY")
        .workplane(offset=fl)
        .rect(iw, iw)
        .extrude(h - fl + 1.0)
        .edges("|Z")
        .fillet(2.4)
        .edges("<Z")
        .fillet(1.8)
    )
    bin_solid = outer.cut(cavity)

    # Subtle front label recess (20 x 6.5 x 0.6 mm) near top (extends 0.5 mm past outer face to avoid coplanar seam)
    recess = (
        cq.Workplane("XZ")
        .workplane(offset=-w / 2.0 - 0.5)
        .center(0, h - 7.5)
        .rect(20.0, 6.5)
        .extrude(1.1)
    )
    bin_solid = bin_solid.cut(recess)
    return bin_solid


# =============================================================================
# 2. 6x6 Bin Carrier Tray (print 1x): 200.0 x 200.0 x 13.0 mm
# =============================================================================
def build_bin_tray() -> cq.Workplane:
    tw = M3.TRAY_W
    fl = M3.TRAY_FLOOR_T
    wh = M3.TRAY_WALL_H
    dh = M3.TRAY_DIV_H
    dt = M3.TRAY_DIV_T
    pitch = M3.BIN_PITCH

    # Base floor plate (Z = 0..fl)
    tray = (
        cq.Workplane("XY")
        .rect(tw, tw)
        .extrude(fl)
        .edges("|Z")
        .fillet(3.0)
    )

    # Outer perimeter rim (Z = fl .. fl + wh), inner span = 6 * 32.0 + 0.6 = 192.6 mm -> wall = 3.7 mm
    inner_span = M3.BIN_COLS * pitch + 0.6
    rim = (
        cq.Workplane("XY")
        .workplane(offset=fl)
        .rect(tw, tw)
        .extrude(wh)
        .edges("|Z")
        .fillet(3.0)
        .cut(
            cq.Workplane("XY")
            .workplane(offset=fl - 0.1)
            .rect(inner_span, inner_span)
            .extrude(wh + 0.2)
        )
    )
    tray = tray.union(rim)

    # Internal 5x5 grid dividers (Z = fl .. fl + dh)
    for i in range(1, M3.BIN_COLS):
        pos = (i - M3.BIN_COLS / 2.0) * pitch
        # Divider along Y (at X = pos)
        div_x = (
            cq.Workplane("XY")
            .workplane(offset=fl)
            .center(pos, 0.0)
            .rect(dt, inner_span + 0.4)
            .extrude(dh)
        )
        # Divider along X (at Y = pos)
        div_y = (
            cq.Workplane("XY")
            .workplane(offset=fl)
            .center(0.0, pos)
            .rect(inner_span + 0.4, dt)
            .extrude(dh)
        )
        tray = tray.union(div_x).union(div_y)

    # 4x M3 mounting holes (80 x 80 mm pitch) through floor with countersunk recess
    hp = M3.TRAY_MOUNT_PITCH / 2.0
    hole_pts = [(-hp, -hp), (hp, -hp), (-hp, hp), (hp, hp)]
    tray = (
        tray.faces("<Z")
        .workplane()
        .pushPoints(hole_pts)
        .hole(P.M3_CLEAR)
    )
    # Recessed M3 screw head pockets on top of floor so bins sit 100% flat
    for hx, hy in hole_pts:
        cb = (
            cq.Workplane("XY")
            .workplane(offset=fl - 1.4)
            .center(hx, hy)
            .circle(3.3)
            .extrude(2.0)
        )
        tray = tray.cut(cb)

    return tray


# =============================================================================
# 3. X-Axis Corner Motor Mount (print 1x): holds 2x X-rods, X NEMA 17, X_END
#    Local coords: centered at X = X_ROD_X0 (12.0), Y = Y_DROP (-84.9), Z = M3_BASE_T (3.0)
#    Built in part-local coords (0, 0, 0) at bottom center for clean printing!
# =============================================================================
def build_corner_motor_mount() -> cq.Workplane:
    rod_z = M3.M3_X_ROD_Z - M3.M3_BASE_T      # 19.0 mm above base plate
    rod_half = M3.X_ROD_SPACING / 2.0         # 70.0 mm
    span_y = M3.X_ROD_SPACING + 26.0          # 166.0 mm (<= 250 mm)
    depth_x = 46.0                            # -23..+23 mm around X_ROD_X0

    # Base flange plate (6 mm thick)
    part = (
        cq.Workplane("XY")
        .rect(depth_x, span_y)
        .extrude(6.0)
        .edges("|Z")
        .fillet(2.5)
    )

    # Two Ø8 mm X-rod clamp towers at Y = +/- 70.0 mm
    for sy in (-rod_half, rod_half):
        tower = (
            cq.Workplane("XY")
            .center(0.0, sy)
            .rect(24.0, 22.0)
            .extrude(rod_z + 10.0)
            .edges("|Z")
            .fillet(2.0)
        )
        part = part.union(tower)

    # Central NEMA 17 mounting pedestal (motor sits underneath/side with shaft up to Z=rod_z)
    # Compact horizontal shelf at Z=4..10 mm with NEMA 17 pattern centered at (0, 0)
    # Motor body sits on -X side (outside rod end) -> center at X = -8.0, Y = 0.0, shaft pointing +Z
    motor_block = (
        cq.Workplane("XY")
        .center(-2.0, 0.0)
        .rect(44.0, 48.0)
        .extrude(10.0)
        .edges("|Z")
        .fillet(2.0)
    )
    part = part.union(motor_block)

    # X_END microswitch boss on +X side at Y = +36.0 mm
    endstop_boss = (
        cq.Workplane("XY")
        .center(14.0, 36.0)
        .rect(18.0, 20.0)
        .extrude(rod_z + 4.0)
        .edges("|Z")
        .fillet(1.5)
    )
    part = part.union(endstop_boss)

    # Cut Ø8.15 mm horizontal rod bores along X at Y = +/- 70.0, Z = rod_z
    for sy in (-rod_half, rod_half):
        bore = (
            cq.Workplane("YZ")
            .workplane(offset=-16.0)
            .center(sy, rod_z)
            .circle(M3.ROD_FIT_D / 2.0)
            .extrude(34.0)
        )
        # Top M3 set-screw hole into rod bore
        setscrew = (
            cq.Workplane("XY")
            .workplane(offset=rod_z)
            .center(0.0, sy)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(12.0)
        )
        part = part.cut(bore).cut(setscrew)

    # Cut NEMA 17 pilot (Ø22.5 mm) & 4x M3 bolt holes (31.0 mm pitch) centered at (-2.0, 0.0)
    pilot = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(-2.0, 0.0)
        .circle(P.NEMA17_PILOT_D / 2.0)
        .extrude(14.0)
    )
    part = part.cut(pilot)
    bp = P.NEMA17_BOLT_PITCH / 2.0
    for bx in (-bp, bp):
        for by in (-bp, bp):
            mh = (
                cq.Workplane("XY")
                .workplane(offset=-1.0)
                .center(-2.0 + bx, by)
                .circle(P.M3_CLEAR / 2.0)
                .extrude(14.0)
            )
            part = part.cut(mh)

    # Cut X_END M2.5 holes (9.5 mm pitch along Y) on top of endstop boss
    for ey in (36.0 - M3.ENDSTOP_PITCH / 2.0, 36.0 + M3.ENDSTOP_PITCH / 2.0):
        eh = (
            cq.Workplane("XY")
            .workplane(offset=rod_z - 4.0)
            .center(14.0, ey)
            .circle(P.M25_INSERT_D / 2.0)
            .extrude(10.0)
        )
        part = part.cut(eh)

    # Cut 4x M3 base-plate mounting holes (heat-set inserts from bottom)
    for mx in (-16.0, 16.0):
        for my in (-52.0, 52.0):
            bh = (
                cq.Workplane("XY")
                .workplane(offset=-0.5)
                .center(mx, my)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.0)
            )
            part = part.cut(bh)

    return part


# =============================================================================
# 4. X-Axis Corner Idler + Belt Tensioner Mount (print 1x)
#    Part-local origin at X = X_ROD_X1 (332.0), Y = Y_DROP (-84.9), Z = M3_BASE_T (3.0)
# =============================================================================
def build_corner_idler_mount() -> cq.Workplane:
    rod_z = M3.M3_X_ROD_Z - M3.M3_BASE_T      # 19.0 mm
    rod_half = M3.X_ROD_SPACING / 2.0         # 70.0 mm
    span_y = M3.X_ROD_SPACING + 26.0          # 166.0 mm
    depth_x = 40.0

    part = (
        cq.Workplane("XY")
        .rect(depth_x, span_y)
        .extrude(6.0)
        .edges("|Z")
        .fillet(2.5)
    )

    # Two Ø8 mm X-rod clamp towers
    for sy in (-rod_half, rod_half):
        tower = (
            cq.Workplane("XY")
            .center(0.0, sy)
            .rect(24.0, 22.0)
            .extrude(rod_z + 10.0)
            .edges("|Z")
            .fillet(2.0)
        )
        part = part.union(tower)

    # Central GT2 20T idler fork + M3 tensioner housing
    idler_block = (
        cq.Workplane("XY")
        .center(2.0, 0.0)
        .rect(34.0, 28.0)
        .extrude(rod_z + 11.0)
        .edges("|Z")
        .fillet(2.0)
    )
    part = part.union(idler_block)

    # Cut idler slot (clears 20T GT2 idler: OD 18 mm, height 8.5 mm, centered at Z = rod_z)
    idler_slot = (
        cq.Workplane("XY")
        .workplane(offset=rod_z - 5.5)
        .center(-2.0, 0.0)
        .rect(26.0, 22.0)
        .extrude(11.0)
    )
    # Vertical M5 idler axle slot (allows 6 mm X belt tensioning)
    axle_slot = (
        cq.Workplane("XY")
        .workplane(offset=4.0)
        .center(0.0, 0.0)
        .slot2D(11.0, 5.2, 0.0)
        .extrude(rod_z + 10.0)
    )
    # Horizontal M3 belt tensioning screw bore from +X end
    tension_bore = (
        cq.Workplane("YZ")
        .workplane(offset=8.0)
        .center(0.0, rod_z)
        .circle(P.M3_CLEAR / 2.0)
        .extrude(16.0)
    )
    part = part.cut(idler_slot).cut(axle_slot).cut(tension_bore)

    # Cut Ø8.15 mm X-rod bores + M3 set-screws
    for sy in (-rod_half, rod_half):
        bore = (
            cq.Workplane("YZ")
            .workplane(offset=-18.0)
            .center(sy, rod_z)
            .circle(M3.ROD_FIT_D / 2.0)
            .extrude(34.0)
        )
        setscrew = (
            cq.Workplane("XY")
            .workplane(offset=rod_z)
            .center(0.0, sy)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(12.0)
        )
        part = part.cut(bore).cut(setscrew)

    # 4x M3 base-plate mounting holes
    for mx in (-13.0, 13.0):
        for my in (-52.0, 52.0):
            bh = (
                cq.Workplane("XY")
                .workplane(offset=-0.5)
                .center(mx, my)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.0)
            )
            part = part.cut(bh)

    return part


# =============================================================================
# 5. X-Carriage Rail Block (print 1x): 104 x 168 x 30 mm (fits Bambu Lab P1S)
#    Rides on 4x X LM8UU bearings, clamps X GT2 belt, and bolts to laser-cut Y-subframe
#    Part-local origin at X = X_tray, Y = Y_DROP, Z = 10.0 (bottom of carriage)
# =============================================================================
def build_x_carriage_rail() -> cq.Workplane:
    z0 = 10.0
    rod_z = M3.M3_X_ROD_Z - z0               # 12.0 mm above carriage bottom
    top_h = 26.0                             # top face at Z = 36.0 mm (Y-subframe sits at 36..39 mm)
    rod_half = M3.X_ROD_SPACING / 2.0        # 70.0 mm
    span_x = 100.0
    span_y = M3.X_ROD_SPACING + 24.0         # 164.0 mm

    # Rigid H-bridge plate
    body = (
        cq.Workplane("XY")
        .rect(span_x, span_y)
        .extrude(top_h)
        .edges("|Z")
        .fillet(3.0)
    )

    # Weight-saving cutouts in the middle flanking the central belt clamp
    for sy in (-36.0, 36.0):
        cutout = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(0.0, sy)
            .rect(62.0, 38.0)
            .extrude(top_h + 2.0)
            .edges("|Z")
            .fillet(4.0)
        )
        body = body.cut(cutout)

    # 4x LM8UU bearing bores along X at Y = +/- 70.0 mm, Z = rod_z
    for sy in (-rod_half, rod_half):
        # Through-bore for Ø8 mm rod clearance
        rod_clear = (
            cq.Workplane("YZ")
            .workplane(offset=-span_x / 2.0 - 1.0)
            .center(sy, rod_z)
            .circle(5.5)
            .extrude(span_x + 2.0)
        )
        body = body.cut(rod_clear)
        # 2x LM8UU pockets (24.4 mm long, Ø15.2 mm) at X = +/- 36.0 mm
        for sx in (-36.0, 36.0):
            pocket = (
                cq.Workplane("YZ")
                .workplane(offset=sx - M3.LM8UU_LEN / 2.0 - 0.2)
                .center(sy, rod_z)
                .circle(M3.LM8UU_OD / 2.0)
                .extrude(M3.LM8UU_LEN + 0.4)
            )
            # Open bottom retention slot so LM8UU snaps in cleanly
            snap_slot = (
                cq.Workplane("XY")
                .workplane(offset=-1.0)
                .center(sx, sy)
                .rect(M3.LM8UU_LEN + 0.4, 10.5)
                .extrude(rod_z - 1.0)
            )
            body = body.cut(pocket).cut(snap_slot)

    # Central X GT2 belt clamp channel (along X at Y = 0, Z = rod_z)
    belt_slot = (
        cq.Workplane("XY")
        .workplane(offset=rod_z - 4.0)
        .center(0.0, 0.0)
        .rect(span_x + 2.0, 3.2)
        .extrude(8.0)
    )
    body = body.cut(belt_slot)

    # 6x M3 heat-set insert holes on top face for bolting the 3 mm MDF Y-subframe
    for mx in (-38.0, 38.0):
        for my in (-56.0, 0.0, 56.0):
            ih = (
                cq.Workplane("XY")
                .workplane(offset=top_h - P.M3_INSERT_DEPTH - 0.5)
                .center(mx, my)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.5)
            )
            body = body.cut(ih)

    return body


# =============================================================================
# 6. Y-Axis End Bracket (print 2x: 1x motor end + 1x idler end -> compact universal)
#    Mounts on top of the 3 mm MDF Y-subframe (Z = 39.0 mm), holds 2x Y-rods at Z = 48.0 mm
#    Part-local origin: Z = 0 at Y-subframe top (Z = 39.0 mm)
# =============================================================================
def build_y_end_mount() -> cq.Workplane:
    rod_z = M3.M3_Y_ROD_Z - 39.0             # 9.0 mm above Y-subframe top
    rod_half = M3.Y_ROD_SPACING / 2.0        # 40.0 mm
    span_x = M3.Y_ROD_SPACING + 24.0         # 104.0 mm
    depth_y = 46.0

    part = (
        cq.Workplane("XY")
        .rect(span_x, depth_y)
        .extrude(18.0)
        .edges("|Z")
        .fillet(2.5)
    )

    # Cut center pocket for Y NEMA 17 flange OR GT2 idler pulley
    center_cut = (
        cq.Workplane("XY")
        .workplane(offset=6.0)
        .center(0.0, 0.0)
        .rect(46.0, 48.0)
        .extrude(14.0)
    )
    part = part.cut(center_cut)

    # Cut NEMA 17 pilot & 4x M3 mounting holes in the 6 mm floor (also serves M5 idler bolt at center)
    pilot = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(P.NEMA17_PILOT_D / 2.0)
        .extrude(10.0)
    )
    part = part.cut(pilot)
    bp = P.NEMA17_BOLT_PITCH / 2.0
    for bx in (-bp, bp):
        for by in (-bp, bp):
            mh = (
                cq.Workplane("XY")
                .workplane(offset=-1.0)
                .center(bx, by)
                .circle(P.M3_CLEAR / 2.0)
                .extrude(10.0)
            )
            part = part.cut(mh)

    # Two Ø8.15 mm Y-rod bores along Y at X = +/- 40.0 mm, Z = rod_z
    for sx in (-rod_half, rod_half):
        bore = (
            cq.Workplane("XZ")
            .workplane(offset=-depth_y / 2.0 - 1.0)
            .center(sx, rod_z)
            .circle(M3.ROD_FIT_D / 2.0)
            .extrude(depth_y + 2.0)
        )
        setscrew = (
            cq.Workplane("XY")
            .workplane(offset=rod_z)
            .center(sx, 0.0)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(12.0)
        )
        part = part.cut(bore).cut(setscrew)

    # 4x M3 mounting holes to Y-subframe
    for mx in (-40.0, 40.0):
        for my in (-16.0, 16.0):
            bh = (
                cq.Workplane("XY")
                .workplane(offset=-0.5)
                .center(mx, my)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.0)
            )
            part = part.cut(bh)

    # Y_END microswitch mounting holes (9.5 mm pitch along X) on inner lip
    for ex in (-M3.ENDSTOP_PITCH / 2.0, M3.ENDSTOP_PITCH / 2.0):
        eh = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(ex, 18.0)
            .circle(P.M25_CLEAR / 2.0)
            .extrude(10.0)
        )
        part = part.cut(eh)

    return part


# =============================================================================
# 7. Y-Carriage Block (print 1x): 104 x 96 x 28 mm
#    Rides on 4x Y LM8UU bearings (Z = 48.0), top deck at Z = 68.0 mm for m3_bin_tray
#    Part-local origin: Z = 0 at Z_global = 40.0 mm -> top at Z_local = 28.0 mm (Z_global = 68.0)
# =============================================================================
def build_y_carriage_block() -> cq.Workplane:
    z0 = 40.0
    rod_z = M3.M3_Y_ROD_Z - z0               # 8.0 mm
    total_h = M3.M3_TRAY_Z_BOT - z0          # 28.0 mm
    rod_half = M3.Y_ROD_SPACING / 2.0        # 40.0 mm
    sx = M3.Y_CARRIAGE_X_SPAN                # 104.0 mm
    sy = M3.Y_CARRIAGE_Y_SPAN                # 96.0 mm

    block = (
        cq.Workplane("XY")
        .rect(sx, sy)
        .extrude(total_h)
        .edges("|Z")
        .fillet(3.0)
    )

    # Lightening pocket in center (below top 6 mm deck)
    lighten = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .rect(52.0, 56.0)
        .extrude(total_h - 6.0)
        .edges("|Z")
        .fillet(4.0)
    )
    block = block.cut(lighten)

    # 4x LM8UU pockets along Y at X = +/- 40.0 mm, Z = rod_z
    for rx in (-rod_half, rod_half):
        rod_clear = (
            cq.Workplane("XZ")
            .workplane(offset=-sy / 2.0 - 1.0)
            .center(rx, rod_z)
            .circle(5.5)
            .extrude(sy + 2.0)
        )
        block = block.cut(rod_clear)
        for ry in (-M3.Y_LM8UU_SPACING / 2.0, M3.Y_LM8UU_SPACING / 2.0):
            pocket = (
                cq.Workplane("XZ")
                .workplane(offset=ry - M3.LM8UU_LEN / 2.0 - 0.2)
                .center(rx, rod_z)
                .circle(M3.LM8UU_OD / 2.0)
                .extrude(M3.LM8UU_LEN + 0.4)
            )
            snap = (
                cq.Workplane("XY")
                .workplane(offset=-1.0)
                .center(rx, ry)
                .rect(10.5, M3.LM8UU_LEN + 0.4)
                .extrude(rod_z - 1.0)
            )
            block = block.cut(pocket).cut(snap)

    # GT2 Y-belt clamp slot through center ribs
    belt_slot = (
        cq.Workplane("XY")
        .workplane(offset=rod_z - 4.0)
        .rect(3.2, sy + 2.0)
        .extrude(8.0)
    )
    block = block.cut(belt_slot)

    # 4x M3 heat-set insert holes on top deck (80 x 80 mm pitch matching m3_bin_tray)
    hp = M3.TRAY_MOUNT_PITCH / 2.0
    for hx in (-hp, hp):
        for hy in (-hp, hp):
            ih = (
                cq.Workplane("XY")
                .workplane(offset=total_h - P.M3_INSERT_DEPTH - 0.5)
                .center(hx, hy)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.5)
            )
            block = block.cut(ih)

    return block


# =============================================================================
# 8. Bridge Pillar (print 6x): 24.0 x 28.0 x 111.0 mm (Style B fluted column)
# =============================================================================
def build_bridge_pillar() -> cq.Workplane:
    w = M3.PILLAR_W     # 24.0 mm
    d = M3.PILLAR_D     # 28.0 mm
    h = M3.M3_PILLAR_H  # 111.0 mm

    pillar = (
        cq.Workplane("XY")
        .rect(w, d)
        .extrude(h)
        .edges("|Z")
        .fillet(2.5)
    )

    # Style B subtle recessed side flutes on +/- X faces (keeps strong 16 mm core)
    for sx in (-w / 2.0, w / 2.0):
        flute = (
            cq.Workplane("YZ")
            .workplane(offset=sx - (1.8 if sx > 0 else -0.0))
            .center(0.0, h / 2.0)
            .rect(12.0, h - 24.0)
            .extrude(1.8 if sx > 0 else -1.8)
        )
        pillar = pillar.cut(flute)

    # 2x M3 heat-set insert holes on bottom AND top (spaced 14.0 mm along Y)
    for hy in (-7.0, 7.0):
        bot_h = (
            cq.Workplane("XY")
            .workplane(offset=-0.5)
            .center(0.0, hy)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(P.M3_INSERT_DEPTH + 1.0)
        )
        top_h = (
            cq.Workplane("XY")
            .workplane(offset=h - P.M3_INSERT_DEPTH - 0.5)
            .center(0.0, hy)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(P.M3_INSERT_DEPTH + 1.5)
        )
        pillar = pillar.cut(bot_h).cut(top_h)

    return pillar


# =============================================================================
# 9. Laser-Cut Panels (SVG + DXF for Atomstack A40 Max <= 800 x 400 mm)
# =============================================================================
def write_laser_panel(name: str, width: float, height: float,
                      rects: list, circles: list, slots: list = None):
    """
    rects   : list of (x0, y0, w, h, r_corner) in panel-local mm (0..width, 0..height)
    circles : list of (cx, cy, diameter)
    slots   : list of (cx, cy, w, h)
    """
    slots = slots or []
    # --- DXF ---
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()

    for (x0, y0, w, h, rc) in rects:
        pts = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h), (x0, y0)]
        msp.add_lwpolyline(pts, dxfattribs={"layer": "CUT"})
    for (cx, cy, d) in circles:
        msp.add_circle((cx, cy), d / 2.0, dxfattribs={"layer": "CUT"})
    for (cx, cy, sw, sh) in slots:
        x0, y0 = cx - sw / 2.0, cy - sh / 2.0
        pts = [(x0, y0), (x0 + sw, y0), (x0 + sw, y0 + sh), (x0, y0 + sh), (x0, y0)]
        msp.add_lwpolyline(pts, dxfattribs={"layer": "CUT"})

    dxf_path = os.path.join(OUT_DIR, f"{name}.dxf")
    doc.saveas(dxf_path)

    # --- SVG (1 unit = 1 mm, Y-down flipped from panel coords) ---
    svg_path = os.path.join(OUT_DIR, f"{name}.svg")
    dwg = svgwrite.Drawing(
        svg_path,
        size=(f"{width:.2f}mm", f"{height:.2f}mm"),
        viewBox=f"0 0 {width:.2f} {height:.2f}",
    )
    stroke_kw = dict(fill="none", stroke="#ff0000", stroke_width="0.2")
    for (x0, y0, w, h, rc) in rects:
        dwg.add(dwg.rect(insert=(x0, height - y0 - h), size=(w, h), rx=rc, ry=rc, **stroke_kw))
    for (cx, cy, d) in circles:
        dwg.add(dwg.circle(center=(cx, height - cy), r=d / 2.0, **stroke_kw))
    for (cx, cy, sw, sh) in slots:
        dwg.add(dwg.rect(insert=(cx - sw / 2.0, height - (cy + sh / 2.0)),
                         size=(sw, sh), rx=min(sw, sh) / 2.0, ry=min(sw, sh) / 2.0, **stroke_kw))
    dwg.save()
    print(f"Exported {name}.svg & {name}.dxf ({width:.1f} x {height:.1f} mm)")


def build_laser_panels():
    # A. Main Base Plate (3 mm MDF): 500.0 x 390.0 mm
    bw = M3.BASE_X1 - M3.BASE_X0     # 500.0
    bh = M3.BASE_Y1 - M3.BASE_Y0     # 390.0
    base_circles = []
    # 6x Bridge Pillars (2x M3 each)
    for (px, py) in M3.PILLAR_POSITIONS:
        for dy in (-7.0, 7.0):
            base_circles.append((px - M3.BASE_X0, py + dy - M3.BASE_Y0, P.M3_CLEAR))
    # X Motor Mount (4x M3 around X_ROD_X0, Y_DROP)
    for mx in (-16.0, 16.0):
        for my in (-52.0, 52.0):
            base_circles.append((M3.X_ROD_X0 + mx - M3.BASE_X0, M3.Y_DROP + my - M3.BASE_Y0, P.M3_CLEAR))
    # X Idler Mount (4x M3 around X_ROD_X1, Y_DROP)
    for mx in (-13.0, 13.0):
        for my in (-52.0, 52.0):
            base_circles.append((M3.X_ROD_X1 + mx - M3.BASE_X0, M3.Y_DROP + my - M3.BASE_Y0, P.M3_CLEAR))
    # 4x Rubber Feet / Corner M3 holes
    for fx in (14.0, bw - 14.0):
        for fy in (14.0, bh - 14.0):
            base_circles.append((fx, fy, P.M3_CLEAR))

    write_laser_panel(
        "m3_base_plate_mdf", bw, bh,
        rects=[(0.0, 0.0, bw, bh, 5.0)],
        circles=base_circles,
    )

    # B. Y-Subframe Stiffener Plate (3 mm MDF): 104.0 x 326.0 mm (links X-carriage to 2x Y-end mounts)
    ysw, ysh = 104.0, 326.0
    ys_circles = []
    # 6x M3 to X-carriage (centered at ysh/2)
    for mx in (-38.0, 38.0):
        for my in (-56.0, 0.0, 56.0):
            ys_circles.append((ysw / 2.0 + mx, ysh / 2.0 + my, P.M3_CLEAR))
    # 2x Y-end mounts at y = 23.0 and y = ysh - 23.0 (center-to-center = 280 mm)
    for cy in (23.0, ysh - 23.0):
        for mx in (-40.0, 40.0):
            for my in (-16.0, 16.0):
                ys_circles.append((ysw / 2.0 + mx, cy + my, P.M3_CLEAR))
    # Central motor shaft / pulley cutout on both ends (Ø24 mm)
    ys_circles.append((ysw / 2.0, 23.0, 24.0))
    ys_circles.append((ysw / 2.0, ysh - 23.0, 24.0))
    write_laser_panel(
        "m3_y_subframe_mdf", ysw, ysh,
        rects=[(0.0, 0.0, ysw, ysh, 4.0)],
        circles=ys_circles,
    )

    # C. Elevated M1/M2 Bridge Deck (3 mm smoked acrylic): 500.0 x 340.0 mm
    dw = M3.DECK_X1 - M3.DECK_X0     # 500.0
    dh = M3.DECK_Y1 - M3.DECK_Y0     # 340.0
    deck_circles = []
    # Ø12.0 mm Drop-Tube Pass-Through Hole at (X_DROP, Y_DROP)
    deck_circles.append((M3.X_DROP - M3.DECK_X0, M3.Y_DROP - M3.DECK_Y0, M3.DROP_PASS_HOLE_D))
    # 6x Bridge Pillars (2x M3 each)
    for (px, py) in M3.PILLAR_POSITIONS:
        for dy in (-7.0, 7.0):
            deck_circles.append((px - M3.DECK_X0, py + dy - M3.DECK_Y0, P.M3_CLEAR))
    # Module 2 Housing Base Holes (4x M3)
    for (hx, hy) in M3.M2_BASE_HOLES:
        deck_circles.append((hx - M3.DECK_X0, hy - M3.DECK_Y0, P.M3_CLEAR))
    # Module 2 Controller Tray Holes (4x M3)
    for (hx, hy) in M3.M2_TRAY_HOLES:
        deck_circles.append((hx - M3.DECK_X0, hy - M3.DECK_Y0, P.M3_CLEAR))
    # Cable pass-through slot near controller tray rear
    deck_slots = [
        (M3.X_DROP - M3.DECK_X0, -225.0 - M3.DECK_Y0, 36.0, 10.0),
    ]
    write_laser_panel(
        "m3_bridge_deck_acrylic", dw, dh,
        rects=[(0.0, 0.0, dw, dh, 5.0)],
        circles=deck_circles,
        slots=deck_slots,
    )

    # D. Style B Smoked Acrylic Side & Rear Shields (3 mm smoked acrylic, nested <= 710 x 240 mm)
    # 2x Side panels: 336 x 111 mm + 1x Rear panel: 496 x 111 mm
    sh_h = M3.M3_PILLAR_H            # 111.0 mm
    side_w = 336.0
    rear_w = 496.0
    gap = 8.0
    sheet_w = side_w * 2 + gap       # 680.0 mm (<= 800 mm)
    sheet_h = sh_h * 2 + gap         # 230.0 mm (<= 400 mm)
    rects = [
        (0.0, 0.0, side_w, sh_h, 3.0),                      # Left shield
        (side_w + gap, 0.0, side_w, sh_h, 3.0),             # Right shield
        (0.0, sh_h + gap, rear_w, sh_h, 3.0),               # Rear shield
    ]
    slots = [
        # Cable & ventilation slots on rear shield
        (rear_w / 2.0, sh_h + gap + 24.0, 48.0, 14.0),
        (110.0, sh_h + gap + sh_h / 2.0, 90.0, 10.0),
        (rear_w - 110.0, sh_h + gap + sh_h / 2.0, 90.0, 10.0),
    ]
    write_laser_panel(
        "m3_side_shields_acrylic", sheet_w, sheet_h,
        rects=rects, circles=[], slots=slots,
    )


def main():
    print("Building Module 3 (Style B XY 6x6 = 36-Bin Stage + Elevated M1/M2 Bridge)...")
    export_part(build_color_bin(), "m3_color_bin")
    export_part(build_bin_tray(), "m3_bin_tray")
    export_part(build_corner_motor_mount(), "m3_corner_motor_mount")
    export_part(build_corner_idler_mount(), "m3_corner_idler_mount")
    export_part(build_x_carriage_rail(), "m3_x_carriage_rail")
    export_part(build_y_end_mount(), "m3_y_end_mount")
    export_part(build_y_carriage_block(), "m3_y_carriage_block")
    export_part(build_bridge_pillar(), "m3_m2_bridge_pillar")
    build_laser_panels()
    print("Module 3 build complete!")


if __name__ == "__main__":
    main()
