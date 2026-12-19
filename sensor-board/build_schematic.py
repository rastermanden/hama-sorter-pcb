#!/usr/bin/env python3
"""Generate KiCad 9 schematic + project for Hama Sorter v1 Dark-Chamber Sensor Board."""
import json, math, pathlib, re, uuid

ROOT = pathlib.Path(__file__).resolve().parent
SYS_SYM = pathlib.Path("/usr/share/kicad/symbols")

def uid():
    return str(uuid.uuid4())

def extract_symbol(lib_file, sym_name):
    txt = (SYS_SYM / lib_file).read_text()
    m = re.search(rf'\n\t\(symbol "{re.escape(sym_name)}"', txt)
    if not m:
        raise RuntimeError(f"Symbol {sym_name} not found in {lib_file}")
    start = m.start() + 2
    depth = 0
    for i in range(start, len(txt)):
        if txt[i] == '(': depth += 1
        elif txt[i] == ')':
            depth -= 1
            if depth == 0:
                return txt[start:i+1]
    raise RuntimeError(f"Unclosed symbol {sym_name}")

def flatten_symbol(lib_file, lib_prefix, sym_name):
    block = extract_symbol(lib_file, sym_name)
    ext = re.search(r'\(extends "([^"]+)"\)', block)
    if not ext:
        return block.replace(f'(symbol "{sym_name}"', f'(symbol "{lib_prefix}:{sym_name}"', 1)
    parent_name = ext.group(1)
    parent = extract_symbol(lib_file, parent_name)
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

# Custom clean symbols for AS7341-DLGM and ITR8307/TR8
AS7341_SYM = """(symbol "hama_sensor:AS7341"
	(in_bom yes)
	(on_board yes)
	(property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
	(property "Value" "AS7341-DLGM" (at 0 -8.89 0) (effects (font (size 1.27 1.27))))
	(property "Footprint" "sensor_board:AMS_OLGA-8_2.0x3.1mm_P0.8mm" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(property "Datasheet" "https://look.ams-osram.com/m/24266a3e584de4db/original/AS7341-DS000504.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(symbol "AS7341_0_1"
		(rectangle (start -7.62 6.35) (end 7.62 -6.35) (stroke (width 0.254) (type default)) (fill (type background)))
	)
	(symbol "AS7341_1_1"
		(pin power_in line (at -10.16 3.81 0) (length 2.54) (name "VDD" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
		(pin input line (at -10.16 1.27 0) (length 2.54) (name "SCL" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
		(pin power_in line (at -10.16 -1.27 0) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
		(pin passive line (at -10.16 -3.81 0) (length 2.54) (name "LDR" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
		(pin power_in line (at 10.16 -3.81 180) (length 2.54) (name "PGND" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
		(pin bidirectional line (at 10.16 -1.27 180) (length 2.54) (name "GPIO" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
		(pin open_collector line (at 10.16 1.27 180) (length 2.54) (name "INT" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))
		(pin bidirectional line (at 10.16 3.81 180) (length 2.54) (name "SDA" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
	)
)"""

ITR8307_SYM = """(symbol "hama_sensor:ITR8307"
	(in_bom yes)
	(on_board yes)
	(property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
	(property "Value" "ITR8307/TR8" (at 0 -6.35 0) (effects (font (size 1.27 1.27))))
	(property "Footprint" "OptoDevice:Everlight_ITR8307" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(symbol "ITR8307_0_1"
		(rectangle (start -5.08 3.81) (end 5.08 -3.81) (stroke (width 0.254) (type default)) (fill (type background)))
	)
	(symbol "ITR8307_1_1"
		(pin passive line (at -7.62 -1.27 0) (length 2.54) (name "K" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
		(pin passive line (at -7.62 1.27 0) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
		(pin passive line (at 7.62 1.27 180) (length 2.54) (name "C" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
		(pin passive line (at 7.62 -1.27 180) (length 2.54) (name "E" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
	)
)"""

XC6206_SYM = """(symbol "hama_sensor:XC6206P182MR"
	(in_bom yes)
	(on_board yes)
	(property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
	(property "Value" "XC6206P182MR" (at 0 -6.35 0) (effects (font (size 1.27 1.27))))
	(property "Footprint" "Package_TO_SOT_SMD:SOT-23" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
	(symbol "XC6206P182MR_0_1"
		(rectangle (start -5.08 3.81) (end 5.08 -3.81) (stroke (width 0.254) (type default)) (fill (type background)))
	)
	(symbol "XC6206P182MR_1_1"
		(pin power_in line (at 0 -6.35 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
		(pin power_out line (at 7.62 1.27 180) (length 2.54) (name "VOUT" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
		(pin power_in line (at -7.62 1.27 0) (length 2.54) (name "VIN" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
	)
)"""

LIB_SPECS = [
    ("Device.kicad_sym", "Device", "R"),
    ("Device.kicad_sym", "Device", "C"),
    ("Device.kicad_sym", "Device", "LED"),
    ("Transistor_FET.kicad_sym", "Transistor_FET", "AO3400A"),
    ("Connector_Generic.kicad_sym", "Connector_Generic", "Conn_01x07"),
    ("Mechanical.kicad_sym", "Mechanical", "MountingHole"),
    ("power.kicad_sym", "power", "GND"),
    ("power.kicad_sym", "power", "+5V"),
    ("power.kicad_sym", "power", "+3V3"),
    ("power.kicad_sym", "power", "+1V8"),
    ("power.kicad_sym", "power", "PWR_FLAG"),
]

lib_blocks = {
    "hama_sensor:AS7341": AS7341_SYM,
    "hama_sensor:ITR8307": ITR8307_SYM,
    "hama_sensor:XC6206P182MR": XC6206_SYM,
}
lib_pins = {k: parse_pins(v) for k, v in lib_blocks.items()}

for fname, prefix, sname in LIB_SPECS:
    blk = flatten_symbol(fname, prefix, sname)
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
      (project "hama_sensor_board"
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

def connect_pin(sym_handle, pin_num, target, stub=5.08):
    lib_id, sx, sy, rot = sym_handle
    x, y = pin_sheet_pos(lib_id, sx, sy, rot, pin_num)
    if target == "NC":
        add_nc(x, y)
        return
    dx = x - sx
    dy = y - sy
    if abs(dx) >= abs(dy):
        ex = round(x + (stub if dx >= 0 else -stub), 4)
        ey = y
        lrot = 0 if dx >= 0 else 180
    else:
        ex = x
        ey = round(y + (stub if dy >= 0 else -stub), 4)
        lrot = 270 if dy >= 0 else 90
    add_wire(x, y, ex, ey)
    if target in ("GND", "+5V", "+3V3", "+1V8"):
        add_pwr(target, ex, ey, rot=0)
    else:
        add_label(target, ex, ey, rot=lrot)

# Power flags for off-board supplied rails (+5V, +3V3, GND)
for i, net in enumerate(["+5V", "+3V3", "GND"]):
    px, py = 25.4, 30.48 + i * 10.16
    add_pwr(net, px, py)
    add_pwr_flag(px, py)

# 1. 7-pin JST-XH Interconnect (THT hand-soldered on back of dark chamber)
j1 = add_sym("Connector_Generic:Conn_01x07", "J1", "JST_XH_7P",
             "Connector_JST:JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical", 48.26, 76.2, lcsc="THT")
connect_pin(j1, "1", "+5V", stub=5.08)
connect_pin(j1, "2", "+3V3", stub=5.08)
connect_pin(j1, "3", "GND", stub=5.08)
connect_pin(j1, "4", "I2C_SDA", stub=5.08)
connect_pin(j1, "5", "I2C_SCL", stub=5.08)
connect_pin(j1, "6", "LED_EN", stub=5.08)
connect_pin(j1, "7", "BEAD_GATE", stub=5.08)

# 2. 3.3V -> 1.8V LDO (XC6206P182MR, C347373) for AS7341 VDD
u2 = add_sym("hama_sensor:XC6206P182MR", "U2", "XC6206P182MR",
             "Package_TO_SOT_SMD:SOT-23", 104.14, 50.8, lcsc="C347373")
connect_pin(u2, "3", "+3V3", stub=5.08)
connect_pin(u2, "1", "GND", stub=5.08)
connect_pin(u2, "2", "+1V8", stub=5.08)

c1 = add_sym("Device:C", "C1", "1uF", "Capacitor_SMD:C_0603_1608Metric", 88.9, 68.58, lcsc="C15849")
connect_pin(c1, "1", "+3V3", stub=2.54)
connect_pin(c1, "2", "GND", stub=2.54)

c2 = add_sym("Device:C", "C2", "1uF", "Capacitor_SMD:C_0603_1608Metric", 119.38, 68.58, lcsc="C15849")
connect_pin(c2, "1", "+1V8", stub=2.54)
connect_pin(c2, "2", "GND", stub=2.54)

# 3. AS7341 11-Channel Spectral Sensor (C2649486)
u1 = add_sym("hama_sensor:AS7341", "U1", "AS7341-DLGM",
             "sensor_board:AMS_OLGA-8_2.0x3.1mm_P0.8mm", 172.72, 53.34, lcsc="C2649486")
connect_pin(u1, "1", "+1V8", stub=5.08)
connect_pin(u1, "2", "I2C_SCL", stub=5.08)
connect_pin(u1, "3", "GND", stub=5.08)
connect_pin(u1, "4", "NC")
connect_pin(u1, "5", "GND", stub=5.08)
connect_pin(u1, "6", "NC")
connect_pin(u1, "7", "AS_INT", stub=5.08)
connect_pin(u1, "8", "I2C_SDA", stub=5.08)

c3 = add_sym("Device:C", "C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", 149.86, 76.2, lcsc="C14663")
connect_pin(c3, "1", "+1V8", stub=2.54)
connect_pin(c3, "2", "GND", stub=2.54)

r6 = add_sym("Device:R", "R6", "10k", "Resistor_SMD:R_0603_1608Metric", 198.12, 76.2, lcsc="C25804")
connect_pin(r6, "1", "+1V8", stub=2.54)
connect_pin(r6, "2", "AS_INT", stub=2.54)

# 4. Dual High-CRI 5000K White Illumination LEDs + Low-Side AO3400A Switch
r1 = add_sym("Device:R", "R1", "100R", "Resistor_SMD:R_0603_1608Metric", 96.52, 114.3, lcsc="C22775")
connect_pin(r1, "1", "+5V", stub=2.54)
connect_pin(r1, "2", "LED1_A", stub=2.54)

d1 = add_sym("Device:LED", "D1", "JB3030_5000K_CRI90", "sensor_board:LED_Cree_JB3030_3.0x3.0mm", 96.52, 134.62, rot=270, lcsc="C17246500")
connect_pin(d1, "2", "LED1_A", stub=2.54)
connect_pin(d1, "1", "LED_K", stub=2.54)

r2 = add_sym("Device:R", "R2", "100R", "Resistor_SMD:R_0603_1608Metric", 119.38, 114.3, lcsc="C22775")
connect_pin(r2, "1", "+5V", stub=2.54)
connect_pin(r2, "2", "LED2_A", stub=2.54)

d2 = add_sym("Device:LED", "D2", "JB3030_5000K_CRI90", "sensor_board:LED_Cree_JB3030_3.0x3.0mm", 119.38, 134.62, rot=270, lcsc="C17246500")
connect_pin(d2, "2", "LED2_A", stub=2.54)
connect_pin(d2, "1", "LED_K", stub=2.54)

q1 = add_sym("Transistor_FET:AO3400A", "Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", 142.24, 134.62, lcsc="C20917")
connect_pin(q1, "1", "LED_EN", stub=3.81)
connect_pin(q1, "2", "GND", stub=3.81)
connect_pin(q1, "3", "LED_K", stub=3.81)

r3 = add_sym("Device:R", "R3", "10k", "Resistor_SMD:R_0603_1608Metric", 142.24, 157.48, lcsc="C25804")
connect_pin(r3, "1", "LED_EN", stub=2.54)
connect_pin(r3, "2", "GND", stub=2.54)

# 5. Reflective IR Bead-Presence Gate (ITR8307/TR8, C67922)
u3 = add_sym("hama_sensor:ITR8307", "U3", "ITR8307/TR8", "OptoDevice:Everlight_ITR8307", 205.74, 129.54, lcsc="C67922")
connect_pin(u3, "1", "GND", stub=3.81)
connect_pin(u3, "2", "IR_LED_A", stub=3.81)
connect_pin(u3, "3", "BEAD_GATE", stub=3.81)
connect_pin(u3, "4", "GND", stub=3.81)

r4 = add_sym("Device:R", "R4", "150R", "Resistor_SMD:R_0603_1608Metric", 185.42, 114.3, lcsc="C22808")
connect_pin(r4, "1", "+3V3", stub=2.54)
connect_pin(r4, "2", "IR_LED_A", stub=2.54)

r5 = add_sym("Device:R", "R5", "10k", "Resistor_SMD:R_0603_1608Metric", 226.06, 114.3, lcsc="C25804")
connect_pin(r5, "1", "+3V3", stub=2.54)
connect_pin(r5, "2", "BEAD_GATE", stub=2.54)

# 6. 4x M2.5 Mounting Holes
for i, hx in enumerate([40.64, 53.34, 66.04, 78.74], start=1):
    add_sym("Mechanical:MountingHole", f"H{i}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", hx, 165.1)

lib_section = "\n".join("    " + b.replace("\n", "\n    ") for b in lib_blocks.values())
body_section = "\n".join(elems)

sch_text = f"""(kicad_sch
  (version 20250114)
  (generator "hama_sorter_gen")
  (generator_version "9.0")
  (uuid "{ROOT_UUID}")
  (paper "A4")
  (title_block
    (title "Hama Bead Sorter v1 - Dark-Chamber Sensor Board")
    (date "2026-12-19")
    (rev "1.0")
    (comment 1 "AS7341 11-ch spectral sensor + 1.8V LDO + 2x Cree JB3030 5000K CRI90 + ITR8307 gate")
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

(ROOT / "hama_sensor_board.kicad_sch").write_text(sch_text, encoding="utf-8")

pro_data = {
    "board": {"3dviewports": [], "design_settings": {"defaults": {"board_outline_line_width": 0.1}}},
    "meta": {"filename": "hama_sensor_board.kicad_pro", "version": 3},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
}
(ROOT / "hama_sensor_board.kicad_pro").write_text(json.dumps(pro_data, indent=2))
print("Wrote hama_sensor_board.kicad_sch and .kicad_pro OK")
