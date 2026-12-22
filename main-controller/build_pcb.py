#!/usr/bin/env python3
"""Generate KiCad 9 PCB (hama_main_controller.kicad_pcb) for Hama Sorter v2 Main Controller Carrier-PCB.
Dimensions: 108.0 x 70.0 mm, 2-layer, single-sided SMT on F.Cu (JLCPCB Economic PCBA) + THT sockets/headers.
Mounting holes: 4x M3 (3.2 mm drill) at (4, 4), (104, 4), (4, 66), (104, 66) -> 100.0 x 62.0 mm pitch.
Antenna keepout: x=6.5..54.5 mm, y=63.25..70.0 mm copper-free on ALL layers (full Espressif ±15 mm keepout).
"""
import math, pathlib, sys, pcbnew

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from pcb_router import GridRouter

PCB_PATH = ROOT / "hama_main_controller.kicad_pcb"
SYS_FP = "/usr/share/kicad/footprints"

NET_NAMES = [
    "GND", "+24V", "+5V", "+3V3", "VBUS", "V24_RAW", "RPP_G",
    "BUCK_BOOT", "BUCK_FB", "BUCK_PH", "BUCK_5V", "BUCK3V3_SW", "BUCK3V3_FB",
    "LED_5V_A", "LED_3V3_A", "STAT_LED_A", "COIL_LED_A",
    "CC1", "CC2", "USB_DP_RAW", "USB_DM_RAW", "USB_DP", "USB_DM",
    "ESP_EN", "ESP_BOOT", "STATUS_LED",
    "X_STEP", "X_DIR", "X_EN", "Y_STEP", "Y_DIR", "Y_EN",
    "FEED_STEP", "FEED_DIR", "FEED_EN",
    "TMC_UART_TX", "TMC_UART_RX",
    "X_M1B", "X_M1A", "X_M2A", "X_M2B",
    "Y_M1B", "Y_M1A", "Y_M2A", "Y_M2B",
    "FEED_M1B", "FEED_M1A", "FEED_M2A", "FEED_M2B",
    "COIL_IN1", "COIL_IN2", "COIL_OUT1", "COIL_OUT2", "COIL_ISEN",
    "X_END", "Y_END", "WHEEL_HOME",
    "I2C_SDA", "I2C_SCL", "LED_EN", "BEAD_GATE",
    "FEED_GATE", "FEED_IR_DRV", "FEED_IR_EN",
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
W, H = 108.0, 70.0
CR = 3.0

def bx(ux): return OX + ux
def by(uy): return OY + H - uy
def bpt(ux, uy): return pt(bx(ux), by(uy))

ds = board.GetDesignSettings()
ds.SetAuxOrigin(pt(OX, OY + H))
ds.SetGridOrigin(pt(OX, OY + H))
ds.m_MinThroughDrill = mm(0.19)  # ESP32-S3-WROOM-1 built-in 0.20mm thermal vias (JLCPCB >= 0.15mm)
ds.m_TrackMinWidth = mm(0.125)
# Default netclass clearance 0.15mm is configured in hama_main_controller.kicad_pro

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

def place_fp(lib_name, fp_name, ref, val, ux, uy, rot_deg=0, pin_nets=None, hide_ref=True):
    fp = pcbnew.FootprintLoad(f"{SYS_FP}/{lib_name}", fp_name)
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

# --- 4x M3 mounting holes at (4,4), (104,4), (4,66), (104,66) -> 100.0 x 62.0 mm pitch ---
for i, (hx, hy) in enumerate([(4.0, 4.0), (104.0, 4.0), (4.0, 66.0), (104.0, 66.0)], start=1):
    place_fp("MountingHole.pretty", "MountingHole_3.2mm_M3", f"H{i}", "M3", hx, hy, hide_ref=True)

# --- 1. ESP32-S3-WROOM-1-N16R8 at (32.0, 56.5) -> built-in keepout (x=6.5..54.5, y=63.25..70) clears H3! ---
esp_pin_nets = {
    "1": "GND", "2": "+3V3", "3": "ESP_EN",
    "4": "X_STEP", "5": "X_DIR", "6": "X_EN",
    "7": "Y_STEP", "8": "Y_DIR", "9": "Y_EN",
    "10": "FEED_STEP", "11": "FEED_DIR", "12": "FEED_EN",
    "13": "USB_DM", "14": "USB_DP",
    "17": "I2C_SDA", "18": "I2C_SCL", "19": "LED_EN", "20": "BEAD_GATE",
    "21": "COIL_IN1", "22": "X_END", "23": "Y_END", "24": "WHEEL_HOME",
    "25": "STATUS_LED", "27": "ESP_BOOT",
    "31": "TMC_UART_TX", "32": "TMC_UART_RX",
    "33": "COIL_IN2",
    "38": "FEED_IR_DRV", "39": "FEED_GATE",
    "40": "GND", "41": "GND",
}
place_fp("RF_Module.pretty", "ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R8", 31.8, 56.5, rot_deg=0, pin_nets=esp_pin_nets, hide_ref=False)

place_fp("Button_Switch_SMD.pretty", "SW_Push_1P1T_NO_Vertical_Wuerth_434133025816", "SW1", "EN", 6.5, 56.0, rot_deg=90, pin_nets={"1": "ESP_EN", "2": "GND"}, hide_ref=False)
place_fp("Button_Switch_SMD.pretty", "SW_Push_1P1T_NO_Vertical_Wuerth_434133025816", "SW2", "BOOT", 6.5, 48.0, rot_deg=90, pin_nets={"1": "ESP_BOOT", "2": "GND"}, hide_ref=False)
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R8", "10k", 13.0, 56.0, rot_deg=90, pin_nets={"1": "+3V3", "2": "ESP_EN"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C9", "1uF", 13.0, 51.5, rot_deg=90, pin_nets={"1": "ESP_EN", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C10", "10uF", 13.0, 46.5, rot_deg=0, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C11", "100nF", 17.0, 56.0, rot_deg=90, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R9", "1k", 44.5, 54.0, rot_deg=90, pin_nets={"1": "STATUS_LED", "2": "STAT_LED_A"})
place_fp("LED_SMD.pretty", "LED_0603_1608Metric", "D7", "RED_STAT", 44.5, 50.0, rot_deg=90, pin_nets={"2": "STAT_LED_A", "1": "GND"})
# Feed-exit sensor passives close to ESP32 IO1/IO2 (module pins 39/38)
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C27", "100nF", 48.6, 60.6, rot_deg=90, pin_nets={"1": "FEED_GATE", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R21", "10k", 48.6, 57.6, rot_deg=90, pin_nets={"1": "+3V3", "2": "FEED_GATE"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R20", "100R", 48.6, 54.6, rot_deg=90, pin_nets={"1": "FEED_IR_DRV", "2": "FEED_IR_EN"})

# --- 2. USB-C Receptacle (left edge) + ESD + CC + OR-ing Schottky ---
usb_nets = {
    "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
    "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
    "A5": "CC1", "B5": "CC2",
    "A6": "USB_DP_RAW", "B6": "USB_DP_RAW", "A7": "USB_DM_RAW", "B7": "USB_DM_RAW",
}
place_fp("Connector_USB.pretty", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "J_USB", "TYPE-C-31-M-12", 4.1, 36.0, rot_deg=270, pin_nets=usb_nets, hide_ref=False)
place_fp("Package_TO_SOT_SMD.pretty", "SOT-23-6", "U2", "USBLC6-2SC6", 13.5, 36.0, rot_deg=0,
         pin_nets={"1": "USB_DP_RAW", "2": "GND", "3": "USB_DM_RAW", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R6", "5.1k", 12.0, 30.5, rot_deg=0, pin_nets={"1": "CC1", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R7", "5.1k", 12.0, 41.5, rot_deg=0, pin_nets={"1": "CC2", "2": "GND"})
place_fp("Package_TO_SOT_SMD.pretty", "SOT-583-8", "D6", "LM66200DRLR", 20.5, 35.5, rot_deg=0,
         pin_nets={"1": "GND", "2": "+5V", "3": "VBUS", "4": "GND", "5": "GND", "6": "BUCK_5V", "7": "+5V"}, hide_ref=False)

# --- 3. 24V Input + Reverse-Polarity P-MOSFET + TVS + TPS5430 Buck + TLV62569 3.3V ---
place_fp("TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J1", "24V_IN", 11.5, 7.5, rot_deg=0,
         pin_nets={"1": "V24_RAW", "2": "GND"}, hide_ref=True)
place_fp("Package_TO_SOT_SMD.pretty", "TO-252-2", "Q1", "AOD4185", 11.0, 20.5, rot_deg=90,
         pin_nets={"1": "RPP_G", "2": "V24_RAW", "3": "+24V"}, hide_ref=False)
place_fp("Diode_SMD.pretty", "D_SOD-123", "D1", "BZT52C12", 18.5, 22.0, rot_deg=0, pin_nets={"1": "+24V", "2": "RPP_G"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R1", "100k", 18.5, 18.0, rot_deg=0, pin_nets={"1": "RPP_G", "2": "GND"})
place_fp("Diode_SMD.pretty", "D_SMB", "D2", "SMBJ28A", 23.5, 9.0, rot_deg=0, pin_nets={"1": "+24V", "2": "GND"})

place_fp("Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U3", "TPS5430DDAR", 31.5, 20.0, rot_deg=0,
         pin_nets={"1": "BUCK_BOOT", "4": "BUCK_FB", "6": "GND", "7": "+24V", "8": "BUCK_PH", "9": "GND"}, hide_ref=False)
place_fp("Capacitor_SMD.pretty", "CP_Elec_6.3x7.7", "C1", "100uF_35V", 23.0, 28.0, rot_deg=0, pin_nets={"1": "+24V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_1206_3216Metric", "C2", "10uF_50V", 25.0, 21.0, rot_deg=90, pin_nets={"1": "+24V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C3", "100nF", 25.0, 16.0, rot_deg=90, pin_nets={"1": "+24V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C4", "10nF", 31.5, 25.5, rot_deg=0, pin_nets={"1": "BUCK_BOOT", "2": "BUCK_PH"})
place_fp("Diode_SMD.pretty", "D_SMA", "D3", "SS54", 37.5, 25.5, rot_deg=0, pin_nets={"1": "BUCK_PH", "2": "GND"})
place_fp("Inductor_SMD.pretty", "L_Bourns_SRP7028A_7.3x6.6mm", "L1", "15uH_4A", 43.0, 18.0, rot_deg=0, pin_nets={"1": "BUCK_PH", "2": "BUCK_5V"}, hide_ref=False)
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R3", "10k", 32.5, 10.5, rot_deg=0, pin_nets={"1": "BUCK_FB", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "CP_Elec_6.3x7.7", "C5", "100uF_35V", 42.5, 8.5, rot_deg=0, pin_nets={"1": "BUCK_5V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C6", "22uF", 35.5, 6.5, rot_deg=0, pin_nets={"1": "BUCK_5V", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R2", "30.9k", 32.5, 13.5, rot_deg=0, pin_nets={"1": "BUCK_5V", "2": "BUCK_FB"})

# TLV62569 5V->3.3V buck + Power LEDs. CIN/COUT/L per datasheet; FB divider 100k/22k.
place_fp("Package_TO_SOT_SMD.pretty", "SOT-23-5", "U7", "TLV62569DBVR", 31.0, 35.5, rot_deg=0,
         pin_nets={"1": "+5V", "2": "GND", "3": "BUCK3V3_SW", "4": "+5V", "5": "BUCK3V3_FB"}, hide_ref=False)
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C7", "10uF", 26.0, 39.5, rot_deg=0, pin_nets={"1": "+5V", "2": "GND"})
place_fp("Inductor_SMD.pretty", "L_Changjiang_FNR4020S", "L2", "2.2uH", 36.2, 35.5, rot_deg=0, pin_nets={"1": "BUCK3V3_SW", "2": "+3V3"}, hide_ref=False)
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C8", "22uF", 36.2, 39.6, rot_deg=0, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R22", "100k", 31.0, 39.2, rot_deg=0, pin_nets={"1": "+3V3", "2": "BUCK3V3_FB"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R23", "22k", 31.0, 32.0, rot_deg=0, pin_nets={"1": "BUCK3V3_FB", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R4", "1k", 38.8, 28.15, rot_deg=0, pin_nets={"1": "+5V", "2": "LED_5V_A"})
place_fp("LED_SMD.pretty", "LED_0603_1608Metric", "D4", "WHITE_5V", 42.0, 28.15, rot_deg=0, pin_nets={"2": "LED_5V_A", "1": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R5", "1k", 35.5, 41.6, rot_deg=0, pin_nets={"1": "+3V3", "2": "LED_3V3_A"})
place_fp("LED_SMD.pretty", "LED_0603_1608Metric", "D5", "RED_3V3", 39.0, 41.6, rot_deg=0, pin_nets={"2": "LED_3V3_A", "1": "GND"})

# --- 4. 3x TMC2209 StepSticks (X, Y, FEED) + Motor Headers + Bulk Caps (clear of keepout x<=54.5!) ---
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R10", "1k", 49.0, 48.0, rot_deg=90, pin_nets={"1": "TMC_UART_TX", "2": "TMC_UART_RX"})

tmc_specs = [
    ("U4", "TMC2209_X", "X", "GND", "GND", "J3", "C12", "C13", "C14", 56.0),
    ("U5", "TMC2209_Y", "Y", "+3V3", "GND", "J4", "C15", "C16", "C17", 72.5),
    ("U6", "TMC2209_FEED", "FEED", "GND", "+3V3", "J5", "C18", "C19", "C20", 89.0),
]
for uref, uval, axis, ms1, ms2, jref, cbulk, cvm, cvio, ux in tmc_specs:
    place_fp("Module.pretty", "Pololu_Breakout-16_15.2x20.3mm", uref, uval, ux, 56.5, rot_deg=0, pin_nets={
        "1": f"{axis}_EN", "2": ms1, "3": ms2, "4": "TMC_UART_RX",
        "7": f"{axis}_STEP", "8": f"{axis}_DIR",
        "9": "GND", "10": "+3V3",
        "11": f"{axis}_M1B", "12": f"{axis}_M1A", "13": f"{axis}_M2A", "14": f"{axis}_M2B",
        "15": "GND", "16": "+24V",
    }, hide_ref=False)
    place_fp("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x04_P2.54mm_Vertical", jref, f"{axis}_MOT", ux + 2.0, 65.0, rot_deg=90,
             pin_nets={"1": f"{axis}_M1B", "2": f"{axis}_M1A", "3": f"{axis}_M2A", "4": f"{axis}_M2B"}, hide_ref=False)
    place_fp("Capacitor_SMD.pretty", "CP_Elec_6.3x7.7", cbulk, "100uF_35V", ux + 4.0, 33.2, rot_deg=0, pin_nets={"1": "+24V", "2": "GND"})
    place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", cvm, "100nF", ux + 11.8, 33.8, rot_deg=90, pin_nets={"1": "+24V", "2": "GND"})
    place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", cvio, "100nF", ux + 11.8, 30.0, rot_deg=0, pin_nets={"1": "+3V3", "2": "GND"})

# --- 5. Bowl-Feeder Bipolar H-Bridge Driver (DRV8870DDAR C86590 + 100uF/35V + 0.10R 1W + J2) ---
place_fp("TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J2", "COIL_OUT", 53.0, 6.8, rot_deg=0,
         pin_nets={"1": "COIL_OUT1", "2": "COIL_OUT2"}, hide_ref=True)
place_fp("Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U8", "DRV8870DDAR", 56.0, 19.5, rot_deg=0,
         pin_nets={"1": "GND", "2": "COIL_IN2", "3": "COIL_IN1", "4": "+3V3",
                   "5": "+24V", "6": "COIL_OUT1", "7": "COIL_ISEN", "8": "COIL_OUT2", "9": "GND"}, hide_ref=False)
place_fp("Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C25", "220uF_50V", 47.6, 34.6, rot_deg=0,
         pin_nets={"1": "+24V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_1206_3216Metric", "C26", "10uF_50V", 61.0, 15.5, rot_deg=0,
         pin_nets={"1": "+24V", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C21", "100nF", 59.5, 26.5, rot_deg=90,
         pin_nets={"1": "+24V", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_1206_3216Metric", "R13", "0.10R_1W", 66.2, 13.5, rot_deg=0,
         pin_nets={"1": "COIL_ISEN", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R11", "10k", 50.5, 23.0, rot_deg=90,
         pin_nets={"1": "COIL_IN1", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R12", "10k", 50.5, 17.5, rot_deg=90,
         pin_nets={"1": "COIL_IN2", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R14", "1k", 68.5, 11.5, rot_deg=0,
         pin_nets={"1": "COIL_IN1", "2": "COIL_LED_A"})
place_fp("LED_SMD.pretty", "LED_0603_1608Metric", "D9", "RED_COIL", 68.5, 8.5, rot_deg=0,
         pin_nets={"2": "COIL_LED_A", "1": "GND"})

# --- 6. 3x Endstops (J6, J7, J8) + 7-pin JST-XH Sensor Bus (J9) + I2C Pull-ups ---
for jref, sig, rref, cref, ux in [
    ("J6", "X_END", "R15", "C22", 77.0),
    ("J7", "Y_END", "R16", "C23", 86.0),
    ("J8", "WHEEL_HOME", "R17", "C24", 95.0),
]:
    place_fp("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x03_P2.54mm_Vertical", jref, sig, ux, 23.5, rot_deg=90,
             pin_nets={"1": "+3V3", "2": "GND", "3": sig}, hide_ref=True)
    place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", rref, "10k", ux + 1.0, 18.5, rot_deg=0, pin_nets={"1": "+3V3", "2": sig})
    place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", cref, "100nF", ux + 1.0, 15.5, rot_deg=0, pin_nets={"1": sig, "2": "GND"})

place_fp("Connector_JST.pretty", "JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical", "J9", "SENSOR_BUS", 76.5, 5.5, rot_deg=0,
         pin_nets={"1": "+5V", "2": "+3V3", "3": "GND", "4": "I2C_SDA", "5": "I2C_SCL", "6": "LED_EN", "7": "BEAD_GATE"}, hide_ref=False)
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R18", "4.7k", 80.0, 12.0, rot_deg=0, pin_nets={"1": "+3V3", "2": "I2C_SDA"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R19", "4.7k", 87.0, 12.0, rot_deg=0, pin_nets={"1": "+3V3", "2": "I2C_SCL"})
place_fp("Connector_JST.pretty", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "J10", "FEED_SENS", 103.6, 10.5, rot_deg=90,
         pin_nets={"1": "+3V3", "2": "GND", "3": "FEED_IR_EN", "4": "FEED_GATE"}, hide_ref=False)

# --- Full Espressif Antenna Keepout Zone (ALL layers, x=6.0..55.0, uy=63.0..70.0 => abs y=100.0..107.0) ---
ANT_KEEPOUT = [(OX + 7.3, OY, OX + 56.3, OY + 7.2, (0, 1))]

# Route all nets cleanly with GridRouter (step=0.25mm, clearance=0.16mm >= 0.15mm netclass!)
router = GridRouter(board, OX, OY, W, H, step=0.20, clearance=0.16, keepouts=ANT_KEEPOUT)
failed_gnd = router.connect_smd_gnd_vias()
failed_nets = router.route_all_nets(
    power_nets={"+24V", "+5V", "+3V3", "VBUS", "V24_RAW", "BUCK_5V", "BUCK3V3_SW",
                "COIL_OUT1", "COIL_OUT2", "COIL_ISEN", "BUCK_PH"},
    default_width=0.18, power_width=0.30,
    net_widths={
        "USB_DP_RAW": 0.13, "USB_DM_RAW": 0.13, "CC1": 0.13, "CC2": 0.13,
        "VBUS": 0.16,
        "COIL_OUT1": 0.28, "COIL_OUT2": 0.28, "COIL_ISEN": 0.28,
        "+24V": 0.16, "V24_RAW": 0.35, "BUCK_PH": 0.22, "ESP_BOOT": 0.13,
        "BUCK3V3_SW": 0.18, "BUCK3V3_FB": 0.18,
    },
    priority_nets=[
        "VBUS", "LED_5V_A", "LED_3V3_A", "USB_DP_RAW", "USB_DM_RAW", "CC1", "CC2",
        "STATUS_LED", "WHEEL_HOME", "Y_END", "X_END", "COIL_IN1", "COIL_IN2", "I2C_SDA", "I2C_SCL", "X_M1B",
        "FEED_GATE", "FEED_IR_DRV", "FEED_IR_EN", "+3V3",
        "BUCK_PH", "BUCK3V3_SW", "BUCK3V3_FB", "COIL_OUT1", "COIL_OUT2", "COIL_ISEN", "+24V", "BUCK_5V", "+5V",
    ]
)
print("Failed GND vias:", failed_gnd)
print("Failed signal/power routes:", failed_nets)

def add_track(x1, y1, x2, y2, net_name, width, layer=pcbnew.F_Cu):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(x1, y1))
    t.SetEnd(pt(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    t.SetNet(nets[net_name])
    board.Add(t)

def pad_xy(ref, num):
    fp = board.FindFootprintByReference(ref)
    for pad in fp.Pads():
        if pad.GetNumber() == str(num):
            return pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
    raise RuntimeError(f"pad {ref}.{num} missing")


# --- Solid GND copper pour on B.Cu WITH full Espressif antenna keepout notch ---
zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(nets["GND"])
zone.SetMinThickness(mm(0.2))
zone.SetThermalReliefGap(mm(0.3))
zone.SetThermalReliefSpokeWidth(mm(0.3))
zone.SetLocalClearance(mm(0.20))
outline = zone.Outline()
outline.NewOutline()
for px, py in [
    (OX + 0.5, OY + 0.5),
    (OX + 7.2, OY + 0.5),
    (OX + 7.2, OY + 7.5),
    (OX + 56.8, OY + 7.5),
    (OX + 56.8, OY + 0.5),
    (OX + W - 0.5, OY + 0.5),
    (OX + W - 0.5, OY + H - 0.5),
    (OX + 0.5, OY + H - 0.5),
]:
    outline.Append(mm(px), mm(py))
board.Add(zone)


def add_silk(text, ux, uy, size=1.1, layer=pcbnew.B_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(bpt(ux, uy))
    t.SetLayer(layer)
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.18))
    board.Add(t)

add_silk("HAMA BEAD SORTER v2 - MAIN CONTROLLER", 54.0, 3.0, size=1.1, layer=pcbnew.B_SilkS)
add_silk("ESP32-S3 + TLV62569 + LM66200 + DRV8870", 54.0, 1.4, size=0.9, layer=pcbnew.B_SilkS)
add_silk("ANTENNA KEEPOUT", 32.0, 67.5, size=0.9, layer=pcbnew.B_SilkS)

def add_fcu_zone(net_name, pts, priority, clearance=0.20):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.F_Cu)
    zone.SetNet(nets[net_name])
    zone.SetAssignedPriority(priority)
    zone.SetMinThickness(mm(0.20))
    zone.SetThermalReliefGap(mm(0.25))
    zone.SetThermalReliefSpokeWidth(mm(0.30))
    zone.SetLocalClearance(mm(clearance))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for px, py in pts:
        outline.Append(mm(px), mm(py))
    board.Add(zone)

# Power copper on F.Cu: +24V / coil nets via pour (>=1.2 mm equivalent), 5V/3V3/VBUS pours (>=0.5 mm).
ENABLE_POWER_POURS = True
if ENABLE_POWER_POURS:
    add_fcu_zone("+24V", [
    (OX + 8.0, OY + 32.0), (OX + 50.0, OY + 32.0),
    (OX + 50.0, OY + 64.0), (OX + 8.0, OY + 64.0),
    ], priority=2, clearance=0.18)
    add_fcu_zone("+24V", [
    (OX + 54.0, OY + 38.0), (OX + 78.0, OY + 38.0),
    (OX + 78.0, OY + 56.0), (OX + 54.0, OY + 56.0),
    ], priority=2, clearance=0.18)
    add_fcu_zone("+24V", [
    (OX + 55.0, OY + 10.0), (OX + 105.0, OY + 10.0),
    (OX + 105.0, OY + 37.5), (OX + 55.0, OY + 37.5),
    ], priority=1, clearance=0.18)
    add_fcu_zone("V24_RAW", [
    (OX + 6.5, OY + 50.0), (OX + 18.0, OY + 50.0),
    (OX + 18.0, OY + 64.0), (OX + 6.5, OY + 64.0),
    ], priority=3, clearance=0.18)
    add_fcu_zone("COIL_OUT1", [
    (OX + 50.5, OY + 50.0), (OX + 56.2, OY + 50.0),
    (OX + 56.2, OY + 65.5), (OX + 50.5, OY + 65.5),
    ], priority=4, clearance=0.18)
    add_fcu_zone("COIL_OUT2", [
    (OX + 56.6, OY + 50.0), (OX + 62.5, OY + 50.0),
    (OX + 62.5, OY + 65.5), (OX + 56.6, OY + 65.5),
    ], priority=4, clearance=0.18)
    add_fcu_zone("COIL_ISEN", [
    (OX + 58.0, OY + 54.5), (OX + 67.0, OY + 54.5),
    (OX + 67.0, OY + 59.0), (OX + 58.0, OY + 59.0),
    ], priority=5, clearance=0.18)
    add_fcu_zone("BUCK_5V", [
    (OX + 34.0, OY + 50.0), (OX + 49.0, OY + 50.0),
    (OX + 49.0, OY + 65.0), (OX + 34.0, OY + 65.0),
    ], priority=3, clearance=0.18)
    add_fcu_zone("+5V", [
    (OX + 16.0, OY + 30.0), (OX + 36.0, OY + 30.0),
    (OX + 36.0, OY + 40.0), (OX + 16.0, OY + 40.0),
    ], priority=2, clearance=0.18)
    add_fcu_zone("+3V3", [
    (OX + 34.0, OY + 30.0), (OX + 46.0, OY + 30.0),
    (OX + 46.0, OY + 40.0), (OX + 34.0, OY + 40.0),
    ], priority=2, clearance=0.18)
    add_fcu_zone("VBUS", [
    (OX + 5.0, OY + 30.0), (OX + 22.0, OY + 30.0),
    (OX + 22.0, OY + 40.0), (OX + 5.0, OY + 40.0),
    ], priority=3, clearance=0.18)
    add_fcu_zone("BUCK3V3_SW", [
    (OX + 31.5, OY + 33.0), (OX + 37.0, OY + 33.0),
    (OX + 37.0, OY + 37.2), (OX + 31.5, OY + 37.2),
    ], priority=5, clearance=0.16)

def add_thermal_vias(ref, offsets):
    fp = board.FindFootprintByReference(ref)
    cx, cy = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
    placed = 0
    for dx, dy in offsets:
        vx, vy = cx + dx, cy + dy
        blocked = False
        for t in board.GetTracks():
            if t.GetClass() != "PCB_TRACK" or t.GetLayer() != pcbnew.B_Cu:
                continue
            if t.GetNetname() in ("", "GND"):
                continue
            x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            # distance from via center to segment
            dxs, dys = x2 - x1, y2 - y1
            l2 = dxs * dxs + dys * dys
            if l2 < 1e-9:
                dist = ((vx - x1) ** 2 + (vy - y1) ** 2) ** 0.5
            else:
                u = max(0.0, min(1.0, ((vx - x1) * dxs + (vy - y1) * dys) / l2))
                dist = ((vx - (x1 + u * dxs)) ** 2 + (vy - (y1 + u * dys)) ** 2) ** 0.5
            if dist < 0.55:
                blocked = True
                break
        if blocked:
            continue
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(vx, vy))
        v.SetWidth(pcbnew.F_Cu, mm(0.55))
        v.SetDrill(mm(0.30))
        v.SetNet(nets["GND"])
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        board.Add(v)
        placed += 1
        if placed >= 4:
            break
    print(f"Thermal vias on {ref}: {placed}")

# 4x Ø0.30 mm thermal vias in the exposed pads of U3 (TPS5430) and U8 (DRV8870)
THERMAL = [(-0.45, -0.65), (0.45, -0.65), (-0.45, 0.65), (0.45, 0.65),
           (-0.45, 0.0), (0.45, 0.0), (0.0, -0.85), (0.0, 0.85),
           (-0.70, -0.40), (0.70, -0.40), (-0.70, 0.40), (0.70, 0.40)]
add_thermal_vias("U3", THERMAL)
add_thermal_vias("U8", THERMAL)

def uxy(ux, uy):
    return OX + ux, OY + H - uy

def add_user_track(ux1, uy1, ux2, uy2, net_name, width, layer=pcbnew.F_Cu):
    x1, y1 = uxy(ux1, uy1)
    x2, y2 = uxy(ux2, uy2)
    add_track(x1, y1, x2, y2, net_name, width, layer)

def add_user_via(ux, uy, net_name):
    x, y = uxy(ux, uy)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(pcbnew.F_Cu, mm(0.55))
    v.SetDrill(mm(0.30))
    v.SetNet(nets[net_name])
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

# Nudge U8 thermal vias off the B.Cu +3V3 spine.
u8 = board.FindFootprintByReference("U8")
u8x = pcbnew.ToMM(u8.GetPosition().x)
for tr in board.GetTracks():
    if tr.GetClass() == "PCB_VIA" and tr.GetNetname() == "GND":
        vx = pcbnew.ToMM(tr.GetPosition().x)
        if abs(vx - (u8x + 0.45)) < 0.08:
            tr.SetPosition(pcbnew.VECTOR2I(tr.GetPosition().x - mm(0.20), tr.GetPosition().y))

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

pcbnew.SaveBoard(str(PCB_PATH), board)
print("Saved hama_main_controller.kicad_pcb OK")

# GridRouter can miss a few fine-pitch pads (LM66200 / SOT-23-5 / TPS5430 FB).
# Stitch those leftovers with a clearance-aware local router, then refill zones.
import runpy
runpy.run_path(str(ROOT / "stitch_nets.py"), run_name="__main__")
