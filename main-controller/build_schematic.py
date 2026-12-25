#!/usr/bin/env python3
"""Generate KiCad 9 schematic + project for Hama Sorter v1 Main Controller Carrier-PCB."""
import json, math, pathlib, re, uuid

ROOT = pathlib.Path(__file__).resolve().parent
SYS_SYM = pathlib.Path("/usr/share/kicad/symbols")

def uid():
    return str(uuid.uuid4())

def extract_symbol(lib_path, sym_name):
    txt = pathlib.Path(lib_path).read_text()
    m = re.search(rf'\n\t\(symbol "{re.escape(sym_name)}"', txt)
    if not m:
        raise RuntimeError(f"Symbol {sym_name} not found in {lib_path}")
    start = m.start() + 2
    depth = 0
    for i in range(start, len(txt)):
        if txt[i] == '(': depth += 1
        elif txt[i] == ')':
            depth -= 1
            if depth == 0:
                return txt[start:i+1]
    raise RuntimeError(f"Unclosed symbol {sym_name}")

def flatten_symbol(lib_path, lib_prefix, sym_name):
    block = extract_symbol(lib_path, sym_name)
    ext = re.search(r'\(extends "([^"]+)"\)', block)
    if not ext:
        return block.replace(f'(symbol "{sym_name}"', f'(symbol "{lib_prefix}:{sym_name}"', 1)
    parent_name = ext.group(1)
    parent = extract_symbol(lib_path, parent_name)
    child_props = {}
    idx = 0
    while True:
        m = re.search(r'\(property "([^"]+)"', block[idx:])
        if not m: break
        s = idx + m.start()
        depth = 0
        for i in range(s, len(block)):
            if block[i] == '(': depth += 1
            elif block[i] == ')':
                depth -= 1
                if depth == 0:
                    child_props[m.group(1)] = block[s:i+1]
                    idx = i + 1
                    break
    out = parent.replace(f'(symbol "{parent_name}"', f'(symbol "{lib_prefix}:{sym_name}"', 1)
    out = out.replace(f'(symbol "{parent_name}_', f'(symbol "{sym_name}_')
    for k, full_prop in child_props.items():
        m = re.search(rf'\(property "{re.escape(k)}"', out)
        if m:
            s = m.start()
            depth = 0
            for i in range(s, len(out)):
                if out[i] == '(': depth += 1
                elif out[i] == ')':
                    depth -= 1
                    if depth == 0:
                        out = out[:s] + full_prop + out[i+1:]
                        break
    return out

def parse_pins(sym_block):
    pins = {}
    for m in re.finditer(
        r'\(pin \S+ \S+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s+\(length [-\d.]+\)[\s\S]*?\(name "([^"]*)"[\s\S]*?\(number "([^"]*)"',
        sym_block,
    ):
        px, py, pang, pname, pnum = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4), m.group(5)
        pins[pnum] = (px, py, pang, pname)
    return pins

LIB_SPECS = [
    (SYS_SYM / "RF_Module.kicad_sym", "RF_Module", "ESP32-S3-WROOM-1"),
    (SYS_SYM / "Connector.kicad_sym", "Connector", "USB_C_Receptacle_USB2.0_16P"),
    (SYS_SYM / "Connector.kicad_sym", "Connector", "TestPoint"),
    (SYS_SYM / "Power_Protection.kicad_sym", "Power_Protection", "USBLC6-2SC6"),
    (SYS_SYM / "Regulator_Switching.kicad_sym", "Regulator_Switching", "TLV62569DBV"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "LM66200DRLR"),
    (SYS_SYM / "Device.kicad_sym", "Device", "R"),
    (SYS_SYM / "Device.kicad_sym", "Device", "C"),
    (SYS_SYM / "Device.kicad_sym", "Device", "C_Polarized"),
    (SYS_SYM / "Device.kicad_sym", "Device", "L"),
    (SYS_SYM / "Device.kicad_sym", "Device", "D_Schottky"),
    (SYS_SYM / "Device.kicad_sym", "Device", "D_Zener"),
    (SYS_SYM / "Device.kicad_sym", "Device", "D_TVS"),
    (SYS_SYM / "Device.kicad_sym", "Device", "LED"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "Q_NMOS_GDS"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "Q_PMOS_GDS"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "DRV8870DDAR"),
    (SYS_SYM / "Switch.kicad_sym", "Switch", "SW_Push"),
    (SYS_SYM / "Connector_Generic.kicad_sym", "Connector_Generic", "Conn_01x02"),
    (SYS_SYM / "Connector_Generic.kicad_sym", "Connector_Generic", "Conn_01x03"),
    (SYS_SYM / "Connector_Generic.kicad_sym", "Connector_Generic", "Conn_01x04"),
    (SYS_SYM / "Connector_Generic.kicad_sym", "Connector_Generic", "Conn_01x07"),
    (SYS_SYM / "Mechanical.kicad_sym", "Mechanical", "MountingHole"),
    (SYS_SYM / "power.kicad_sym", "power", "GND"),
    (SYS_SYM / "power.kicad_sym", "power", "+24V"),
    (SYS_SYM / "power.kicad_sym", "power", "+5V"),
    (SYS_SYM / "power.kicad_sym", "power", "+3V3"),
    (SYS_SYM / "power.kicad_sym", "power", "VBUS"),
    (SYS_SYM / "power.kicad_sym", "power", "PWR_FLAG"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "TMC2209_StepStick"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "TPS5430DDAR"),
    (ROOT / "hama_main_controller.kicad_sym", "hama_main", "SN74AHCT1G125"),
]

lib_blocks, lib_pins = {}, {}
for fpath, prefix, sname in LIB_SPECS:
    blk = flatten_symbol(fpath, prefix, sname)
    key = f"{prefix}:{sname}"
    lib_blocks[key] = blk
    lib_pins[key] = parse_pins(blk)

def pin_sheet_pos(lib_id, sx, sy, rot_deg, pin_num):
    px, py, _, _ = lib_pins[lib_id][str(pin_num)]
    rad = math.radians(rot_deg)
    rx = px * math.cos(rad) - py * math.sin(rad)
    ry = px * math.sin(rad) + py * math.cos(rad)
    return (round(sx + rx, 4), round(sy - ry, 4))

ROOT_UUID = uid()
elems = []
pwr_counter = [1]

def add_sym(lib_id, ref, val, fp, sx, sy, rot=0, lcsc="", hide_fp=True):
    su = uid()
    pins = lib_pins[lib_id]
    pin_lines = "\n".join(f'    (pin "{p}" (uuid "{uid()}"))' for p in pins)
    extra_prop = ""
    if lcsc:
        extra_prop = f'\n    (property "LCSC" "{lcsc}" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
    is_pwr = lib_id.startswith("power:")
    in_bom = "no" if is_pwr or lib_id == "Mechanical:MountingHole" else "yes"
    on_board = "no" if is_pwr else "yes"
    ref_hide = " (hide yes)" if is_pwr else ""
    fp_hide = " (hide yes)" if hide_fp else ""
    val_y = sy + 2.54 if not is_pwr else sy - 2.54
    ref_y = sy - 2.54 if not is_pwr else sy + 2.54
    elems.append(f"""  (symbol
    (lib_id "{lib_id}")
    (at {sx} {sy} {rot})
    (unit 1)
    (exclude_from_sim no)
    (in_bom {in_bom})
    (on_board {on_board})
    (dnp no)
    (uuid "{su}")
    (property "Reference" "{ref}" (at {sx} {ref_y} 0) (effects (font (size 1.27 1.27)){ref_hide}))
    (property "Value" "{val}" (at {sx} {val_y} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)){fp_hide}))
    (property "Datasheet" "~" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)) (hide yes))){extra_prop}
{pin_lines}
    (instances
      (project "hama_main_controller"
        (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))
      )
    )
  )""")
    return (lib_id, sx, sy, rot)

def add_wire(x1, y1, x2, y2):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    elems.append(f'  (wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

def add_label(name, x, y, rot=0):
    elems.append(f'  (global_label "{name}" (shape passive) (at {x} {y} {rot}) (effects (font (size 1.27 1.27))) (uuid "{uid()}"))')

def add_nc(x, y):
    elems.append(f'  (no_connect (at {x} {y}) (uuid "{uid()}"))')

def add_pwr(net, x, y, rot=0):
    idx = pwr_counter[0]; pwr_counter[0] += 1
    add_sym(f"power:{net}", f"#PWR{idx:03d}", net, "", x, y, rot=rot)

def add_pwr_flag(x, y):
    idx = pwr_counter[0]; pwr_counter[0] += 1
    add_sym("power:PWR_FLAG", f"#FLG{idx:03d}", "PWR_FLAG", "", x, y, rot=0)

PWR_NETS = {"GND", "+24V", "+5V", "+3V3", "VBUS"}

def connect_pin(sym_handle, pin_num, target, stub=3.81):
    lib_id, sx, sy, rot = sym_handle
    px, py, pang, _ = lib_pins[lib_id][str(pin_num)]
    x, y = pin_sheet_pos(lib_id, sx, sy, rot, pin_num)
    if target == "NC":
        add_nc(x, y)
        return
    # Pin points INTO symbol along (pang + rot); exit AWAY from symbol along (pang + rot + 180)
    ang = int(round((pang + rot + 180) % 360))
    if ang == 0:
        ex, ey, lrot = round(x + stub, 4), y, 0
    elif ang == 180:
        ex, ey, lrot = round(x - stub, 4), y, 180
    elif ang == 90:
        ex, ey, lrot = x, round(y - stub, 4), 90
    else:
        ex, ey, lrot = x, round(y + stub, 4), 270
    add_wire(x, y, ex, ey)
    if target in PWR_NETS:
        add_pwr(target, ex, ey, rot=0)
    else:
        add_label(target, ex, ey, rot=lrot)

# Power flags on externally supplied / passive-output rails
for i, net in enumerate(["GND", "+24V", "+3V3", "VBUS"]):
    px, py = 20.32, 20.32 + i * 10.16
    add_pwr(net, px, py)
    add_pwr_flag(px, py)
# BUCK_5V is a generated rail without a dedicated power symbol; flag it via label.
add_pwr_flag(20.32, 71.12)
add_wire(20.32, 71.12, 27.94, 71.12)
add_label("BUCK_5V", 27.94, 71.12, rot=0)

# === 1. 24V Input + Reverse-Polarity P-MOSFET (AOD4185) + TVS (SMBJ28A) ===
j1 = add_sym("Connector_Generic:Conn_01x02", "J1", "24V_IN",
             "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 43.18, 30.48, lcsc="THT")
connect_pin(j1, "1", "V24_RAW", stub=5.08)
connect_pin(j1, "2", "GND", stub=5.08)

q_rpp = add_sym("hama_main:Q_PMOS_GDS", "Q1", "AOD4185", "Package_TO_SOT_SMD:TO-252-2", 73.66, 30.48, lcsc="C400894")
connect_pin(q_rpp, "1", "RPP_G", stub=3.81)
connect_pin(q_rpp, "2", "V24_RAW", stub=3.81)
connect_pin(q_rpp, "3", "+24V", stub=3.81)

d_z1 = add_sym("Device:D_Zener", "D1", "BZT52C12", "Diode_SMD:D_SOD-123", 96.52, 25.4, lcsc="C12747")
connect_pin(d_z1, "1", "+24V", stub=2.54)
connect_pin(d_z1, "2", "RPP_G", stub=2.54)

r_rpp = add_sym("Device:R", "R1", "100k", "Resistor_SMD:R_0603_1608Metric", 96.52, 43.18, lcsc="C25803")
connect_pin(r_rpp, "1", "RPP_G", stub=2.54)
connect_pin(r_rpp, "2", "GND", stub=2.54)

d_tvs = add_sym("Device:D_TVS", "D2", "SMBJ28A", "Diode_SMD:D_SMB", 116.84, 30.48, rot=90, lcsc="C113997")
connect_pin(d_tvs, "1", "+24V", stub=2.54)
connect_pin(d_tvs, "2", "GND", stub=2.54)

# === 2. 24V -> 5V Buck Converter (TPS5430DDAR, Basic C9864) ===
u3 = add_sym("hama_main:TPS5430DDAR", "U3", "TPS5430DDAR",
             "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", 160.02, 33.02, lcsc="C9864")
connect_pin(u3, "1", "BUCK_BOOT", stub=5.08)
connect_pin(u3, "2", "NC")
connect_pin(u3, "3", "NC")
connect_pin(u3, "4", "BUCK_FB", stub=5.08)
connect_pin(u3, "5", "NC")  # Internally pulled up (enabled)
connect_pin(u3, "6", "GND", stub=5.08)
connect_pin(u3, "7", "+24V", stub=5.08)
connect_pin(u3, "8", "BUCK_PH", stub=5.08)
connect_pin(u3, "9", "GND", stub=5.08)

for ref, val, fp, lcsc, x, net in [
    ("C1", "100uF_35V", "Capacitor_SMD:CP_Elec_6.3x7.7", "C970686", 132.08, "+24V"),
    ("C2", "10uF_50V", "Capacitor_SMD:C_1206_3216Metric", "C13585", 142.24, "+24V"),
    ("C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 152.4, "+24V"),
]:
    sym_t = "Device:C_Polarized" if "100uF" in val else "Device:C"
    c = add_sym(sym_t, ref, val, fp, x, 63.5, lcsc=lcsc)
    connect_pin(c, "1", net, stub=2.54)
    connect_pin(c, "2", "GND", stub=2.54)

c_boot = add_sym("Device:C", "C4", "10nF", "Capacitor_SMD:C_0603_1608Metric", 165.1, 63.5, lcsc="C57112")
connect_pin(c_boot, "1", "BUCK_BOOT", stub=2.54)
connect_pin(c_boot, "2", "BUCK_PH", stub=2.54)

d_buck = add_sym("Device:D_Schottky", "D3", "SS54", "Diode_SMD:D_SMA", 182.88, 63.5, rot=90, lcsc="C22452")
connect_pin(d_buck, "1", "BUCK_PH", stub=2.54)
connect_pin(d_buck, "2", "GND", stub=2.54)

l1 = add_sym("Device:L", "L1", "15uH_4A", "Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm", 198.12, 33.02, rot=90, lcsc="C305194")
connect_pin(l1, "1", "BUCK_PH", stub=3.81)
connect_pin(l1, "2", "BUCK_5V", stub=3.81)

r_fb1 = add_sym("Device:R", "R2", "30.9k", "Resistor_SMD:R_0603_1608Metric", 215.9, 30.48, lcsc="C23022")
connect_pin(r_fb1, "1", "BUCK_5V", stub=2.54)
connect_pin(r_fb1, "2", "BUCK_FB", stub=2.54)

r_fb2 = add_sym("Device:R", "R3", "10k", "Resistor_SMD:R_0603_1608Metric", 215.9, 48.26, lcsc="C25804")
connect_pin(r_fb2, "1", "BUCK_FB", stub=2.54)
connect_pin(r_fb2, "2", "GND", stub=2.54)

c_out1 = add_sym("Device:C_Polarized", "C5", "100uF_35V", "Capacitor_SMD:CP_Elec_6.3x7.7", 231.14, 33.02, lcsc="C970686")
connect_pin(c_out1, "1", "BUCK_5V", stub=2.54)
connect_pin(c_out1, "2", "GND", stub=2.54)

c_out2 = add_sym("Device:C", "C6", "22uF", "Capacitor_SMD:C_0805_2012Metric", 243.84, 33.02, lcsc="C45783")
connect_pin(c_out2, "1", "BUCK_5V", stub=2.54)
connect_pin(c_out2, "2", "GND", stub=2.54)

# === 3. 5V -> 3.3V synchronous buck (TLV62569DBVR C141836) + Power LEDs ===
# Datasheet VFB = 0.6 V; VOUT = 0.6 * (1 + 100k/22k) = 3.327 V. L=2.2 uH, CIN=10 uF, COUT=22 uF.
u7 = add_sym("Regulator_Switching:TLV62569DBV", "U7", "TLV62569DBVR",
             "Package_TO_SOT_SMD:SOT-23-5", 279.4, 33.02, lcsc="C141836")
connect_pin(u7, "1", "+5V", stub=3.81)   # EN tied to VIN
connect_pin(u7, "2", "GND", stub=3.81)
connect_pin(u7, "3", "BUCK3V3_SW", stub=3.81)
connect_pin(u7, "4", "+5V", stub=3.81)
connect_pin(u7, "5", "BUCK3V3_FB", stub=3.81)

c_ldo1 = add_sym("Device:C", "C7", "10uF", "Capacitor_SMD:C_0805_2012Metric", 261.62, 55.88, lcsc="C15850")
connect_pin(c_ldo1, "1", "+5V", stub=2.54)
connect_pin(c_ldo1, "2", "GND", stub=2.54)

l2 = add_sym("Device:L", "L2", "2.2uH", "Inductor_SMD:L_Changjiang_FNR4020S", 304.8, 33.02, rot=0, lcsc="C167825")
connect_pin(l2, "1", "BUCK3V3_SW", stub=3.81)
connect_pin(l2, "2", "+3V3", stub=3.81)

c_ldo2 = add_sym("Device:C", "C8", "22uF", "Capacitor_SMD:C_0805_2012Metric", 320.04, 55.88, lcsc="C45783")
connect_pin(c_ldo2, "1", "+3V3", stub=2.54)
connect_pin(c_ldo2, "2", "GND", stub=2.54)

r_fb3v3_top = add_sym("Device:R", "R22", "100k", "Resistor_SMD:R_0603_1608Metric", 327.66, 25.4, lcsc="C25803")
connect_pin(r_fb3v3_top, "1", "+3V3", stub=2.54)
connect_pin(r_fb3v3_top, "2", "BUCK3V3_FB", stub=2.54)

r_fb3v3_bot = add_sym("Device:R", "R23", "22k", "Resistor_SMD:R_0603_1608Metric", 327.66, 43.18, lcsc="C31850")
connect_pin(r_fb3v3_bot, "1", "BUCK3V3_FB", stub=2.54)
connect_pin(r_fb3v3_bot, "2", "GND", stub=2.54)

# Power indicator LEDs (5V Green, 3.3V Red)
r_5v = add_sym("Device:R", "R4", "1k", "Resistor_SMD:R_0603_1608Metric", 347.98, 25.4, lcsc="C21190")
connect_pin(r_5v, "1", "+5V", stub=2.54)
connect_pin(r_5v, "2", "LED_5V_A", stub=2.54)
d_5v = add_sym("Device:LED", "D4", "WHITE_5V", "LED_SMD:LED_0603_1608Metric", 347.98, 43.18, rot=270, lcsc="C2290")
connect_pin(d_5v, "2", "LED_5V_A", stub=2.54)
connect_pin(d_5v, "1", "GND", stub=2.54)

r_3v3 = add_sym("Device:R", "R5", "1k", "Resistor_SMD:R_0603_1608Metric", 363.22, 25.4, lcsc="C21190")
connect_pin(r_3v3, "1", "+3V3", stub=2.54)
connect_pin(r_3v3, "2", "LED_3V3_A", stub=2.54)
d_3v3 = add_sym("Device:LED", "D5", "RED_3V3", "LED_SMD:LED_0603_1608Metric", 363.22, 43.18, rot=270, lcsc="C2286")
connect_pin(d_3v3, "2", "LED_3V3_A", stub=2.54)
connect_pin(d_3v3, "1", "GND", stub=2.54)

# === 4. USB-C Receptacle + CC Resistors + USBLC6 ESD + LM66200 dual ideal diode ===
j_usb = add_sym("Connector:USB_C_Receptacle_USB2.0_16P", "J_USB", "USB4105-GF-A",
                "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", 43.18, 106.68, lcsc="C3020560")
for p in ("A1", "A12", "B1", "B12", "S1"): connect_pin(j_usb, p, "GND", stub=3.81)
for p in ("A4", "A9", "B4", "B9"): connect_pin(j_usb, p, "VBUS", stub=3.81)
connect_pin(j_usb, "A5", "CC1", stub=5.08)
connect_pin(j_usb, "B5", "CC2", stub=5.08)
connect_pin(j_usb, "A6", "USB_DP_RAW", stub=5.08)
connect_pin(j_usb, "B6", "USB_DP_RAW", stub=5.08)
connect_pin(j_usb, "A7", "USB_DM_RAW", stub=5.08)
connect_pin(j_usb, "B7", "USB_DM_RAW", stub=5.08)
connect_pin(j_usb, "A8", "NC")
connect_pin(j_usb, "B8", "NC")

r_cc1 = add_sym("Device:R", "R6", "5.1k", "Resistor_SMD:R_0603_1608Metric", 25.4, 152.4, lcsc="C23186")
connect_pin(r_cc1, "1", "CC1", stub=2.54)
connect_pin(r_cc1, "2", "GND", stub=2.54)

r_cc2 = add_sym("Device:R", "R7", "5.1k", "Resistor_SMD:R_0603_1608Metric", 40.64, 152.4, lcsc="C23186")
connect_pin(r_cc2, "1", "CC2", stub=2.54)
connect_pin(r_cc2, "2", "GND", stub=2.54)

u2 = add_sym("Power_Protection:USBLC6-2SC6", "U2", "USBLC6-2SC6",
             "Package_TO_SOT_SMD:SOT-23-6", 81.28, 106.68, lcsc="C7519")
connect_pin(u2, "1", "USB_DP_RAW", stub=3.81)
connect_pin(u2, "6", "USB_DP", stub=3.81)
connect_pin(u2, "3", "USB_DM_RAW", stub=3.81)
connect_pin(u2, "4", "USB_DM", stub=3.81)
connect_pin(u2, "2", "GND", stub=3.81)
connect_pin(u2, "5", "VBUS", stub=3.81)

# D6 is now the LM66200 dual ideal diode (VIN1=VBUS, VIN2=BUCK_5V, VOUT=+5V).
# Reverse-current blocking keeps USB-only operation from backfeeding +24V through TPS5430.
u_or = add_sym("hama_main:LM66200DRLR", "D6", "LM66200DRLR",
               "Package_TO_SOT_SMD:SOT-583-8", 81.28, 142.24, lcsc="C3235556")
connect_pin(u_or, "3", "VBUS", stub=3.81)
connect_pin(u_or, "6", "BUCK_5V", stub=3.81)
connect_pin(u_or, "2", "+5V", stub=3.81)
connect_pin(u_or, "7", "+5V", stub=3.81)
connect_pin(u_or, "1", "GND", stub=3.81)
connect_pin(u_or, "5", "GND", stub=3.81)
connect_pin(u_or, "4", "GND", stub=3.81)  # ~ON active-low: tied low = always enabled
connect_pin(u_or, "8", "NC")

# === 5. ESP32-S3-WROOM-1-N16R8 (C2913202) + BOOT/EN + Decoupling ===
u1 = add_sym("RF_Module:ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R8",
             "RF_Module:ESP32-S3-WROOM-1", 160.02, 134.62, lcsc="C2913202")
esp_pins = {
    "1": "GND", "2": "+3V3", "3": "ESP_EN",
    "4": "X_STEP", "5": "X_DIR", "6": "X_EN",
    "7": "Y_STEP", "8": "Y_DIR", "9": "Y_EN",
    "10": "FEED_STEP", "11": "FEED_DIR", "12": "FEED_EN",
    "13": "USB_DM", "14": "USB_DP",
    "15": "NC", "16": "NC",  # IO3, IO46 strapping
    "17": "I2C_SDA", "18": "I2C_SCL", "19": "LED_EN", "20": "BEAD_GATE",
    "21": "COIL_IN1", "22": "X_END", "23": "Y_END", "24": "WHEEL_HOME",
    "25": "STATUS_LED", "26": "NC",  # IO45 strapping
    "27": "ESP_BOOT",
    "28": "NC", "29": "NC", "30": "NC",  # IO35-37 Octal PSRAM!
    "31": "TMC_UART_TX", "32": "TMC_UART_RX",
    "33": "COIL_IN2", "34": "NC", "35": "NC", "36": "UART0_RX", "37": "UART0_TX",
    "38": "FEED_IR_DRV", "39": "FEED_GATE",
    "40": "GND", "41": "GND",
}
for pnum, net in esp_pins.items():
    connect_pin(u1, pnum, net, stub=5.08)

r_en = add_sym("Device:R", "R8", "10k", "Resistor_SMD:R_0603_1608Metric", 114.3, 175.26, lcsc="C25804")
connect_pin(r_en, "1", "+3V3", stub=2.54)
connect_pin(r_en, "2", "ESP_EN", stub=2.54)

c_en = add_sym("Device:C", "C9", "1uF", "Capacitor_SMD:C_0603_1608Metric", 127.0, 175.26, lcsc="C15849")
connect_pin(c_en, "1", "ESP_EN", stub=2.54)
connect_pin(c_en, "2", "GND", stub=2.54)

sw_en = add_sym("Switch:SW_Push", "SW1", "EN", "Button_Switch_SMD:SW_Push_1P1T_NO_Vertical_Wuerth_434133025816", 114.3, 198.12, lcsc="C2681476")
connect_pin(sw_en, "1", "ESP_EN", stub=2.54)
connect_pin(sw_en, "2", "GND", stub=2.54)

sw_boot = add_sym("Switch:SW_Push", "SW2", "BOOT", "Button_Switch_SMD:SW_Push_1P1T_NO_Vertical_Wuerth_434133025816", 139.7, 198.12, lcsc="C2681476")
connect_pin(sw_boot, "1", "ESP_BOOT", stub=2.54)
connect_pin(sw_boot, "2", "GND", stub=2.54)

c_esp1 = add_sym("Device:C", "C10", "10uF", "Capacitor_SMD:C_0805_2012Metric", 157.48, 198.12, lcsc="C15850")
connect_pin(c_esp1, "1", "+3V3", stub=2.54)
connect_pin(c_esp1, "2", "GND", stub=2.54)

c_esp2 = add_sym("Device:C", "C11", "100nF", "Capacitor_SMD:C_0603_1608Metric", 170.18, 198.12, lcsc="C14663")
connect_pin(c_esp2, "1", "+3V3", stub=2.54)
connect_pin(c_esp2, "2", "GND", stub=2.54)

r_stat = add_sym("Device:R", "R9", "1k", "Resistor_SMD:R_0603_1608Metric", 187.96, 185.42, lcsc="C21190")
connect_pin(r_stat, "1", "STATUS_LED", stub=2.54)
connect_pin(r_stat, "2", "STAT_LED_A", stub=2.54)
d_stat = add_sym("Device:LED", "D7", "RED_STAT", "LED_SMD:LED_0603_1608Metric", 187.96, 203.2, rot=270, lcsc="C2286")
connect_pin(d_stat, "2", "STAT_LED_A", stub=2.54)
connect_pin(d_stat, "1", "GND", stub=2.54)

# === 6. 3x TMC2209 StepStick Sockets (X=addr00, Y=addr01, FEED=addr10) + Motor Headers ===
r_uart = add_sym("Device:R", "R10", "1k", "Resistor_SMD:R_0603_1608Metric", 215.9, 101.6, lcsc="C21190")
connect_pin(r_uart, "1", "TMC_UART_TX", stub=2.54)
connect_pin(r_uart, "2", "TMC_UART_RX", stub=2.54)  # Shared single-wire PDN_UART bus!

tmc_cfgs = [
    ("U4", "TMC2209_X", "X", "GND", "GND", "J3", "C12", "C13", "C14", 248.92),
    ("U5", "TMC2209_Y", "Y", "+3V3", "GND", "J4", "C15", "C16", "C17", 304.8),
    ("U6", "TMC2209_FEED", "FEED", "GND", "+3V3", "J5", "C18", "C19", "C20", 360.68),
]
for uref, uval, axis, ms1, ms2, jref, cbulk, cvm, cvio, sx in tmc_cfgs:
    u = add_sym("hama_main:TMC2209_StepStick", uref, uval, "Module:Pololu_Breakout-16_15.2x20.3mm", sx, 119.38, lcsc="THT")
    connect_pin(u, "1", f"{axis}_EN", stub=3.81)
    connect_pin(u, "2", ms1, stub=3.81)
    connect_pin(u, "3", ms2, stub=3.81)
    connect_pin(u, "4", "TMC_UART_RX", stub=3.81)
    connect_pin(u, "5", "NC")
    connect_pin(u, "6", "NC")
    connect_pin(u, "7", f"{axis}_STEP", stub=3.81)
    connect_pin(u, "8", f"{axis}_DIR", stub=3.81)
    connect_pin(u, "9", "GND", stub=3.81)
    connect_pin(u, "10", "+3V3", stub=3.81)
    connect_pin(u, "11", f"{axis}_M1B", stub=3.81)
    connect_pin(u, "12", f"{axis}_M1A", stub=3.81)
    connect_pin(u, "13", f"{axis}_M2A", stub=3.81)
    connect_pin(u, "14", f"{axis}_M2B", stub=3.81)
    connect_pin(u, "15", "GND", stub=3.81)
    connect_pin(u, "16", "+24V", stub=3.81)

    jm = add_sym("Connector_Generic:Conn_01x04", jref, f"{axis}_MOTOR",
                 "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", sx, 154.94, lcsc="THT")
    connect_pin(jm, "1", f"{axis}_M1B", stub=3.81)
    connect_pin(jm, "2", f"{axis}_M1A", stub=3.81)
    connect_pin(jm, "3", f"{axis}_M2A", stub=3.81)
    connect_pin(jm, "4", f"{axis}_M2B", stub=3.81)

    cb = add_sym("Device:C_Polarized", cbulk, "100uF_35V", "Capacitor_SMD:CP_Elec_6.3x7.7", sx - 12.7, 180.34, lcsc="C970686")
    connect_pin(cb, "1", "+24V", stub=2.54)
    connect_pin(cb, "2", "GND", stub=2.54)

    cv = add_sym("Device:C", cvm, "100nF", "Capacitor_SMD:C_0603_1608Metric", sx, 180.34, lcsc="C14663")
    connect_pin(cv, "1", "+24V", stub=2.54)
    connect_pin(cv, "2", "GND", stub=2.54)

    ci = add_sym("Device:C", cvio, "100nF", "Capacitor_SMD:C_0603_1608Metric", sx + 12.7, 180.34, lcsc="C14663")
    connect_pin(ci, "1", "+3V3", stub=2.54)
    connect_pin(ci, "2", "GND", stub=2.54)

# === 7. 24V Bowl-Feeder Bipolar H-Bridge Driver (DRV8870DDAR C86590, 45V 3.6A, SPWM DDS) ===
u8 = add_sym("hama_main:DRV8870DDAR", "U8", "DRV8870DDAR",
             "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", 81.28, 241.3, lcsc="C86590")
connect_pin(u8, "1", "GND", stub=3.81)
connect_pin(u8, "2", "COIL_IN2", stub=3.81)
connect_pin(u8, "3", "COIL_IN1", stub=3.81)
connect_pin(u8, "4", "+3V3", stub=3.81)       # VREF=3.3V -> I_TRIP = 3.3 / (10 * 0.10) = 3.30A
connect_pin(u8, "5", "+24V", stub=3.81)
connect_pin(u8, "6", "COIL_OUT1", stub=3.81)
connect_pin(u8, "7", "COIL_ISEN", stub=3.81)
connect_pin(u8, "8", "COIL_OUT2", stub=3.81)
connect_pin(u8, "9", "GND", stub=2.54)

c_hbulk = add_sym("Device:C_Polarized", "C25", "220uF_50V",
                  "Capacitor_SMD:CP_Elec_10x10.5", 35.56, 241.3, lcsc="C525842")
connect_pin(c_hbulk, "1", "+24V", stub=2.54)
connect_pin(c_hbulk, "2", "GND", stub=2.54)

c_hdec = add_sym("Device:C", "C21", "100nF", "Capacitor_SMD:C_0603_1608Metric", 50.8, 241.3, lcsc="C14663")
connect_pin(c_hdec, "1", "+24V", stub=2.54)
connect_pin(c_hdec, "2", "GND", stub=2.54)

c_hvm = add_sym("Device:C", "C26", "10uF_50V", "Capacitor_SMD:C_1206_3216Metric", 43.18, 241.3, lcsc="C13585")
connect_pin(c_hvm, "1", "+24V", stub=2.54)
connect_pin(c_hvm, "2", "GND", stub=2.54)

r_in1pd = add_sym("Device:R", "R11", "10k", "Resistor_SMD:R_0603_1608Metric", 60.96, 266.7, lcsc="C25804")
connect_pin(r_in1pd, "1", "COIL_IN1", stub=2.54)
connect_pin(r_in1pd, "2", "GND", stub=2.54)

r_in2pd = add_sym("Device:R", "R12", "10k", "Resistor_SMD:R_0603_1608Metric", 73.66, 266.7, lcsc="C25804")
connect_pin(r_in2pd, "1", "COIL_IN2", stub=2.54)
connect_pin(r_in2pd, "2", "GND", stub=2.54)

r_isen = add_sym("Device:R", "R13", "0.10R_1W", "Resistor_SMD:R_1206_3216Metric", 111.76, 266.7, lcsc="C2903496")
connect_pin(r_isen, "1", "COIL_ISEN", stub=2.54)
connect_pin(r_isen, "2", "GND", stub=2.54)

j2 = add_sym("Connector_Generic:Conn_01x02", "J2", "COIL_OUT",
             "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 142.24, 241.3, lcsc="THT")
connect_pin(j2, "1", "COIL_OUT1", stub=3.81)
connect_pin(j2, "2", "COIL_OUT2", stub=3.81)

r_cled = add_sym("Device:R", "R14", "1k", "Resistor_SMD:R_0603_1608Metric", 167.64, 236.22, lcsc="C21190")
connect_pin(r_cled, "1", "COIL_IN1", stub=2.54)
connect_pin(r_cled, "2", "COIL_LED_A", stub=2.54)
d_cled = add_sym("Device:LED", "D9", "RED_COIL", "LED_SMD:LED_0603_1608Metric", 167.64, 254.0, rot=270, lcsc="C2286")
connect_pin(d_cled, "2", "COIL_LED_A", stub=2.54)
connect_pin(d_cled, "1", "GND", stub=2.54)

# === 8. 3x Endstops (X_END, Y_END, WHEEL_HOME) with 10k pull-up + 100nF debounce ===
for idx, (jref, sig, rref, cref, sx) in enumerate([
    ("J6", "X_END", "R15", "C22", 210.82),
    ("J7", "Y_END", "R16", "C23", 254.0),
    ("J8", "WHEEL_HOME", "R17", "C24", 297.18),
]):
    je = add_sym("Connector_Generic:Conn_01x03", jref, sig,
                 "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", sx, 241.3, lcsc="THT")
    connect_pin(je, "1", "+3V3", stub=3.81)
    connect_pin(je, "2", "GND", stub=3.81)
    connect_pin(je, "3", sig, stub=3.81)
    re_ = add_sym("Device:R", rref, "10k", "Resistor_SMD:R_0603_1608Metric", sx - 7.62, 266.7, lcsc="C25804")
    connect_pin(re_, "1", "+3V3", stub=2.54)
    connect_pin(re_, "2", sig, stub=2.54)
    ce = add_sym("Device:C", cref, "100nF", "Capacitor_SMD:C_0603_1608Metric", sx + 7.62, 266.7, lcsc="C14663")
    connect_pin(ce, "1", sig, stub=2.54)
    connect_pin(ce, "2", "GND", stub=2.54)

# === 9. 7-pin JST-XH Sensor Interconnect + 4.7k I2C Pull-ups ===
j9 = add_sym("Connector_Generic:Conn_01x07", "J9", "SENSOR_BUS",
             "Connector_JST:JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical", 345.44, 241.3, lcsc="THT")
connect_pin(j9, "1", "+5V", stub=3.81)
connect_pin(j9, "2", "+3V3", stub=3.81)
connect_pin(j9, "3", "GND", stub=3.81)
connect_pin(j9, "4", "I2C_SDA", stub=3.81)
connect_pin(j9, "5", "I2C_SCL", stub=3.81)
connect_pin(j9, "6", "LED_EN", stub=3.81)
connect_pin(j9, "7", "BEAD_GATE", stub=3.81)

r_sda = add_sym("Device:R", "R18", "4.7k", "Resistor_SMD:R_0603_1608Metric", 373.38, 236.22, lcsc="C23162")
connect_pin(r_sda, "1", "+3V3", stub=2.54)
connect_pin(r_sda, "2", "I2C_SDA", stub=2.54)

r_scl = add_sym("Device:R", "R19", "4.7k", "Resistor_SMD:R_0603_1608Metric", 386.08, 236.22, lcsc="C23162")
connect_pin(r_scl, "1", "+3V3", stub=2.54)
connect_pin(r_scl, "2", "I2C_SCL", stub=2.54)

# === 10. Feed-exit bead sensor (J10) : IO2=FEED_IR_EN, IO1=FEED_GATE ===
j10 = add_sym("Connector_Generic:Conn_01x04", "J10", "FEED_SENSOR",
              "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", 345.44, 198.12, lcsc="THT")
connect_pin(j10, "1", "+3V3", stub=3.81)
connect_pin(j10, "2", "GND", stub=3.81)
connect_pin(j10, "3", "FEED_IR_EN", stub=3.81)
connect_pin(j10, "4", "FEED_GATE", stub=3.81)

r_ir = add_sym("Device:R", "R20", "100R", "Resistor_SMD:R_0603_1608Metric", 373.38, 185.42, lcsc="C22775")
connect_pin(r_ir, "1", "FEED_IR_DRV", stub=2.54)
connect_pin(r_ir, "2", "FEED_IR_EN", stub=2.54)

r_gate = add_sym("Device:R", "R21", "10k", "Resistor_SMD:R_0603_1608Metric", 386.08, 185.42, lcsc="C25804")
connect_pin(r_gate, "1", "+3V3", stub=2.54)
connect_pin(r_gate, "2", "FEED_GATE", stub=2.54)

c_gate = add_sym("Device:C", "C27", "100nF", "Capacitor_SMD:C_0603_1608Metric", 398.78, 185.42, lcsc="C14663")
connect_pin(c_gate, "1", "FEED_GATE", stub=2.54)
connect_pin(c_gate, "2", "GND", stub=2.54)

# === 10b. Test Points (rails, programming/debug, I2C — no USB D+/D- or crystal pads) ===
tp_specs = [
    ("TP1", "+24V", "+24V"), ("TP2", "+5V", "+5V"), ("TP3", "+3V3", "+3V3"),
    ("TP4", "VBUS", "VBUS"), ("TP5", "GND", "GND"),
    ("TP6", "ESP_EN", "ESP_EN"), ("TP7", "ESP_BOOT", "ESP_BOOT"),
    ("TP8", "UART0_TX", "UART0_TX"), ("TP9", "UART0_RX", "UART0_RX"),
    ("TP10", "I2C_SDA", "I2C_SDA"), ("TP11", "I2C_SCL", "I2C_SCL"),
]
for idx, (tref, tval, tnet) in enumerate(tp_specs):
    tp = add_sym("Connector:TestPoint", tref, tval, "TestPoint:TestPoint_Pad_D1.5mm",
                 228.6 + idx * 15.24, 248.92)
    connect_pin(tp, "1", tnet, stub=2.54)

# === 11. 4x M3 Mounting Holes ===
for i, hx in enumerate([340.36, 353.06, 365.76, 378.46], start=1):
    add_sym("Mechanical:MountingHole", f"H{i}", "M3", "MountingHole:MountingHole_3.2mm_M3", hx, 266.7)

lib_section = "\n".join("    " + b.replace("\n", "\n    ") for b in lib_blocks.values())
body_section = "\n".join(elems)

sch_text = f"""(kicad_sch
  (version 20250114)
  (generator "hama_sorter_gen")
  (generator_version "9.0")
  (uuid "{ROOT_UUID}")
  (paper "A3")
  (title_block
    (title "Hama Bead Sorter v3 - Main Controller Carrier-PCB")
    (date "2026-12-22")
    (rev "3.0")
    (comment 1 "ESP32-S3-WROOM-1-N16R8 + TPS5430 24V->5V + TLV62569 5V->3V3 + LM66200 ideal-diode OR + 3x TMC2209 + DRV8870")
  )
  (lib_symbols
{lib_section}
  )
{body_section}
  (sheet_instances
    (path "/" (page "1"))
  )
)
"""

(ROOT / "hama_main_controller.kicad_sch").write_text(sch_text, encoding="utf-8")
# Keep the existing board design-rule project file; rewriting it would drop DRC severities.
if not (ROOT / "hama_main_controller.kicad_pro").exists():
    pro_data = {
    "board": {
        "3dviewports": [],
        "design_settings": {
            "defaults": {"board_outline_line_width": 0.1},
            "rules": {
                "min_clearance": 0.15,
                "min_track_width": 0.125,
                "min_via_diameter": 0.5,
                "min_via_annular_width": 0.1,
                "min_through_hole_diameter": 0.19,
                "min_copper_edge_clearance": 0.5
            }
        }
    },
    "net_settings": {
        "classes": [{
            "name": "Default",
            "clearance": 0.15,
            "track_width": 0.18,
            "via_diameter": 0.6,
            "via_drill": 0.3,
            "bus_width": 12,
            "wire_width": 6
        }]
    },
    "meta": {"filename": "hama_main_controller.kicad_pro", "version": 3},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    }
    (ROOT / "hama_main_controller.kicad_pro").write_text(json.dumps(pro_data, indent=2))
print("Wrote hama_main_controller.kicad_sch OK")
