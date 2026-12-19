"""
Build Module 2 (Anti-Jam Dark-Chamber Color Module & Bead Wheel) — Style B Parametric CAD
Outputs:
  cad/module2_color_module/m2_housing_body.step / .stl
  cad/module2_color_module/m2_dark_chamber_cover.step / .stl
  cad/module2_color_module/m2_bead_wheel.step / .stl
  cad/module2_color_module/m2_tpu_wiper.step / .stl
  cad/module2_color_module/m2_controller_tray.step / .stl
  cad/module2_color_module/m2_side_panel_acrylic.svg / .dxf
"""
import math
from pathlib import Path
import cadquery as cq
import ezdxf
import svgwrite
import params as P

OUT_DIR = Path(__file__).parent / "module2_color_module"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def export_part(shape, name: str, tol: float = 0.08, ang_tol: float = 0.15):
    step_path = OUT_DIR / f"{name}.step"
    stl_path = OUT_DIR / f"{name}.stl"
    cq.exporters.export(shape, str(step_path))
    cq.exporters.export(shape, str(stl_path), tolerance=tol, angularTolerance=ang_tol)
    bb = shape.val().BoundingBox()
    print(f"Exported {name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
    return shape


def make_bead_wheel():
    """
    Ø76.0 x 6.2 mm 12-pocket anti-jam bead wheel (Matte Black PLA/PETG).
    Centered in global coords at (M2_X, M2_Y, M2_Z_WHEEL), axis along Y.
    - 12 radial pockets (30 deg pitch): 5.8 mm wide x 6.0 mm deep + flared entry chamfers
      so 5x5 mm cylindrical Hama beads seat radially with colored sidewall facing outward (+X at 3:00).
    - Rear (-Y) NEMA 17 hub (Ø18 x 10 mm) with Ø5.15 mm D-shaft bore + M3 set-screw hole.
    - Rear (-Y) homing flag tab at 9 o'clock for WHEEL_HOME endstop.
    """
    cx, cy, cz = P.M2_X, P.M2_Y, P.M2_Z_WHEEL
    r_w = P.M2_WHEEL_R          # 38.0 mm
    t_w = P.M2_WHEEL_THICK      # 6.2 mm

    # Main wheel disc on XZ plane (normal = Y), centered at (cx, cy, cz)
    wheel = (
        cq.Workplane("XZ")
        .workplane(offset=-cy - t_w / 2.0)   # Note: XZ workplane normal is -Y!
        .center(cx, cz)
        .circle(r_w)
        .extrude(t_w)
    )
    # Wait: let's verify XZ normal in CadQuery!
    # In CadQuery, Workplane("XZ") has X=+X, Y=+Z, Z=-Y (right-hand rule: X cross Z = -Y).
    # So offset = -cy - t_w/2 moves to Y = cy + t_w/2, and extrude(+t_w) goes in -Y to Y = cy - t_w/2!
    # Thus Y spans [cy - t_w/2, cy + t_w/2] -> exact!

    # Cut 12 radial pockets with rounded bottom + flared lead-in mouth
    pw = P.M2_POCKET_W          # 5.8 mm
    pd = P.M2_POCKET_DEPTH      # 6.0 mm
    for i in range(P.M2_WHEEL_POCKETS):
        ang = i * (360.0 / P.M2_WHEEL_POCKETS)
        # Pocket rectangle + rounded inner floor + flared outer mouth
        pocket = (
            cq.Workplane("XZ")
            .workplane(offset=-cy - t_w / 2.0 - 1.0)
            .center(cx, cz)
            .transformed(rotate=(0, 0, ang))
            .center(r_w - pd / 2.0 + 1.0, 0.0)
            .rect(pd + 2.0, pw)
            .extrude(t_w + 2.0)
        )
        # Inner floor semicircle for snug bead seating at R = M2_BEAD_ORBIT_R = 34.5 mm
        floor_cyl = (
            cq.Workplane("XZ")
            .workplane(offset=-cy - t_w / 2.0 - 1.0)
            .center(cx, cz)
            .transformed(rotate=(0, 0, ang))
            .center(P.M2_BEAD_ORBIT_R, 0.0)
            .circle(pw / 2.0)
            .extrude(t_w + 2.0)
        )
        # Flared entry chamfer at outer rim (reduces bead pinching at 12:00!)
        flare = (
            cq.Workplane("XZ")
            .workplane(offset=-cy - t_w / 2.0 - 1.0)
            .center(cx, cz)
            .transformed(rotate=(0, 0, ang))
            .center(r_w + 0.2, 0.0)
            .transformed(rotate=(0, 0, 45))
            .rect(3.0, 3.0)
            .extrude(t_w + 2.0)
        )
        wheel = wheel.cut(pocket).cut(floor_cyl).cut(flare)

    # Rear (-Y) NEMA 17 shaft hub extending from Y = cy - t_w/2 to Y = cy - t_w/2 - 8.5 mm
    hub = (
        cq.Workplane("XZ")
        .workplane(offset=-cy + t_w / 2.0 - 0.5)
        .center(cx, cz)
        .circle(9.5)
        .extrude(9.0)
    )
    wheel = wheel.union(hub)

    # Homing flag tab on rear (-Y) face at 9 o'clock (-X, 180 deg)
    flag = (
        cq.Workplane("XZ")
        .workplane(offset=-cy + t_w / 2.0 - 0.5)
        .center(cx - 26.0, cz)
        .rect(6.0, 3.0)
        .extrude(5.0)
    )
    wheel = wheel.union(flag)

    # Central NEMA 17 Ø5.15 mm D-shaft bore
    shaft_bore = (
        cq.Workplane("XZ")
        .workplane(offset=-cy - t_w / 2.0 - 2.0)
        .center(cx, cz)
        .circle(P.NEMA17_SHAFT_D / 2.0)
        .extrude(t_w + 15.0)
    )
    wheel = wheel.cut(shaft_bore)

    # D-flat key insert inside shaft bore (leaves 4.65 mm across flat)
    d_flat = (
        cq.Workplane("XZ")
        .workplane(offset=-cy + t_w / 2.0)
        .center(cx, cz + 2.35)
        .rect(4.0, 0.9)
        .extrude(8.0)
    )
    wheel = wheel.union(d_flat)

    # Radial M3 set-screw hole into hub (from +Z side into hub at Y = cy - t_w/2 - 4.5)
    set_screw = (
        cq.Workplane("XY")
        .workplane(offset=cz)
        .center(cx, cy - t_w / 2.0 - 4.5)
        .circle(1.45)
        .extrude(11.0)
    )
    wheel = wheel.cut(set_screw)

    return wheel


def make_housing_body():
    """
    Style B Matte White main housing for Module 2.
    - Sits solidly at Z = 0.0 with flanged mounting base (for Module 3 bridge).
    - Houses Ø76 mm bead wheel in Ø77.6 mm cavity (open on +Y for smoked acrylic window).
    - Integrated inlet funnel starting at (M2_INLET_X=133.5, M2_Y=-84.9, M2_INLET_Z=103.5)
      matching M1 exit chute across exact 1.50 mm vibration-isolation gap!
    - 1 o'clock recess for soft TPU 95A anti-jam wiper lip.
    - 3 o'clock (+X) flange with labyrinth groove & 4x M3 inserts for matte-black dark chamber cover.
    - 6 o'clock vertical Ø6.8 mm gravity drop chute exiting at (172.0, -84.9, 0.0).
    - Rear (-Y) NEMA 17 mount (Ø22.5 pilot + 4x M3 on 31 mm pitch) & 9 o'clock WHEEL_HOME endstop mount.
    """
    cx, cy, cz = P.M2_X, P.M2_Y, P.M2_Z_WHEEL
    # Housing spans Y from cy - 12.0 (NEMA mount face) to cy + 5.5 (front acrylic face) -> 17.5 mm thick
    y_back = P.M2_NEMA_MOUNT_Y        # cy - 12.0
    y_front = P.M2_ACRYLIC_Y0         # cy + 5.5
    thick_y = y_front - y_back        # 17.5 mm

    # Main chamfered rectangular monolith around wheel: X = cx-48..cx+42 (90 mm), Z = 0..104 mm
    body = (
        cq.Workplane("XZ")
        .workplane(offset=-y_front)
        .center(cx - 3.0, 52.0)
        .rect(90.0, 104.0)
        .extrude(thick_y)
        .edges("|Y").chamfer(4.0)
    )

    # Wide lab-style mounting base foot at Z = 0..8 mm (116 x 46 mm centered on wheel)
    base_foot = (
        cq.Workplane("XY")
        .workplane(offset=0.0)
        .center(cx - 3.0, cy - 3.25)
        .rect(116.0, 44.0)
        .extrude(8.0)
        .edges("|Z").chamfer(3.0)
    )
    body = body.union(base_foot)

    # Inlet funnel extension arm reaching to X = M2_INLET_X (133.5 mm) at Z = M2_INLET_Z (103.5 mm)
    # Smooth sloped U-chute from (133.5, Z=103.5) down into (172.0, Z=93.5) right over 12 o'clock pocket!
    def inlet_outer_wire(x_pos, z_floor):
        w = 12.0
        pts = [
            (x_pos, cy - w / 2.0, z_floor - 3.5),
            (x_pos, cy + w / 2.0, z_floor - 3.5),
            (x_pos, cy + w / 2.0, z_floor + 8.5),
            (x_pos, cy - w / 2.0, z_floor + 8.5),
        ]
        vecs = [cq.Vector(*p) for p in pts]
        return cq.Wire.makePolygon(vecs + [vecs[0]])

    def inlet_inner_wire(x_pos, z_floor):
        w = 6.6   # slightly wider than M1 chute (6.0 mm) so beads never catch the rim!
        pts = [
            (x_pos, cy - w / 2.0, z_floor),
            (x_pos, cy + w / 2.0, z_floor),
            (x_pos, cy + w / 2.0, z_floor + 11.0),
            (x_pos, cy - w / 2.0, z_floor + 11.0),
        ]
        vecs = [cq.Vector(*p) for p in pts]
        return cq.Wire.makePolygon(vecs + [vecs[0]])

    inlet_ext = cq.Workplane(obj=cq.Solid.makeLoft([
        inlet_outer_wire(P.M2_INLET_X, P.M2_INLET_Z),
        inlet_outer_wire(cx - 2.0, 96.5),
    ], ruled=True))
    body = body.union(inlet_ext)

    # Cut wheel cavity: Ø77.6 mm from front face (y_front) back to cy - 3.7 mm (depth = 9.2 mm)
    wheel_cav = (
        cq.Workplane("XZ")
        .workplane(offset=-y_front - 0.5)
        .center(cx, cz)
        .circle(P.M2_WHEEL_R + 0.8)
        .extrude(9.7)
    )
    body = body.cut(wheel_cav)

    # Cut inlet bead channel through funnel and top of wheel cavity into 12 o'clock pocket
    inlet_cut = cq.Workplane(obj=cq.Solid.makeLoft([
        inlet_inner_wire(P.M2_INLET_X - 1.0, P.M2_INLET_Z),
        inlet_inner_wire(cx - 1.0, 96.5),
    ], ruled=True))
    body = body.cut(inlet_cut)
    # Vertical drop throat into 12 o'clock pocket (X = cx-3.3..cx+3.3, Z = 90..108)
    throat_cut = (
        cq.Workplane("XY")
        .workplane(offset=90.0)
        .center(cx, cy)
        .rect(6.8, 6.8)
        .extrude(18.0)
    )
    body = body.cut(throat_cut)

    # Cut 3 o'clock optical measurement window opening (+X side, Z = 48..66, Y = cy-13..cy+13)
    # Connects wheel rim cleanly to matte-black dark chamber cover
    opt_window = (
        cq.Workplane("YZ")
        .workplane(offset=cx + 32.0)
        .center(cy, cz + 2.0)
        .rect(24.0, 22.0)
        .extrude(16.0)
    )
    body = body.cut(opt_window)

    # Cut 6 o'clock vertical gravity drop chute (Ø6.8 mm bore from wheel cavity bottom Z=20 down to Z=0)
    drop_bore = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(P.M2_DROP_X, P.M2_DROP_Y)
        .circle(P.M2_DROP_BORE_D / 2.0)
        .extrude(24.0)
    )
    body = body.cut(drop_bore)
    # Funneled lead-in chamfer at top of drop chute (Z=16..20)
    drop_funnel = (
        cq.Workplane("XY")
        .workplane(offset=17.0)
        .center(P.M2_DROP_X, P.M2_DROP_Y)
        .circle(4.5)
        .workplane(offset=3.0)
        .circle(3.4)
        .loft(combine=True)
    )
    body = body.cut(drop_funnel)

    # Cut rear (-Y) NEMA 17 pilot bore (Ø22.5 mm) + 4x M3 clearance holes (31 x 31 mm pitch)
    nema_pilot = (
        cq.Workplane("XZ")
        .workplane(offset=-y_back + 1.0)
        .center(cx, cz)
        .circle(P.NEMA17_PILOT_D / 2.0)
        .extrude(-15.0)
    )
    body = body.cut(nema_pilot)
    hp = P.NEMA17_BOLT_PITCH / 2.0
    for dx in (-hp, hp):
        for dz in (-hp, hp):
            nh = (
                cq.Workplane("XZ")
                .workplane(offset=-y_back + 1.0)
                .center(cx + dx, cz + dz)
                .circle(P.M3_CLEAR / 2.0)
                .extrude(-15.0)
            )
            body = body.cut(nh)

    # Cut 1 o'clock TPU wiper mounting pocket & 2x M3 heat-set insert holes
    # Located at ~52 deg from +X (just past 12 o'clock inlet)
    wiper_slot = (
        cq.Workplane("XZ")
        .workplane(offset=-y_front - 0.5)
        .center(cx + 22.0, cz + 36.0)
        .rect(14.0, 10.0)
        .extrude(9.5)
    )
    body = body.cut(wiper_slot)
    for wx in (cx + 18.0, cx + 26.0):
        wh = (
            cq.Workplane("XZ")
            .workplane(offset=-y_front + 8.5)
            .center(wx, cz + 38.0)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(6.0)
        )
        body = body.cut(wh)

    # Cut 4x M3 heat-set insert holes on +X face (X = cx + 42.0) for bolting m2_dark_chamber_cover
    for dy in (-10.0, 10.0):
        for dz in (-16.0, 18.0):
            dh = (
                cq.Workplane("YZ")
                .workplane(offset=cx + 42.5)
                .center(cy + dy, cz + dz)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(-P.M3_INSERT_DEPTH - 1.0)
            )
            body = body.cut(dh)

    # Cut 4x M3 heat-set insert holes on +Y front face (y_front) for smoked acrylic inspection window
    for dx in (-40.0, 34.0):
        for dz in (12.0, 96.0):
            ah = (
                cq.Workplane("XZ")
                .workplane(offset=-y_front - 0.5)
                .center(cx + dx, dz)
                .circle(P.M3_INSERT_D / 2.0)
                .extrude(P.M3_INSERT_DEPTH + 1.0)
            )
            body = body.cut(ah)

    # Cut 4x M3 base mounting holes (for bolting Module 2 onto Module 3 bridge)
    for dx in (-50.0, 44.0):
        for dy in (-16.0, 12.0):
            bh = (
                cq.Workplane("XY")
                .workplane(offset=-1.0)
                .center(cx + dx, cy + dy)
                .circle(P.M3_CLEAR / 2.0)
                .extrude(10.0)
            )
            body = body.cut(bh)

    # Cut 9 o'clock WHEEL_HOME endstop mounting holes (2x M2.5, 9.5 mm vertical pitch on -Y rear)
    for dz in (-4.75, 4.75):
        eh = (
            cq.Workplane("XZ")
            .workplane(offset=-y_back + 1.0)
            .center(cx - 32.0, cz + dz)
            .circle(P.M25_INSERT_D / 2.0)
            .extrude(-6.0)
        )
        body = body.cut(eh)

    return body


def make_dark_chamber_cover():
    """
    Matte-Black PLA light-tight dark chamber & Sensor Board carrier.
    Bolts onto +X face of m2_housing_body (X = M2_X + 42.0 = 214.0 mm -> extends to X = 228.0 mm).
    WAIT: Let's align exact Sensor Board F.Cu face at X = M2_SENSOR_PCB_X = 216.0 mm!
      - Bead outer sidewall at 3 o'clock: X = 209.0 mm
      - Optical working distance: 7.00 mm -> PCB F.Cu at X = 216.0 mm
      - PCB spans Y = M2_Y - 18.0 .. M2_Y + 18.0 (36.0 mm), Z = M2_Z_WHEEL - 15.5 .. M2_Z_WHEEL + 10.5 (26.0 mm)
      - 4x M2.5 standoff bosses at exact sensor_pcb_to_global(3,3), (33,3), (3,23), (33,23) (30x20 mm pitch, 0.00 mm error!)
      - Internal matte-black optical baffle isolates AS7341+2xLEDs (Z=56.0) from ITR8307 (Z=62.5) and from J1 JST-XH (Z=45.3)!
    """
    cx, cy, cz = P.M2_X, P.M2_Y, P.M2_Z_WHEEL
    x_mount = cx + 42.0               # 214.0 mm (mates flush with m2_housing_body +X face)
    x_pcb = P.M2_SENSOR_PCB_X         # 216.0 mm (F.Cu face)
    x_back = x_pcb + P.SENSOR_PCB_T + 10.4   # 228.0 mm (light-tight rear enclosure wall)

    # Outer dark chamber shell: X = 214..228 mm (14 mm deep), Y = cy-22..cy+22 (44 mm), Z = 36..78 (42 mm)
    # Plus light-baffle snout protruding into housing optical window from X = 210..214 mm!
    shell = (
        cq.Workplane("YZ")
        .workplane(offset=x_mount)
        .center(cy, cz + 1.0)
        .rect(44.0, 44.0)
        .extrude(x_back - x_mount)
        .edges("|X").chamfer(2.5)
    )
    # Light-trap snout extending into housing window (X = 210.5..214.0, clears wheel rim at X=210.0 by 0.5 mm!)
    snout = (
        cq.Workplane("YZ")
        .workplane(offset=cx + 38.6)
        .center(cy, cz + 2.0)
        .rect(23.2, 21.2)
        .extrude(x_mount - (cx + 38.6) + 0.5)
    )
    shell = shell.union(snout)

    # Cut PCB cavity behind X = x_pcb (for 36.4 x 26.4 mm PCB + rear solder/JST clearance to X = 225.5)
    pcb_cy = cy
    pcb_cz = cz + (P.SENSOR_PCB_H / 2.0 - P.SENSOR_U1_XY[1])  # 56.0 + (13.0 - 15.5) = 53.5 mm
    pcb_cav = (
        cq.Workplane("YZ")
        .workplane(offset=x_pcb)
        .center(pcb_cy, pcb_cz)
        .rect(P.SENSOR_PCB_W + 0.6, P.SENSOR_PCB_H + 0.6)
        .extrude(x_back - x_pcb - 2.5)
    )
    shell = shell.cut(pcb_cav)

    # Cut AS7341 + 2x Cree LEDs optical chamber aperture (X = 210..216.5, Y = cy-11..cy+11, Z = 51.5..59.5)
    # Symmetrically frames D1 (Y-8), U1 (Y=0), D2 (Y+8) at Z=56.0!
    as_cav = (
        cq.Workplane("YZ")
        .workplane(offset=cx + 38.0)
        .center(cy, cz)
        .rect(21.0, 8.2)
        .extrude(x_pcb - (cx + 38.0) + 1.0)
    )
    shell = shell.cut(as_cav)

    # Cut dedicated ITR8307 IR bead-presence gate aperture (Z = 62.5, Y = cy, 5.5 x 4.5 mm)
    # Separated from AS7341 chamber by a solid 1.5 mm matte-black optical divider rib (Z = 59.5..60.75)!
    _, itr_y, itr_z = P.sensor_pcb_to_global(*P.SENSOR_U3_XY)
    itr_cav = (
        cq.Workplane("YZ")
        .workplane(offset=cx + 38.0)
        .center(itr_y, itr_z)
        .rect(6.0, 4.4)
        .extrude(x_pcb - (cx + 38.0) + 1.0)
    )
    shell = shell.cut(itr_cav)

    # Cut 7-pin JST-XH (J1) connector recess + bottom cable exit slot (Z = 35..49, Y = cy-11..cy+11)
    # Fully isolated below the optical chamber floor (Z = 51.5) -> zero light leak!
    jst_slot = (
        cq.Workplane("YZ")
        .workplane(offset=x_mount + 1.5)
        .center(cy, 41.5)
        .rect(22.0, 14.0)
        .extrude(x_back - x_mount - 3.5)
    )
    shell = shell.cut(jst_slot)
    # Bottom exit opening for the 7-wire JST-XH harness
    cable_exit = (
        cq.Workplane("XY")
        .workplane(offset=34.0)
        .center(x_pcb + 4.0, cy)
        .rect(8.5, 22.0)
        .extrude(10.0)
    )
    shell = shell.cut(cable_exit)

    # Add 4x M2.5 PCB standoff bosses at exact sensor-board mounting hole coordinates (3,3), (33,3), (3,23), (33,23)
    # Bosses sit from X = x_mount to X = x_pcb (F.Cu registration plane), with Ø3.5 mm M2.5 insert holes!
    for (px, py) in P.SENSOR_PCB_HOLES:
        _, gy, gz = P.sensor_pcb_to_global(px, py)
        boss = (
            cq.Workplane("YZ")
            .workplane(offset=x_mount)
            .center(gy, gz)
            .circle(3.0)
            .extrude(x_pcb - x_mount)
        )
        shell = shell.union(boss)
        # Drill M2.5 heat-set insert / screw bore from back through boss
        hole = (
            cq.Workplane("YZ")
            .workplane(offset=x_mount - 0.5)
            .center(gy, gz)
            .circle(P.M25_INSERT_D / 2.0)
            .extrude(x_back - x_mount + 1.5)
        )
        shell = shell.cut(hole)

    # 4x M3 clearance holes matching m2_housing_body +X face (dy=+-10, dz=-16/+18)
    for dy in (-10.0, 10.0):
        for dz in (-16.0, 18.0):
            mh = (
                cq.Workplane("YZ")
                .workplane(offset=x_mount - 1.0)
                .center(cy + dy, cz + dz)
                .circle(P.M3_CLEAR / 2.0)
                .extrude(x_back - x_mount + 2.0)
            )
            shell = shell.cut(mh)

    return shell


def make_tpu_wiper():
    """
    Soft TPU 95A anti-jam wiper lip bolted at 1 o'clock in m2_housing_body.
    Gently brushes any double/half-seated bead back into the inlet without pinching.
    """
    cx, cy, cz = P.M2_X, P.M2_Y, P.M2_Z_WHEEL
    # Mounting block sits in wiper_slot (X = cx+15..29, Z = cz+31..41, Y = cy-3.2..cy+3.2)
    block = (
        cq.Workplane("XZ")
        .workplane(offset=-cy - 3.0)
        .center(cx + 22.0, cz + 37.5)
        .rect(13.0, 7.0)
        .extrude(6.0)
    )
    # Flexible 1.4 mm tapered wiper blade curving down toward wheel rim (R=38.3 mm at ~55 deg)
    pts = [
        (cx + 16.0, cz + 34.5),
        (cx + 18.0, cz + 34.5),
        (cx + 23.0, cz + 30.8),
        (cx + 21.8, cz + 29.8),
    ]
    blade = (
        cq.Workplane("XZ")
        .workplane(offset=-cy - 2.8)
        .polyline(pts).close()
        .extrude(5.6)
    )
    wiper = block.union(blade)
    for wx in (cx + 18.0, cx + 26.0):
        wh = (
            cq.Workplane("XZ")
            .workplane(offset=-cy - 4.0)
            .center(wx, cz + 38.0)
            .circle(P.M3_CLEAR / 2.0)
            .extrude(8.0)
        )
        wiper = wiper.cut(wh)
    return wiper


def make_controller_tray():
    """
    Style B open-top electronics tray for the 108.0 x 70.0 mm Main Controller PCB.
    - 4x M3 standoffs at exact 100.0 x 62.0 mm pitch ((4,4), (104,4), (4,66), (104,66)).
    - Open top & low rear wall around ESP32-S3 antenna keepout (x=6.5..54.5, y=63.25..70.0) -> zero metal!
    - Side cutouts for USB-C (-X edge), 24V_IN / COIL_OUT / SENSOR_BUS (-Y edge).
    - Positioned neatly behind Module 2 at (MAIN_TRAY_CX, MAIN_TRAY_CY, Z=0).
    """
    tx = P.MAIN_TRAY_CX
    ty = P.MAIN_TRAY_CY
    w_in = P.MAIN_PCB_W + 2.0     # 110.0 mm
    h_in = P.MAIN_PCB_H + 2.0     # 72.0 mm
    wall = 3.0
    w_out = w_in + 2.0 * wall     # 116.0 mm
    h_out = h_in + 2.0 * wall     # 78.0 mm
    tray_h = 20.0
    floor_t = 3.0

    tray = (
        cq.Workplane("XY")
        .workplane(offset=0.0)
        .center(tx, ty)
        .rect(w_out, h_out)
        .extrude(tray_h)
        .edges("|Z").chamfer(3.0)
    )
    # Hollow interior
    cav = (
        cq.Workplane("XY")
        .workplane(offset=floor_t)
        .center(tx, ty)
        .rect(w_in, h_in)
        .extrude(tray_h)
    )
    tray = tray.cut(cav)

    # USB-C cutout on -X edge (PCB y = 36.0 -> ty - 35 + 36 = ty + 1.0, Z = 7..18)
    usb_cut = (
        cq.Workplane("XY")
        .workplane(offset=P.MAIN_TRAY_PCB_Z - 1.0)
        .center(tx - w_out / 2.0, ty + 1.0)
        .rect(10.0, 16.0)
        .extrude(14.0)
    )
    tray = tray.cut(usb_cut)

    # Terminal block & sensor bus cutout along -Y edge (24V J1, COIL J2, SENSOR_BUS J9)
    term_cut = (
        cq.Workplane("XY")
        .workplane(offset=P.MAIN_TRAY_PCB_Z)
        .center(tx, ty - h_out / 2.0)
        .rect(94.0, 10.0)
        .extrude(14.0)
    )
    tray = tray.cut(term_cut)

    # Low open window along +Y edge for ESP32-S3 antenna keepout (zero obstruction!)
    ant_cut = (
        cq.Workplane("XY")
        .workplane(offset=P.MAIN_TRAY_PCB_Z)
        .center(tx - 22.0, ty + h_out / 2.0)
        .rect(56.0, 10.0)
        .extrude(14.0)
    )
    tray = tray.cut(ant_cut)

    # 4x M3 PCB standoffs (floor Z=3 to PCB underside Z=8 -> 5 mm tall) at exact 100x62 mm pitch
    x0 = tx - P.MAIN_PCB_W / 2.0
    y0 = ty - P.MAIN_PCB_H / 2.0
    for (hx, hy) in P.MAIN_PCB_HOLES:
        gx, gy = x0 + hx, y0 + hy
        st = (
            cq.Workplane("XY")
            .workplane(offset=floor_t - 0.5)
            .center(gx, gy)
            .circle(3.8)
            .extrude(P.MAIN_TRAY_PCB_Z - floor_t + 0.5)
        )
        tray = tray.union(st)
        sh = (
            cq.Workplane("XY")
            .workplane(offset=floor_t)
            .center(gx, gy)
            .circle(P.M3_INSERT_D / 2.0)
            .extrude(P.MAIN_TRAY_PCB_Z - floor_t + 1.0)
        )
        tray = tray.cut(sh)

    return tray


def export_side_panel_acrylic_2d():
    """
    3 mm smoked acrylic front inspection window for Module 2 (SVG + DXF, 1:1 mm for Atomstack A40 Max).
    Matches m2_housing_body +Y face (90 x 104 mm chamfered profile) with 4x M3 holes.
    """
    w, h = 90.0, 104.0
    ch = 4.0
    # Local origin at bottom-left (0, 0) of panel; wheel center at (48.0, 56.0)
    pts = [
        (ch, 0), (w - ch, 0), (w, ch), (w, h - ch),
        (w - ch, h), (ch, h), (0, h - ch), (0, ch),
    ]
    # 4x M3 mounting holes matching housing (dx=-40,+34 relative to wheel cx -> panel X = 48-40=8, 48+34=82; Z = 12, 96)
    holes = [(8.0, 12.0), (82.0, 12.0), (8.0, 96.0), (82.0, 96.0)]

    # DXF
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "CUT_OUTER"})
    for (hx, hy) in holes:
        msp.add_circle((hx, hy), P.M3_CLEAR / 2.0, dxfattribs={"layer": "CUT_HOLES"})
    # Subtle engraved inspection ring around bead wheel
    msp.add_circle((48.0, 56.0), P.M2_WHEEL_R + 1.0, dxfattribs={"layer": "ENGRAVE_RING"})
    doc.saveas(OUT_DIR / "m2_side_panel_acrylic.dxf")

    # SVG (1:1 mm units for LightBurn)
    pad = 8.0
    sw, sh = w + 2 * pad, h + 2 * pad
    dwg = svgwrite.Drawing(
        str(OUT_DIR / "m2_side_panel_acrylic.svg"),
        size=(f"{sw:.2f}mm", f"{sh:.2f}mm"),
        viewBox=f"0 0 {sw:.2f} {sh:.2f}",
    )
    svg_pts = [(pad + x, pad + (h - y)) for (x, y) in pts]
    dwg.add(dwg.polygon(svg_pts, fill="none", stroke="#000000", stroke_width=0.2))
    for (hx, hy) in holes:
        dwg.add(dwg.circle(center=(pad + hx, pad + (h - hy)), r=P.M3_CLEAR / 2.0, fill="none", stroke="#ff0000", stroke_width=0.2))
    dwg.add(dwg.circle(center=(pad + 48.0, pad + (h - 56.0)), r=P.M2_WHEEL_R + 1.0, fill="none", stroke="#00aa00", stroke_width=0.15))
    dwg.save()
    print("Exported m2_side_panel_acrylic.svg & .dxf (90 x 104 mm, 3 mm smoked acrylic)")


if __name__ == "__main__":
    export_part(make_bead_wheel(), "m2_bead_wheel")
    export_part(make_housing_body(), "m2_housing_body")
    export_part(make_dark_chamber_cover(), "m2_dark_chamber_cover")
    export_part(make_tpu_wiper(), "m2_tpu_wiper")
    export_part(make_controller_tray(), "m2_controller_tray")
    export_side_panel_acrylic_2d()
