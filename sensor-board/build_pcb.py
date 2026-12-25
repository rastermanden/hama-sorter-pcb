#!/usr/bin/env python3
# NOTE: the committed .kicad_pcb is authoritative. It was post-processed after generation (fiducials, routing fixes, keepouts, test-point labels). Re-running this script overwrites those fixes.
"""Generate KiCad 9 PCB (hama_sensor_board.kicad_pcb) for Hama Sorter v1 Dark-Chamber Sensor Board.
Dimensions: 36.0 x 26.0 mm, 2-layer, single-sided SMT on F.Cu (JLCPCB Economic PCBA).
Mounting holes: 4x M2.5 (2.7 mm drill) at (3, 3), (33, 3), (3, 23), (33, 23) in bottom-left origin coordinates.
"""
import math, pathlib, sys, pcbnew

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from pcb_router import GridRouter, cleanup_tracks

PCB_PATH = ROOT / "hama_sensor_board.kicad_pcb"
SYS_FP = "/usr/share/kicad/footprints"
LOC_FP = str(ROOT / "sensor_board.pretty")
LOGO_FP = str(ROOT.parent / "lib" / "Jensen_Logo.pretty")

NET_NAMES = [
    "GND", "+5V", "+3V3", "+1V8",
    "I2C_SDA", "I2C_SCL", "LED_EN", "BEAD_GATE",
    "AS_INT", "LED1_A", "LED2_A", "LED_K", "IR_LED_A",
]

net_defs = "\n".join(f'  (net {i+1} "{n}")' for i, n in enumerate(NET_NAMES))
min_pcb = f"""(kicad_pcb
  (version 20241229)
  (generator "hama_sorter_gen")
  (generator_version "9.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (44 "Edge.Cuts" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )
  (setup
    (pad_to_mask_clearance 0.0)
    (allow_soldermask_bridges_in_footprints yes)
    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))
  )
  (net 0 "")
{net_defs}
)
"""
PCB_PATH.write_text(min_pcb, encoding="utf-8")

def mm(v): return pcbnew.FromMM(float(v))
def pt(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.LoadBoard(str(PCB_PATH))
nets = {n.GetNetname(): n for n in board.GetNetsByName().values() if n.GetNetname()}

OX, OY = 100.0, 100.0
W, H = 36.0, 26.0
CR = 1.5

def bx(ux): return OX + ux
def by(uy): return OY + H - uy
def bpt(ux, uy): return pt(bx(ux), by(uy))

ds = board.GetDesignSettings()
ds.SetAuxOrigin(pt(OX, OY + H))
ds.SetGridOrigin(pt(OX, OY + H))

def add_edge_line(x1, y1, x2, y2):
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetWidth(mm(0.1))
    seg.SetStart(pt(x1, y1))
    seg.SetEnd(pt(x2, y2))
    board.Add(seg)

def add_edge_arc(cx, cy, r, a1_deg, a2_deg):
    arc = pcbnew.PCB_SHAPE(board)
    arc.SetShape(pcbnew.SHAPE_T_ARC)
    arc.SetLayer(pcbnew.Edge_Cuts)
    arc.SetWidth(mm(0.1))
    a1, a2, am = math.radians(a1_deg), math.radians(a2_deg), math.radians((a1_deg + a2_deg) / 2.0)
    arc.SetArcGeometry(
        pt(cx + r * math.cos(a1), cy + r * math.sin(a1)),
        pt(cx + r * math.cos(am), cy + r * math.sin(am)),
        pt(cx + r * math.cos(a2), cy + r * math.sin(a2)),
    )
    board.Add(arc)

add_edge_line(OX + CR, OY, OX + W - CR, OY)
add_edge_line(OX + W, OY + CR, OX + W, OY + H - CR)
add_edge_line(OX + W - CR, OY + H, OX + CR, OY + H)
add_edge_line(OX, OY + H - CR, OX, OY + CR)
add_edge_arc(OX + W - CR, OY + CR, CR, 270, 360)
add_edge_arc(OX + W - CR, OY + H - CR, CR, 0, 90)
add_edge_arc(OX + CR, OY + H - CR, CR, 90, 180)
add_edge_arc(OX + CR, OY + CR, CR, 180, 270)

def place_fp(lib_dir, fp_name, ref, val, ux, uy, rot_deg=0, pin_nets=None, hide_ref=True):
    fp = pcbnew.FootprintLoad(lib_dir, fp_name)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(bpt(ux, uy))
    fp.SetOrientationDegrees(rot_deg)
    fp.Reference().SetVisible(not hide_ref)
    fp.Value().SetVisible(False)
    if pin_nets:
        for pad in fp.Pads():
            pnum = pad.GetNumber()
            if pnum in pin_nets and pin_nets[pnum] in nets:
                pad.SetNet(nets[pin_nets[pnum]])
    board.Add(fp)
    return fp

# 4x M2.5 mounting holes at (3,3), (33,3), (3,23), (33,23) -> 30.0 x 20.0 mm pitch
for i, (hx, hy) in enumerate([(3.0, 3.0), (33.0, 3.0), (3.0, 23.0), (33.0, 23.0)], start=1):
    place_fp(f"{SYS_FP}/MountingHole.pretty", "MountingHole_2.7mm_M2.5", f"H{i}", "M2.5", hx, hy, hide_ref=True)

# Optical cluster (centered at x=18.0, y=15.0)
place_fp(LOC_FP, "AMS_OLGA-8_2.0x3.1mm_P0.8mm", "U1", "AS7341-DLGM", 18.0, 15.5, rot_deg=0,
         pin_nets={"1": "+1V8", "2": "I2C_SCL", "3": "GND", "5": "GND", "7": "AS_INT", "8": "I2C_SDA"}, hide_ref=True)
place_fp(LOC_FP, "LED_Cree_JB3030_3.0x3.0mm", "D1", "JB3030_5000K_CRI90", 10.0, 15.5, rot_deg=90,
         pin_nets={"1": "LED_K", "2": "LED1_A"}, hide_ref=False)
place_fp(LOC_FP, "LED_Cree_JB3030_3.0x3.0mm", "D2", "JB3030_5000K_CRI90", 26.0, 15.5, rot_deg=90,
         pin_nets={"1": "LED_K", "2": "LED2_A"}, hide_ref=False)
place_fp(LOC_FP, "Everlight_ITR8307_SMD4", "U3", "ITR8307/TR8", 18.0, 22.0, rot_deg=0,
         pin_nets={"1": "GND", "2": "IR_LED_A", "3": "BEAD_GATE", "4": "GND"}, hide_ref=True)

# Support electronics (well-spaced)
place_fp(f"{SYS_FP}/Package_TO_SOT_SMD.pretty", "SOT-23", "U2", "XC6206P182MR", 11.0, 10.2, rot_deg=0,
         pin_nets={"1": "GND", "2": "+1V8", "3": "+3V3"})
place_fp(f"{SYS_FP}/Capacitor_SMD.pretty", "C_0603_1608Metric", "C1", "1uF", 6.5, 10.2, rot_deg=0,
         pin_nets={"1": "+3V3", "2": "GND"})
place_fp(f"{SYS_FP}/Capacitor_SMD.pretty", "C_0603_1608Metric", "C2", "1uF", 15.0, 10.2, rot_deg=90,
         pin_nets={"1": "+1V8", "2": "GND"})
place_fp(f"{SYS_FP}/Capacitor_SMD.pretty", "C_0603_1608Metric", "C3", "100nF", 13.5, 13.5, rot_deg=90,
         pin_nets={"1": "+1V8", "2": "GND"})
place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R6", "10k", 22.5, 13.5, rot_deg=90,
         pin_nets={"1": "+1V8", "2": "AS_INT"})

place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R1", "100R", 5.0, 15.0, rot_deg=90,
         pin_nets={"1": "+5V", "2": "LED1_A"})
place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R2", "100R", 31.0, 15.0, rot_deg=90,
         pin_nets={"1": "+5V", "2": "LED2_A"})
place_fp(f"{SYS_FP}/Package_TO_SOT_SMD.pretty", "SOT-23", "Q1", "AO3400A", 25.0, 10.2, rot_deg=0,
         pin_nets={"1": "LED_EN", "2": "GND", "3": "LED_K"})
place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R3", "10k", 29.5, 10.2, rot_deg=90,
         pin_nets={"1": "LED_EN", "2": "GND"})

place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R4", "150R", 13.2, 22.0, rot_deg=90,
         pin_nets={"1": "+3V3", "2": "IR_LED_A"})
place_fp(f"{SYS_FP}/Resistor_SMD.pretty", "R_0603_1608Metric", "R5", "10k", 22.8, 22.0, rot_deg=90,
         pin_nets={"1": "+3V3", "2": "BEAD_GATE"})

# J1: 7-pin JST-XH centered along bottom edge (Pin 1 at x=10.5 .. Pin 7 at x=25.5, y=4.8 -> clear of H1/H2 & bottom edge!)
place_fp(f"{SYS_FP}/Connector_JST.pretty", "JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical", "J1", "JST_XH_7P", 10.5, 4.8, rot_deg=0,
         pin_nets={"1": "+5V", "2": "+3V3", "3": "GND", "4": "I2C_SDA", "5": "I2C_SCL", "6": "LED_EN", "7": "BEAD_GATE"}, hide_ref=False)

router = GridRouter(board, OX, OY, W, H, step=0.20, clearance=0.26)
# Clean L-shaped fan-out from U1 (0.8mm pitch OLGA-8) to well-spaced breakout points
u1_fp = board.FindFootprintByReference("U1")
u1_break = {
    "1": (-1.5, -1.2),  # +1V8 up-left
    "2": (-2.2, 0.0),   # I2C_SCL far-left
    "3": (-1.5, 1.2),   # GND down-left
    "5": (1.5, 1.2),    # GND down-right
    "7": (2.2, 0.0),    # AS_INT far-right
    "8": (1.5, -1.2),   # I2C_SDA up-right
}
for pad in u1_fp.Pads():
    pnum = pad.GetNumber()
    if pnum in u1_break:
        dx, dy = u1_break[pnum]
        px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
        nname = pad.GetNetname()
        mx, my = px + (0.85 if dx > 0 else -0.85), py
        ex, ey = px + dx, py + dy
        router._add_track(px, py, mx, my, nname, 0.20, 0)
        router._add_track(mx, my, ex, ey, nname, 0.20, 0)
        for t in [0.0, 0.25, 0.5, 0.75, 1.0]:
            gx, gy = router.xy2g(px + (mx - px) * t, py + (my - py) * t)
            router._mark_track_cell(0, gx, gy, nname, 0.22)
            gx2, gy2 = router.xy2g(mx + (ex - mx) * t, my + (ey - my) * t)
            router._mark_track_cell(0, gx2, gy2, nname, 0.22)
for i, tup in enumerate(router.all_pads):
    ref, pnum, px, py, bw, bh, nname, layers = tup
    if ref == "U1" and pnum in u1_break:
        dx, dy = u1_break[pnum]
        router.all_pads[i] = (ref, pnum, px + dx, py + dy, 0.2, 0.2, nname, layers)

failed_gnd = router.connect_smd_gnd_vias()
failed_nets = router.route_all_nets(power_nets={"+5V", "+3V3", "+1V8"}, default_width=0.20, power_width=0.30)
print("Failed signal/power routes:", failed_nets)
print("Failed GND vias:", failed_gnd)

# Solid GND copper pour on B.Cu
zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(nets["GND"])
zone.SetMinThickness(mm(0.2))
zone.SetThermalReliefGap(mm(0.3))
zone.SetThermalReliefSpokeWidth(mm(0.3))
zone.SetLocalClearance(mm(0.25))
outline = zone.Outline()
outline.NewOutline()
for px, py in [(OX + 0.5, OY + 0.5), (OX + W - 0.5, OY + 0.5), (OX + W - 0.5, OY + H - 0.5), (OX + 0.5, OY + H - 0.5)]:
    outline.Append(mm(px), mm(py))
board.Add(zone)

def add_silk(text, ux, uy, size=0.9, layer=pcbnew.B_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(bpt(ux, uy))
    t.SetLayer(layer)
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    board.Add(t)

cleanup_tracks(board)

# Jensen raster-J logo (6 mm on F.SilkS, clear of pads/vias/holes, excluded from BOM/CPL)
logo_fp = pcbnew.FootprintLoad(LOGO_FP, "Jensen_Logo_6mm")
logo_fp.SetReference("LOGO1")
logo_fp.SetPosition(bpt(8.8, 21.2))
logo_fp.SetOrientationDegrees(0)
logo_fp.Reference().SetVisible(False)
logo_fp.Value().SetVisible(False)
board.Add(logo_fp)

# J1 pin-1 silkscreen mark (dot inside J1 footprint outside body/pads + "1" label)
j1_fp = board.FindFootprintByReference("J1")
j1_dot = pcbnew.PCB_SHAPE(j1_fp)
j1_dot.SetShape(pcbnew.SHAPE_T_CIRCLE)
j1_dot.SetLayer(pcbnew.F_SilkS)
j1_dot.SetFilled(True)
j1_dot.SetWidth(mm(0.15))
j1_dot.SetCenter(bpt(6.8, 4.8))
j1_dot.SetEnd(bpt(7.25, 4.8))
j1_fp.Add(j1_dot)
add_silk("1", 6.8, 6.2, size=0.85, layer=pcbnew.F_SilkS)

# Version text on component side (F.SilkS), bumped to v2
add_silk("HAMA SENSOR v2", 29.2, 19.2, size=0.85, layer=pcbnew.F_SilkS)
add_silk("AS7341 + 5000K CRI90", 18.0, 1.4, size=0.85, layer=pcbnew.B_SilkS)
add_silk("U1", 18.0, 18.3, size=0.85, layer=pcbnew.F_SilkS)
add_silk("U3", 20.8, 22.0, size=0.85, layer=pcbnew.F_SilkS)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

pcbnew.SaveBoard(str(PCB_PATH), board)
print("Saved hama_sensor_board.kicad_pcb OK")
