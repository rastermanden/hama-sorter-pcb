#!/usr/bin/env python3
"""JLCPCB Fab Exporter & Gerber-to-CPL Verifier for Hama Sorter v2 Main Controller Carrier-PCB."""
import csv, pathlib, re, subprocess, tempfile, zipfile
from collections import defaultdict
import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent
SCH_PATH = ROOT / "hama_main_controller.kicad_sch"
PCB_PATH = ROOT / "hama_main_controller.kicad_pcb"
FAB_DIR = ROOT / "fab"
FAB_DIR.mkdir(exist_ok=True)

# THT sockets, headers, screw terminals (hand-soldered on Carrier-PCB; all SMT is single-sided F.Cu Economic PCBA!)
EXCLUDE_REFS = {"J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "U4", "U5", "U6", "LOGO1", "TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8", "TP9", "TP10", "TP11"}

def export_gerbers():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        subprocess.run([
            "kicad-cli", "pcb", "export", "gerbers",
            "--output", str(tmp_dir) + "/",
            "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
            "--use-drill-file-origin", "--subtract-soldermask", "--no-protel-ext",
            str(PCB_PATH),
        ], check=True)
        subprocess.run([
            "kicad-cli", "pcb", "export", "drill",
            "--output", str(tmp_dir) + "/",
            "--format", "excellon", "--drill-origin", "plot", "--excellon-units", "mm",
            str(PCB_PATH),
        ], check=True)
        zip_path = FAB_DIR / "gerbers.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(tmp_dir.iterdir()):
                if f.is_file():
                    zf.write(f, arcname=f.name)
        print(f"Wrote {zip_path} ({len(list(tmp_dir.iterdir()))} files)")

def parse_schematic_symbols():
    text = SCH_PATH.read_text(encoding="utf-8")
    idx = text.find("(lib_symbols")
    depth, end_lib = 0, 0
    for i in range(idx, len(text)):
        if text[i] == "(": depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                end_lib = i + 1; break
    body = text[end_lib:]
    rows, pos = [], 0
    while True:
        m = re.search(r'\(symbol\s+\(lib_id\s+"([^"]+)"\)', body[pos:])
        if not m: break
        start = pos + m.start()
        d, end = 0, start
        for i in range(start, len(body)):
            if body[i] == "(": d += 1
            elif body[i] == ")":
                d -= 1
                if d == 0: end = i + 1; break
        block = body[start:end]
        pos = end
        def get_prop(name):
            pm = re.search(rf'\(property\s+"{re.escape(name)}"\s+"([^"]*)"', block)
            return pm.group(1) if pm else ""
        ref, val, fp, lcsc = get_prop("Reference"), get_prop("Value"), get_prop("Footprint"), get_prop("LCSC")
        if not ref or ref.startswith("#") or ref in EXCLUDE_REFS: continue
        if not lcsc or "THT" in lcsc: continue
        fp_short = fp.split(":")[-1] if ":" in fp else fp
        rows.append((ref, val, fp_short, lcsc))
    return rows

def export_bom_and_cpl():
    rows = parse_schematic_symbols()
    grouped = defaultdict(list)
    for ref, val, fp, lcsc in rows:
        grouped[(val, fp, lcsc)].append(ref)
    bom_refs = set()
    bom_path = FAB_DIR / "bom.csv"
    with open(bom_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda x: sorted(x[1])[0]):
            refs_sorted = sorted(refs)
            bom_refs.update(refs_sorted)
            w.writerow([val, ",".join(refs_sorted), fp, lcsc])

    with tempfile.TemporaryDirectory() as tmp:
        raw_pos = pathlib.Path(tmp) / "raw.csv"
        subprocess.run([
            "kicad-cli", "pcb", "export", "pos",
            "--output", str(raw_pos),
            "--format", "csv", "--units", "mm",
            "--use-drill-file-origin", "--smd-only",
            str(PCB_PATH),
        ], check=True)
        cpl_rows = []
        with open(raw_pos, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                ref = r["Ref"]
                if ref not in bom_refs: continue
                layer = "top" if r["Side"].lower() == "top" else "bottom"
                cpl_rows.append((ref, f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm", layer, f"{float(r['Rot']):.1f}"))

    cpl_path = FAB_DIR / "cpl.csv"
    with open(cpl_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in sorted(cpl_rows):
            w.writerow(row)

    cpl_refs = {r[0] for r in cpl_rows}
    assert bom_refs == cpl_refs, f"BOM/CPL mismatch: {bom_refs ^ cpl_refs}"

    board = pcbnew.LoadBoard(str(PCB_PATH))
    aux = board.GetDesignSettings().GetAuxOrigin()
    ax, ay = pcbnew.ToMM(aux.x), pcbnew.ToMM(aux.y)
    with zipfile.ZipFile(FAB_DIR / "gerbers.zip") as zf:
        ec_name = [n for n in zf.namelist() if "Edge_Cuts" in n][0]
        ec_txt = zf.read(ec_name).decode("utf-8", errors="ignore")
    xs = [int(m) / 1e6 for m in re.findall(r'X(-?\d+)Y', ec_txt)]
    ys = [int(m) / 1e6 for m in re.findall(r'Y(-?\d+)[DIJ]', ec_txt)]
    ex_min, ex_max, ey_min, ey_max = min(xs), max(xs), min(ys), max(ys)

    max_err = 0.0
    for ref, mx_s, my_s, layer, rot in cpl_rows:
        mx, my = float(mx_s.replace("mm", "")), float(my_s.replace("mm", ""))
        assert ex_min <= mx <= ex_max and ey_min <= my <= ey_max, f"{ref} ({mx},{my}) outside Edge_Cuts"
        fp = board.FindFootprintByReference(ref)
        fpx, fpy = pcbnew.ToMM(fp.GetPosition().x) - ax, ay - pcbnew.ToMM(fp.GetPosition().y)
        err = ((mx - fpx)**2 + (my - fpy)**2)**0.5
        max_err = max(max_err, err)
        assert err < 0.01, f"{ref} CPL offset {err:.4f} mm"
    print(f"VERIFIED: {len(bom_refs)} SMT parts 1:1 BOM<->CPL, Edge_Cuts=[{ex_min:.2f}..{ex_max:.2f}] x [{ey_min:.2f}..{ey_max:.2f}] mm, max CPL-to-pad offset = {max_err:.4f} mm")

if __name__ == "__main__":
    export_gerbers()
    export_bom_and_cpl()
