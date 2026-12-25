#!/usr/bin/env python3
"""Stitch leftover unconnected nets after GridRouter using 0.10 mm fine grid, then cleanup & refill zones."""
import json, math, heapq, pathlib, subprocess, sys, tempfile, pcbnew

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from pcb_router import cleanup_tracks

PCB = str(ROOT / "hama_main_controller.kicad_pcb")
board = pcbnew.LoadBoard(PCB)
nets = {n.GetNetname(): n for n in board.GetNetsByName().values() if n.GetNetname()}

OX, OY, W, H = 100.0, 100.0, 108.0, 70.0
STEP = 0.10
CLEAR = 0.21
NX = int(round(W / STEP)) + 1
NY = int(round(H / STEP)) + 1

def mm(v): return pcbnew.FromMM(float(v))
def pt(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))
def g2xy(gx, gy): return (OX + gx * STEP, OY + gy * STEP)
def xy2g(x, y):
    gx = max(0, min(NX - 1, int(round((x - OX) / STEP))))
    gy = max(0, min(NY - 1, int(round((y - OY) / STEP))))
    return gx, gy

occ = [[None] * (NX * NY), [None] * (NX * NY)]
for gy in range(NY):
    for gx in range(NX):
        x, y = g2xy(gx, gy)
        if x < OX + 0.7 or x > OX + W - 0.7 or y < OY + 0.7 or y > OY + H - 0.7:
            occ[0][gy * NX + gx] = "__EDGE__"
            occ[1][gy * NX + gx] = "__EDGE__"
        if 107.3 <= x <= 156.3 and 100.0 <= y <= 106.4:
            occ[0][gy * NX + gx] = "__KEEP__"
            occ[1][gy * NX + gx] = "__KEEP__"

def mark_box(layer, x1, y1, x2, y2, net):
    gx1 = max(0, int(math.floor((min(x1, x2) - OX) / STEP)))
    gx2 = min(NX - 1, int(math.ceil((max(x1, x2) - OX) / STEP)))
    gy1 = max(0, int(math.floor((min(y1, y2) - OY) / STEP)))
    gy2 = min(NY - 1, int(math.ceil((max(y1, y2) - OY) / STEP)))
    for gy in range(gy1, gy2 + 1):
        base = gy * NX
        for gx in range(gx1, gx2 + 1):
            i = base + gx
            cur = occ[layer][i]
            if cur is None or cur == net:
                occ[layer][i] = net
            elif cur != net:
                occ[layer][i] = "__MULTI__"

def mark_seg(layer, x1, y1, x2, y2, radius, net):
    length = math.hypot(x2 - x1, y2 - y1)
    n = max(1, int(math.ceil(length / (STEP * 0.5))))
    for k in range(n + 1):
        t = k / n
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        mark_box(layer, x - radius, y - radius, x + radius, y + radius, net)

passive_boxes = []
existing_vias = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        nname = pad.GetNetname() or "__NC__"
        pos = pad.GetPosition()
        px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        bbox = pad.GetBoundingBox()
        bw, bh = pcbnew.ToMM(bbox.GetWidth()), pcbnew.ToMM(bbox.GetHeight())
        layers = []
        lset = pad.GetLayerSet()
        if lset.Contains(pcbnew.F_Cu): layers.append(0)
        if lset.Contains(pcbnew.B_Cu): layers.append(1)
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not layers:
            drill = pcbnew.ToMM(pad.GetDrillSize().x)
            if drill > 0.05:
                r = 4.4 if drill >= 3.0 else max(bw, bh, drill) / 2.0 + CLEAR + 0.12
                for l in (0, 1):
                    mark_box(l, px - r, py - r, px + r, py + r, "__NPTH__")
            continue
        if len(layers) == 1 and (ref.startswith("R") or ref.startswith("C")) and max(bw, bh) < 1.6:
            passive_boxes.append((px - bw/2.0 - 0.35, py - bh/2.0 - 0.35, px + bw/2.0 + 0.35, py + bh/2.0 + 0.35))
        for l in layers:
            mark_box(l, px - bw / 2.0 - CLEAR, py - bh / 2.0 - CLEAR, px + bw / 2.0 + CLEAR, py + bh / 2.0 + CLEAR, nname)

for t in board.GetTracks():
    nname = t.GetNetname() or "__NC__"
    if t.GetClass() == "PCB_VIA":
        x, y = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
        existing_vias.append((x, y))
        r = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2.0 + CLEAR + 0.04
        mark_box(0, x - r, y - r, x + r, y + r, nname)
        mark_box(1, x - r, y - r, x + r, y + r, nname)
    else:
        layer = 0 if t.GetLayer() == pcbnew.F_Cu else 1
        x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
        x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
        r = pcbnew.ToMM(t.GetWidth()) / 2.0 + CLEAR
        mark_seg(layer, x1, y1, x2, y2, r, nname)

def cell_ok(layer, gx, gy, net):
    if gx < 0 or gy < 0 or gx >= NX or gy >= NY:
        return False
    cur = occ[layer][gy * NX + gx]
    return cur is None or cur == net

def add_track(x1, y1, x2, y2, net, width, layer):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pt(x1, y1))
    tr.SetEnd(pt(x2, y2))
    tr.SetWidth(mm(width))
    tr.SetLayer(pcbnew.F_Cu if layer == 0 else pcbnew.B_Cu)
    tr.SetNet(nets[net])
    board.Add(tr)
    mark_seg(layer, x1, y1, x2, y2, width / 2.0 + CLEAR, net)

def add_via(x, y, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(pcbnew.F_Cu, mm(0.55))
    v.SetDrill(mm(0.30))
    v.SetNet(nets[net])
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    existing_vias.append((x, y))
    r = 0.275 + CLEAR + 0.04
    mark_box(0, x - r, y - r, x + r, y + r, net)
    mark_box(1, x - r, y - r, x + r, y + r, net)

def via_ok(gx, gy, net):
    vx, vy = g2xy(gx, gy)
    for ex, ey in existing_vias:
        if (vx - ex) ** 2 + (vy - ey) ** 2 < 0.85 ** 2:
            return False
    for x1, y1, x2, y2 in passive_boxes:
        if x1 <= vx <= x2 and y1 <= vy <= y2:
            return False
    r = 0.275 + CLEAR + 0.08
    steps = int(math.ceil(r / STEP))
    for dy in range(-steps, steps + 1):
        for dx in range(-steps, steps + 1):
            if dx * dx + dy * dy > steps * steps:
                continue
            if not cell_ok(0, gx + dx, gy + dy, net):
                return False
            if not cell_ok(1, gx + dx, gy + dy, net):
                return False
    return True

def astar(starts, goals, net, width):
    # Track half-width inflation beyond cell_ok
    pad_r = max(1, int(math.ceil((width / 2.0) / STEP)))
    goalset = set()
    for l, x, y in goals:
        gx, gy = xy2g(x, y)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if cell_ok(l, gx + dx, gy + dy, net) or (dx == 0 and dy == 0):
                    goalset.add((l, gx + dx, gy + dy))
    pq, dist, parent = [], {}, {}
    startset = set()
    for l, x, y in starts:
        gx, gy = xy2g(x, y)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                st = (l, gx + dx, gy + dy)
                if (dx == 0 and dy == 0) or cell_ok(l, gx + dx, gy + dy, net):
                    dist[st] = 0.0
                    startset.add(st)
                    heapq.heappush(pq, (0.0, 0.0, st))
    found = None
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    goal_list = list(goalset)[:120]
    exp = 0
    while pq and exp < 120000:
        f, g, st = heapq.heappop(pq)
        if g > dist.get(st, 1e18):
            continue
        if st in goalset and st not in startset:
            found = st
            break
        exp += 1
        l, gx, gy = st
        for dx, dy in dirs:
            nx, ny = gx + dx, gy + dy
            nst = (l, nx, ny)
            near_goal = nst in goalset
            if not near_goal:
                if not cell_ok(l, nx, ny, net):
                    continue
                if pad_r > 1:
                    if not (cell_ok(l, nx + 1, ny, net) and cell_ok(l, nx - 1, ny, net) and cell_ok(l, nx, ny + 1, net) and cell_ok(l, nx, ny - 1, net)):
                        continue
            ng = g + 1.0
            if ng < dist.get(nst, 1e18):
                dist[nst] = ng
                parent[nst] = st
                hx = min(abs(nx - ggx) + abs(ny - ggy) for _, ggx, ggy in goal_list)
                heapq.heappush(pq, (ng + hx, ng, nst))
        if via_ok(gx, gy, net):
            nst = (1 - l, gx, gy)
            ng = g + 12.0
            if ng < dist.get(nst, 1e18):
                dist[nst] = ng
                parent[nst] = st
                heapq.heappush(pq, (ng, ng, nst))
    if not found:
        return False
    path = []
    cur = found
    while cur is not None:
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()

    def nearest(cands, layer, gx, gy):
        px, py = g2xy(gx, gy)
        return min(cands, key=lambda s: ((s[0] != layer), (s[1] - px) ** 2 + (s[2] - py) ** 2))

    start_pt = nearest(starts, path[0][0], path[0][1], path[0][2])
    end_pt = nearest(goals, path[-1][0], path[-1][1], path[-1][2])
    add_track(start_pt[1], start_pt[2], *g2xy(path[0][1], path[0][2]), net, width, path[0][0])
    seg_start = path[0]
    prev = path[0]
    for cur in path[1:]:
        if cur[0] != prev[0]:
            a = g2xy(seg_start[1], seg_start[2])
            b = g2xy(prev[1], prev[2])
            add_track(a[0], a[1], b[0], b[1], net, width, prev[0])
            add_via(b[0], b[1], net)
            seg_start = cur
        else:
            d1 = (prev[1] - seg_start[1], prev[2] - seg_start[2])
            d2 = (cur[1] - prev[1], cur[2] - prev[2])
            if seg_start != prev and ((d1[0] == 0) != (d2[0] == 0)):
                a = g2xy(seg_start[1], seg_start[2])
                b = g2xy(prev[1], prev[2])
                add_track(a[0], a[1], b[0], b[1], net, width, prev[0])
                seg_start = prev
        prev = cur
    a = g2xy(seg_start[1], seg_start[2])
    b = g2xy(prev[1], prev[2])
    add_track(a[0], a[1], b[0], b[1], net, width, prev[0])
    add_track(b[0], b[1], end_pt[1], end_pt[2], net, width, path[-1][0])
    return True

def get_unconnected():
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        jpath = tf.name
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--output", jpath, PCB],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = json.loads(pathlib.Path(jpath).read_text())
    pathlib.Path(jpath).unlink(missing_ok=True)
    return data.get("unconnected_items", [])

def item_layer_xy(item):
    pos = item["pos"]
    x, y = float(pos["x"]), float(pos["y"])
    desc = item.get("description", "")
    # Determine net name from nearest pad/via/track
    best_net = None
    best_d = 0.5
    best_l = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            d = math.hypot(px - x, py - y)
            if d < best_d:
                best_d = d
                best_net = pad.GetNetname()
                best_l = 0 if pad.GetLayerSet().Contains(pcbnew.F_Cu) else 1
    if best_net is None:
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                px, py = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
                d = math.hypot(px - x, py - y)
                if d < best_d:
                    best_d = d; best_net = t.GetNetname(); best_l = 0
    return best_net, best_l, x, y

power_w = {"+24V": 0.40, "V24_RAW": 0.50, "+5V": 0.30, "BUCK_5V": 0.30, "VBUS": 0.30, "+3V3": 0.25, "COIL_OUT1": 0.40, "COIL_OUT2": 0.40, "COIL_ISEN": 0.35}

for rnd in range(2):
    unconns = get_unconnected()
    print(f"stitch_nets round {rnd+1}: {len(unconns)} unconnected items")
    if not unconns:
        break
    for u in unconns:
        items = u.get("items", [])
        if len(items) < 2:
            continue
        n1, l1, x1, y1 = item_layer_xy(items[0])
        n2, l2, x2, y2 = item_layer_xy(items[1])
        net = n1 or n2
        if not net or net not in nets:
            print("  skip unknown net:", items)
            continue
        w = power_w.get(net, 0.20)
        if net == "GND":
            # Drop a GND via near the F.Cu pad
            gx, gy = xy2g(x1, y1)
            from collections import deque
            q = deque([(gx, gy)])
            par = {(gx, gy): None}
            found_v = None
            steps = 0
            while q and steps < 1200:
                cx, cy = q.popleft()
                steps += 1
                vx, vy = g2xy(cx, cy)
                if math.hypot(vx - x1, vy - y1) >= 0.7 and via_ok(cx, cy, "GND"):
                    found_v = (cx, cy); break
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx, ny = cx + dx, cy + dy
                    if (nx, ny) not in par and (math.hypot(nx - gx, ny - gy) <= 3 or cell_ok(0, nx, ny, "GND")):
                        par[(nx, ny)] = (cx, cy); q.append((nx, ny))
            if found_v:
                vx, vy = g2xy(found_v[0], found_v[1])
                add_track(x1, y1, vx, vy, "GND", 0.25, 0)
                add_via(vx, vy, "GND")
                print(f"  GND via placed at ({vx:.2f}, {vy:.2f}) for ({x1:.2f}, {y1:.2f})")
            else:
                print(f"  GND via FAIL for ({x1:.2f}, {y1:.2f})")
            continue
        ok = astar([(l1, x1, y1)], [(l2, x2, y2)], net, w)
        if not ok and w > 0.20:
            ok = astar([(l1, x1, y1)], [(l2, x2, y2)], net, 0.20)
        print(f"  stitch {net} ({x1:.1f},{y1:.1f})->({x2:.1f},{y2:.1f}) w={w}: {'OK' if ok else 'FAIL'}")

cleanup_tracks(board)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("stitch_nets complete")
