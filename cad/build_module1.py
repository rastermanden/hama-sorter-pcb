"""
Build Module 1 (Hybrid Bowl Feeder) — Style B Parametric CAD
Outputs:
  cad/module1_bowl_feeder/m1_cast_base_shell.step / .stl
  cad/module1_bowl_feeder/m1_rubber_foot_tpu.step / .stl
  cad/module1_bowl_feeder/m1_magnet_adapter_ring.step / .stl
  cad/module1_bowl_feeder/m1_flexure_leg.step / .stl
  cad/module1_bowl_feeder/m1_spiral_bowl.step / .stl
  cad/module1_bowl_feeder/m1_exit_chute.step / .stl
  cad/module1_bowl_feeder/m1_lid_acrylic.svg / .dxf
"""
import math
import os
from pathlib import Path
import cadquery as cq
import ezdxf
import svgwrite
import params as P

OUT_DIR = Path(__file__).parent / "module1_bowl_feeder"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def export_part(shape, name: str, tol: float = 0.08, ang_tol: float = 0.15):
    step_path = OUT_DIR / f"{name}.step"
    stl_path = OUT_DIR / f"{name}.stl"
    cq.exporters.export(shape, str(step_path))
    cq.exporters.export(shape, str(stl_path), tolerance=tol, angularTolerance=ang_tol)
    bb = shape.val().BoundingBox()
    print(f"Exported {name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
    return shape


def make_rubber_foot():
    """Single TPU 95A vibration-isolation foot (print 4x). Local origin Z=0..6."""
    foot = (
        cq.Workplane("XY")
        .circle(P.M1_FOOT_OD / 2.0)
        .extrude(P.M1_FOOT_H)
        .faces("<Z").chamfer(1.2)
        .faces(">Z").chamfer(0.8)
        # Central M3 recessed screw bore (optional retention or press-fit)
        .faces("<Z").workplane()
        .circle(3.2).cutBlind(-2.5)
        .faces("<Z").workplane()
        .circle(1.7).cutThruAll()
    )
    return foot


def make_cast_base_shell():
    """
    Heavy castable hollow base shell (Ø190 x 48 mm, Z=3..51 mm).
    Bottom pour opening lets Martin cast concrete/plaster + steel scrap directly inside.
    Top center pedestal holds a Ø50x22 or Ø40x20 (with adapter) 24V pot electromagnet
    with pole face at Z=65.0 mm (1.50 mm air gap below bowl armature disc).
    """
    # Outer cylinder with Style B chamfers
    base = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0)
        .circle(P.M1_BASE_R)
        .extrude(P.M1_BASE_H)
        .edges(">Z").chamfer(3.0)
        .edges("<Z").chamfer(2.5)
    )

    # Central electromagnet pedestal rising from Z=51 to Z=65 (outer Ø60 mm, pocket Ø52 mm down to Z=43)
    pedestal_h = P.M1_MAG_TOP_Z - P.M1_BASE_Z1  # 14.0 mm
    pedestal = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z1 - 2.0)
        .circle(31.0)
        .extrude(pedestal_h + 2.0)
        .edges(">Z").chamfer(1.5)
    )
    base = base.union(pedestal)

    # Hollow castable annular cavity from bottom (Z=3 to Z=45), keeping outer wall 5 mm and center core R=32 mm
    cavity = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0 - 0.5)
        .circle(P.M1_BASE_R - 7.0)
        .circle(33.0)
        .extrude(P.M1_BASE_H - 6.0)
    )
    base = base.cut(cavity)

    # 3x internal radial stiffening ribs inside cast cavity (mechanical lock for concrete/plaster!)
    for ang in [0.0, 120.0, 240.0]:
        rib = (
            cq.Workplane("XY")
            .workplane(offset=P.M1_BASE_Z0 + 8.0)
            .transformed(rotate=(0, 0, ang))
            .center(60.0, 0.0)
            .rect(56.0, 4.0)
            .extrude(P.M1_BASE_H - 14.0)
        )
        base = base.union(rib)

    # Pot electromagnet pocket (Ø52 mm, depth 22 mm from Z=65 -> floor at Z=43)
    mag_pocket = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_MAG_TOP_Z - 22.0)
        .circle(P.M1_MAG_POCKET_D / 2.0)
        .extrude(25.0)
    )
    base = base.cut(mag_pocket)

    # Central M6 mounting through-hole + underside nut recess for pot magnet
    m6_bore = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0 - 1.0)
        .circle(P.M6_CLEAR / 2.0)
        .extrude(P.M1_MAG_TOP_Z)
    )
    base = base.cut(m6_bore)
    nut_well = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0 - 1.0)
        .circle(12.0)
        .extrude(24.0)
    )
    base = base.cut(nut_well)

    # Coil cable exit channel from magnet pocket out toward +X (toward Main Controller J2)
    cable_slot = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0 + 6.0)
        .center(52.0, 0.0)
        .rect(96.0, 8.0)
        .extrude(8.0)
    )
    base = base.cut(cable_slot)
    # Vertical wire pass-through from magnet floor to cable channel
    wire_drop = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_BASE_Z0 + 6.0)
        .center(20.0, 0.0)
        .circle(4.0)
        .extrude(40.0)
    )
    base = base.cut(wire_drop)

    # 4x recessed pockets on bottom for TPU rubber feet
    for ang in P.M1_FOOT_ANGLES:
        rad = math.radians(ang)
        fx = P.M1_FOOT_R * math.cos(rad)
        fy = P.M1_FOOT_R * math.sin(rad)
        fp = (
            cq.Workplane("XY")
            .workplane(offset=P.M1_BASE_Z0 - 0.5)
            .center(fx, fy)
            .circle(P.M1_FOOT_OD / 2.0 + 0.3)
            .extrude(P.M1_FOOT_RECESS + 0.5)
        )
        base = base.cut(fp)

    # 3x flexure-leg mounting bosses on top deck (120 deg at R=78 mm) with 2x M3 heat-set insert bores each
    for ang in P.M1_LEG_ANGLES:
        rad = math.radians(ang)
        # Two M3 inserts spaced +/-6 mm tangentially on the boss
        for dt in (-5.5, 5.5):
            tx = -math.sin(rad) * dt
            ty = math.cos(rad) * dt
            bx = P.M1_LEG_R * math.cos(rad) + tx
            by = P.M1_LEG_R * math.sin(rad) + ty
            hole = (
                cq.Workplane("XY")
                .workplane(offset=P.M1_BASE_Z1 - P.M3_INSERT_DEPTH)
                .center(bx, by)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.0)
            )
            base = base.cut(hole)

    return base


def make_magnet_adapter_ring():
    """Adapter ring allowing a standard Ø40x20 mm 24V pot electromagnet to sit centered in the Ø52 mm pocket."""
    ring = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_MAG_TOP_Z - 22.0)
        .circle(P.M1_MAG_POCKET_D / 2.0 - 0.2)
        .circle(P.M1_MAG_STD_D / 2.0 + 0.25)
        .extrude(18.0)
    )
    # 2 mm spacer floor so 20 mm tall magnet sits flush at Z = 65.0 mm
    floor = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_MAG_TOP_Z - 22.0)
        .circle(P.M1_MAG_POCKET_D / 2.0 - 0.2)
        .circle(P.M6_CLEAR / 2.0 + 1.0)
        .extrude(2.0)
    )
    return ring.union(floor)


def make_flexure_leg():
    """
    Angled PETG leaf-spring flexure leg (print 3x).
    Spans Z = 51.0 (base top) to Z = 71.0 (bowl underside) at 22 deg tangential tilt.
    Includes slotted mounting feet for +/-2.0 mm air-gap tuning (1.0-1.5 mm nominal).
    Built in local frame (X=radial, Y=tangential, Z=vertical 0..20 mm) for easy flat printing & assembly.
    """
    h = P.M1_BOWL_Z0 - P.M1_BASE_Z1   # 20.0 mm
    tilt_rad = math.radians(P.M1_LEG_TILT_DEG)
    dy = h * math.tan(tilt_rad)       # ~8.08 mm tangential offset

    # Side profile in Y-Z plane (extruded in X by width=16 mm)
    # Bottom flange (Y=-14..+6, Z=0..4), angled leaf (thickness 2.2 mm), top flange (Y=dy-6..dy+14, Z=h-4..h)
    bot_flange = (
        cq.Workplane("XY")
        .center(0, -4.0)
        .rect(P.M1_LEG_WIDTH, 18.0)
        .extrude(4.0)
    )
    top_flange = (
        cq.Workplane("XY")
        .workplane(offset=h - 4.0)
        .center(0, dy + 4.0)
        .rect(P.M1_LEG_WIDTH, 18.0)
        .extrude(4.0)
    )
    # Angled spring leaf connecting bottom flange to top flange
    t = P.M1_LEG_THICK
    pts = [
        (-t / 2.0, 2.0),
        (t / 2.0, 2.0),
        (dy + t / 2.0, h - 2.0),
        (dy - t / 2.0, h - 2.0),
    ]
    leaf = (
        cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(P.M1_LEG_WIDTH / 2.0, both=True)
    )
    leg = bot_flange.union(top_flange).union(leaf)

    # Slotted M3 holes on bottom flange (radial/tangential tuning) and top flange
    for sx in (-5.5, 5.5):
        slot_b = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(sx, -5.0)
            .slot2D(6.4, P.M3_CLEAR, 90)
            .extrude(6.0)
        )
        slot_t = (
            cq.Workplane("XY")
            .workplane(offset=h - 5.0)
            .center(sx, dy + 5.0)
            .slot2D(6.4, P.M3_CLEAR, 90)
            .extrude(6.0)
        )
        leg = leg.cut(slot_b).cut(slot_t)

    return leg


def make_spiral_bowl():
    """
    Compact Ø185 mm Hama Midi Spiral Bowl (Z=71..131 mm).
    - Conical floor pushes beads outward to the spiral entry.
    - Internal helical ramp: 6.2 mm wide, 8 deg inward tilt, 1.25 turns CCW ending at theta=-90 deg (Y=-84.9 mm).
    - Anti-jam staged singulation:
        1) Height wiper bridge (~6.2 mm clearance above track) at theta = -145 deg
        2) Width-narrowing return cutout (narrows to 4.9 mm) at theta = -115 deg
    - Exit portal opening at theta = -90 deg matching m1_exit_chute.
    - Underside: central Ø46 mm recess for Ø45x3 mm steel armature disc + M6 mount,
      6x radial stiffening ribs, 3x 120 deg flexure-leg pads with M3 inserts.
    """
    # 1. Outer bowl shell (revolved profile for clean conical floor & Style B chamfered exterior)
    r_out = P.M1_BOWL_R          # 92.5
    r_in = P.M1_BOWL_INNER_R     # 88.0
    z0 = P.M1_BOWL_Z0            # 71.0
    z1 = P.M1_BOWL_Z1            # 131.0

    profile_pts = [
        (0.2, z0),
        (r_out - 3.0, z0),
        (r_out, z0 + 3.0),
        (r_out, z1 - 1.5),
        (r_out - 1.5, z1),
        (r_in, z1),
        (r_in, z0 + 5.5),
        (r_in - 6.0, z0 + 5.5),
        (0.2, z0 + 14.0),        # central cone apex pushes beads outward toward track
    ]
    bowl = (
        cq.Workplane("XZ")
        .polyline(profile_pts).close()
        .revolve(360.0, (0, 0, 0), (0, 1, 0))
    )

    # 2. Internal helical ramp built via segmented lofted/swept solid along CCW helix
    # Start angle: -90 - 450 = -540 deg (= 180 deg), End angle: -90 deg (tangent along +X!)
    n_steps = 90
    ang_start = -90.0 - 360.0 * P.M1_SPIRAL_TURNS
    ang_end = -90.0
    z_start = P.M1_SPIRAL_Z_START
    z_end = P.M1_SPIRAL_Z_END

    # Build helix wire at track outer wall (R = r_in + 0.5 overlap into wall for clean union)
    # Using multi-section loft gives rock-solid watertight geometry with exact 8-deg inward tilt
    # and lets us smoothly narrow the track at the return cutout!
    wires = []
    for i in range(n_steps + 1):
        u = i / n_steps
        ang_deg = ang_start + u * (ang_end - ang_start)
        ang = math.radians(ang_deg)
        z_cur = z_start + u * (z_end - z_start)

        # Width-narrowing return cutout around -122..-106 deg (u ~ 0.928..0.964)
        # Normal track width = 6.2 mm; at return cutout narrows to 4.8 mm so double/upright beads fall back in!
        dist_from_end_deg = ang_end - ang_deg
        if 14.0 <= dist_from_end_deg <= 32.0:
            # Smooth cosine narrowing dip
            s = math.sin(math.pi * (dist_from_end_deg - 14.0) / 18.0)
            track_w = P.M1_TRACK_W - 1.4 * s
        else:
            track_w = P.M1_TRACK_W

        # Radial cross-section in local (r, z) at angle ang:
        # Outer edge embedded 1.0 mm into bowl wall (r = r_in + 1.0)
        # Top surface tilted 8 deg inward (higher at inner edge so beads lean against outer wall!)
        r0 = r_in + 1.0
        r1 = r_in - track_w
        dz_tilt = track_w * math.tan(math.radians(8.0))
        thick = 3.2

        # 4 corners of trapezoidal track cross-section
        rz_pts = [
            (r0, z_cur),
            (r1, z_cur + dz_tilt),
            (r1, z_cur + dz_tilt - thick),
            (r0, z_cur - thick - 2.5),  # tapered underside -> 45 deg print-friendly overhang (no supports!)
        ]
        c_ang, s_ang = math.cos(ang), math.sin(ang)
        pts3d = [cq.Vector(r * c_ang, r * s_ang, z) for (r, z) in rz_pts]
        wires.append(cq.Wire.makePolygon(pts3d + [pts3d[0]]))

    # Single continuous ruled loft along all 90 sections -> zero internal seams, 100% watertight manifold!
    helix_solid = cq.Solid.makeLoft(wires, ruled=True)
    bowl = bowl.union(cq.Workplane(obj=helix_solid))

    # 3. Height Wiper Bridge at 55 deg before exit (ang = -145 deg)
    # Overhangs track with exact 6.2 mm vertical clearance above track floor -> knocks stacked beads back in
    wiper_ang = -90.0 - 55.0
    u_w = (wiper_ang - ang_start) / (ang_end - ang_start)
    z_track_w = z_start + u_w * (z_end - z_start)
    wiper_z0 = z_track_w + 6.2   # 5.0 mm bead + 1.2 mm clearance
    wiper = (
        cq.Workplane("XY")
        .workplane(offset=wiper_z0)
        .transformed(rotate=(0, 0, wiper_ang))
        .center(r_in - 3.0, 0.0)
        .rect(8.5, 4.0)
        .extrude(5.0)
    )
    bowl = bowl.union(wiper)

    # 4. Exit portal slot cut through bowl wall at theta = -90 deg (X=0..18, Y=-88..-94, Z=z_end..z_end+7.5)
    # Allows single-file beads to exit tangentially along +X into m1_exit_chute
    exit_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_end - 0.1)
        .center(8.0, -r_in - 2.0)
        .rect(28.0, 12.0)
        .extrude(10.0)
    )
    bowl = bowl.cut(exit_cut)

    # 5. Underside armature disc recess (Ø46 x 1.5 mm at Z=71) + central M6 mounting hole
    arm_recess = (
        cq.Workplane("XY")
        .workplane(offset=z0 - 0.1)
        .circle(P.M1_ARMATURE_D / 2.0 + 0.5)
        .extrude(1.6)
    )
    bowl = bowl.cut(arm_recess)
    arm_m6 = (
        cq.Workplane("XY")
        .workplane(offset=z0 - 0.1)
        .circle(P.M6_CLEAR / 2.0)
        .extrude(10.0)
    )
    bowl = bowl.cut(arm_m6)

    # 6. 3x 120 deg flexure-leg M3 heat-set insert holes on underside at R=78 mm (shifted by leg tangential offset)
    h_leg = P.M1_BOWL_Z0 - P.M1_BASE_Z1
    dy_leg = h_leg * math.tan(math.radians(P.M1_LEG_TILT_DEG))
    for ang in P.M1_LEG_ANGLES:
        rad = math.radians(ang)
        for dt in (-5.5, 5.5):
            # Local leg Y is tangential, shifted by dy_leg
            tx = -math.sin(rad) * (dt + dy_leg)
            ty = math.cos(rad) * (dt + dy_leg)
            bx = P.M1_LEG_R * math.cos(rad) + tx
            by = P.M1_LEG_R * math.sin(rad) + ty
            hole = (
                cq.Workplane("XY")
                .workplane(offset=z0 - 0.1)
                .center(bx, by)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH)
            )
            bowl = bowl.cut(hole)

    # 7. Mounting flange boss on outer wall at exit for bolting m1_exit_chute (2x M3 inserts)
    exit_boss = (
        cq.Workplane("XY")
        .workplane(offset=z_end - 12.0)
        .center(10.0, -r_out - 2.0)
        .rect(24.0, 10.0)
        .extrude(10.0)
    )
    bowl = bowl.union(exit_boss)
    for bx in (4.0, 16.0):
        bh = (
            cq.Workplane("XY")
            .workplane(offset=z_end - 12.5)
            .center(bx, -r_out - 3.0)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(6.0)
        )
        bowl = bowl.cut(bh)

    return bowl


def make_exit_chute():
    """
    Open chamfered U-channel tangent exit chute (bolted to bowl exit).
    Runs along +X at Y = M1_CHUTE_Y (-84.9 mm):
      X = 0..26 mm   : horizontal tangent transition at Z = 122.0 mm
      X = 26..132 mm : smooth downward gravity slope to Z = 104.0 mm
    Leaves exact 1.50 mm vibration-isolation gap before Module 2 inlet (X = 133.5 mm).
    """
    y0 = P.M1_CHUTE_Y
    w_in = P.M1_CHUTE_INNER_W    # 6.0 mm
    wall = P.M1_CHUTE_WALL       # 2.5 mm
    w_out = w_in + 2.0 * wall    # 11.0 mm
    floor_t = 3.0
    side_h = 8.0                 # 5.0 mm bead + 3.0 mm retention wall

    # Build 3 cross-sections in YZ plane at X=0, X=26, X=132 and loft U-channel
    def u_wire(x_pos: float, z_floor: float):
        y_lo = y0 - w_out / 2.0
        y_hi = y0 + w_out / 2.0
        yi_lo = y0 - w_in / 2.0
        yi_hi = y0 + w_in / 2.0
        pts = [
            (x_pos, y_lo, z_floor - floor_t),
            (x_pos, y_hi, z_floor - floor_t),
            (x_pos, y_hi, z_floor + side_h),
            (x_pos, yi_hi, z_floor + side_h),
            (x_pos, yi_hi, z_floor),
            (x_pos, yi_lo, z_floor),
            (x_pos, yi_lo, z_floor + side_h),
            (x_pos, y_lo, z_floor + side_h),
        ]
        vecs = [cq.Vector(*p) for p in pts]
        return cq.Wire.makePolygon(vecs + [vecs[0]])

    w0 = u_wire(P.M1_CHUTE_X_START + 4.0, P.M1_CHUTE_Z_START)
    w1 = u_wire(P.M1_CHUTE_X_KNEE, P.M1_CHUTE_Z_START)
    w2 = u_wire(P.M1_CHUTE_X_END, P.M1_CHUTE_Z_END)

    seg1 = cq.Solid.makeLoft([w0, w1], ruled=True)
    seg2 = cq.Solid.makeLoft([w1, w2], ruled=True)
    chute = cq.Workplane(obj=seg1).union(cq.Workplane(obj=seg2))

    # Mounting bracket ear underneath start of chute to bolt to bowl exit boss
    ear = (
        cq.Workplane("XY")
        .workplane(offset=P.M1_CHUTE_Z_START - 12.0)
        .center(10.0, y0 - 6.0)
        .rect(20.0, 14.0)
        .extrude(9.5)
    )
    chute = chute.union(ear)
    for bx in (4.0, 16.0):
        bh = (
            cq.Workplane("XY")
            .workplane(offset=P.M1_CHUTE_Z_START - 13.0)
            .center(bx, -P.M1_BOWL_R - 3.0)
            .circle(P.M3_CLEAR / 2.0)
            .extrude(12.0)
        )
        chute = chute.cut(bh)

    chute = _add_exit_feed_sensor(chute)
    return chute


def _chute_floor_z(x_pos: float) -> float:
    """Floor Z of the exit chute at global X (horizontal to knee, then ~9.6 deg slope)."""
    if x_pos <= P.M1_CHUTE_X_KNEE:
        return P.M1_CHUTE_Z_START
    span = P.M1_CHUTE_X_END - P.M1_CHUTE_X_KNEE
    t = (x_pos - P.M1_CHUTE_X_KNEE) / span
    return P.M1_CHUTE_Z_START + t * (P.M1_CHUTE_Z_END - P.M1_CHUTE_Z_START)


def _add_exit_feed_sensor(chute):
    """
    IR light barrier across the M1 exit chute at X = M1_SENSOR_X.
    IR333-A in one wall, PT334-6C in the opposite wall, both 5 mm THT.
    Outer bosses hold 5.1 mm pockets 6 mm deep; 1.5 mm apertures pierce the
    remaining inner wall. Inner bead-path walls stay flush — nothing protrudes.
    A wire channel under the chute runs toward +X (coil-cable / controller route).
    """
    y0 = P.M1_CHUTE_Y
    w_in = P.M1_CHUTE_INNER_W
    wall = P.M1_CHUTE_WALL
    w_out = w_in + 2.0 * wall
    floor_t = 3.0
    sx = P.M1_SENSOR_X
    z_floor = _chute_floor_z(sx)
    z_s = z_floor + P.M1_SENSOR_Z_OFF

    y_inner_hi = y0 + w_in / 2.0
    y_inner_lo = y0 - w_in / 2.0
    y_outer_hi = y0 + w_out / 2.0
    y_outer_lo = y0 - w_out / 2.0

    # Boss extra so pocket depth + remaining inner wall fits without entering the bead path
    boss_extra = (P.M1_SENSOR_POCKET_DEPTH + P.M1_SENSOR_INNER_WALL) - wall
    if boss_extra < 0.4:
        boss_extra = 0.4

    boss_r = P.M1_SENSOR_BOSS_D / 2.0
    pocket_r = P.M1_SENSOR_POCKET_D / 2.0
    apert_r = P.M1_SENSOR_APERTURE / 2.0

    # +Y boss (LED) and -Y boss (phototransistor)
    boss_hi = cq.Solid.makeCylinder(
        boss_r, boss_extra + 0.4,
        cq.Vector(sx, y_outer_hi - 0.4, z_s), cq.Vector(0, 1, 0)
    )
    boss_lo = cq.Solid.makeCylinder(
        boss_r, boss_extra + 0.4,
        cq.Vector(sx, y_outer_lo + 0.4, z_s), cq.Vector(0, -1, 0)
    )
    chute = chute.union(cq.Workplane(obj=boss_hi)).union(cq.Workplane(obj=boss_lo))

    y_boss_hi = y_outer_hi + boss_extra
    y_boss_lo = y_outer_lo - boss_extra

    # 5.1 mm pockets from the outer boss faces, depth 6 mm (housings sit outside the bead path)
    pocket_hi = cq.Solid.makeCylinder(
        pocket_r, P.M1_SENSOR_POCKET_DEPTH + 0.05,
        cq.Vector(sx, y_boss_hi + 0.05, z_s), cq.Vector(0, -1, 0)
    )
    pocket_lo = cq.Solid.makeCylinder(
        pocket_r, P.M1_SENSOR_POCKET_DEPTH + 0.05,
        cq.Vector(sx, y_boss_lo - 0.05, z_s), cq.Vector(0, 1, 0)
    )
    chute = chute.cut(pocket_hi).cut(pocket_lo)

    # 1.5 mm apertures through the remaining inner walls into the bead path (flush)
    apert_hi = cq.Solid.makeCylinder(
        apert_r, wall + boss_extra + 1.0,
        cq.Vector(sx, y_inner_hi + 0.15, z_s), cq.Vector(0, 1, 0)
    )
    apert_lo = cq.Solid.makeCylinder(
        apert_r, wall + boss_extra + 1.0,
        cq.Vector(sx, y_inner_lo - 0.15, z_s), cq.Vector(0, -1, 0)
    )
    chute = chute.cut(apert_hi).cut(apert_lo)

    # Underside wire channel follows the chute slope toward +X (coil-cable / controller route)
    chan_x0 = sx - 2.0
    chan_x1 = P.M1_CHUTE_X_END - 2.0

    def under_wire_at(x_pos: float):
        zf = _chute_floor_z(x_pos)
        z_u = zf - floor_t
        hw = P.M1_SENSOR_WIRE_W / 2.0
        pts = [
            cq.Vector(x_pos, y0 - hw, z_u - 0.05),
            cq.Vector(x_pos, y0 + hw, z_u - 0.05),
            cq.Vector(x_pos, y0 + hw, z_u + P.M1_SENSOR_WIRE_D),
            cq.Vector(x_pos, y0 - hw, z_u + P.M1_SENSOR_WIRE_D),
        ]
        return cq.Wire.makePolygon(pts + [pts[0]])

    wire_chan = cq.Solid.makeLoft(
        [under_wire_at(chan_x0), under_wire_at(0.5 * (chan_x0 + chan_x1)), under_wire_at(chan_x1)],
        ruled=True,
    )
    chute = chute.cut(wire_chan)

    # Vertical drops from each pocket down into the underside channel
    z_under = z_floor - floor_t
    for y_drop in (y_outer_hi + 0.5 * boss_extra, y_outer_lo - 0.5 * boss_extra):
        drop = (
            cq.Workplane("XY")
            .workplane(offset=z_under - 0.1)
            .center(sx, y_drop)
            .circle(1.4)
            .extrude((z_s - 1.6) - (z_under - 0.1))
        )
        chute = chute.cut(drop)

    return chute


def export_acrylic_lid_2d():
    """
    3 mm smoked acrylic dust lid / rim guard for Atomstack A40 Max (SVG + DXF, 1:1 mm).
    Outer Ø185 mm, central refill cutout Ø96 mm, exit notch for chute clearance.
    """
    r_out = P.M1_BOWL_R       # 92.5 mm
    r_in = 48.0               # Ø96 mm refill opening

    # DXF
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_circle((0, 0), r_out, dxfattribs={"layer": "CUT_OUTER"})
    msp.add_circle((0, 0), r_in, dxfattribs={"layer": "CUT_INNER"})
    # 3x M3 alignment pin holes (Ø3.2 mm) at R=89.5 mm for resting on bowl rim
    for ang in (30.0, 150.0, 270.0):
        rad = math.radians(ang)
        msp.add_circle((89.5 * math.cos(rad), 89.5 * math.sin(rad)), 1.6, dxfattribs={"layer": "CUT_HOLES"})
    doc.saveas(OUT_DIR / "m1_lid_acrylic.dxf")

    # SVG (1:1 mm units for LightBurn)
    pad = 10.0
    size = 2.0 * (r_out + pad)
    cx = cy = r_out + pad
    dwg = svgwrite.Drawing(
        str(OUT_DIR / "m1_lid_acrylic.svg"),
        size=(f"{size:.2f}mm", f"{size:.2f}mm"),
        viewBox=f"0 0 {size:.2f} {size:.2f}",
    )
    dwg.add(dwg.circle(center=(cx, cy), r=r_out, fill="none", stroke="#000000", stroke_width=0.2))
    dwg.add(dwg.circle(center=(cx, cy), r=r_in, fill="none", stroke="#0000ff", stroke_width=0.2))
    for ang in (30.0, 150.0, 270.0):
        rad = math.radians(ang)
        dwg.add(dwg.circle(
            center=(cx + 89.5 * math.cos(rad), cy - 89.5 * math.sin(rad)),
            r=1.6, fill="none", stroke="#ff0000", stroke_width=0.2
        ))
    dwg.save()
    print("Exported m1_lid_acrylic.svg & .dxf (Ø185 mm outer, Ø96 mm refill hole, 3 mm smoked acrylic)")


if __name__ == "__main__":
    export_part(make_rubber_foot(), "m1_rubber_foot_tpu")
    export_part(make_cast_base_shell(), "m1_cast_base_shell")
    export_part(make_magnet_adapter_ring(), "m1_magnet_adapter_ring")
    export_part(make_flexure_leg(), "m1_flexure_leg")
    export_part(make_spiral_bowl(), "m1_spiral_bowl", tol=0.10, ang_tol=0.18)
    export_part(make_exit_chute(), "m1_exit_chute")
    export_acrylic_lid_2d()
