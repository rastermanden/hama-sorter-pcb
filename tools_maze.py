#!/usr/bin/env python3
"""Grid maze router for finishing a few unconnected nets on an existing board.
Usage: python3 tools_maze.py board.kicad_pcb NET [width] [--dry]
Rasterises copper per layer (0.05 mm), builds clearance maps, A* over F/B with vias."""
import sys, math, heapq
import numpy as np
import pcbnew
from PIL import Image, ImageDraw
from scipy import ndimage

STEP = 0.05
PCB = sys.argv[1]
NET = sys.argv[2]
WIDTH = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 0.20
DRY = "--dry" in sys.argv
CLEAR = float(__import__('os').environ.get('MAZE_CLEAR', '0.27'))
VIA_D, VIA_DRILL = 0.55, 0.30
EDGE = 0.5

board = pcbnew.LoadBoard(PCB)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = bb.GetLeft() / 1e6, bb.GetTop() / 1e6
X1, Y1 = bb.GetRight() / 1e6, bb.GetBottom() / 1e6
NX = int(math.ceil((X1 - X0) / STEP)) + 1
NY = int(math.ceil((Y1 - Y0) / STEP)) + 1

def px(x, y):
    return ((x - X0) / STEP, (y - Y0) / STEP)

LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]
# label images: 0 empty, else netcode+1
lab = [np.zeros((NY, NX), dtype=np.int32) for _ in LAYERS]
imgs = [Image.fromarray(l, mode="I") for l in lab]
draws = [ImageDraw.Draw(im) for im in imgs]
holes = Image.new("L", (NX, NY), 0)
hd = ImageDraw.Draw(holes)
pth = Image.new("L", (NX, NY), 0)
pd = ImageDraw.Draw(pth)
inside = Image.new("L", (NX, NY), 0)
ind = ImageDraw.Draw(inside)

def poly_pts(ps, i):
    o = ps.Outline(i)
    pts = [px(o.CPoint(k).x / 1e6, o.CPoint(k).y / 1e6) for k in range(o.PointCount())]
    holes_ = []
    for h in range(ps.HoleCount(i)):
        ho = ps.Hole(i, h)
        holes_.append([px(ho.CPoint(k).x / 1e6, ho.CPoint(k).y / 1e6) for k in range(ho.PointCount())])
    return pts, holes_

def draw_polyset(draw, ps, val):
    for i in range(ps.OutlineCount()):
        pts, hs = poly_pts(ps, i)
        if len(pts) >= 3:
            draw.polygon(pts, fill=val)
        for h in hs:
            if len(h) >= 3:
                draw.polygon(h, fill=0)

# board outline polygon
op = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(op)
draw_polyset(ind, op, 1)

def circle(draw, x, y, r, val):
    cx, cy = px(x, y)
    rr = r / STEP
    draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=val)

for fp in board.GetFootprints():
    for pad in fp.Pads():
        nc = pad.GetNetCode()
        attr = pad.GetAttribute()
        pos = pad.GetPosition()
        x, y = pos.x / 1e6, pos.y / 1e6
        drill = pad.GetDrillSize()
        if drill.x > 0:
            # hole shape approx by drill bbox
            r = max(drill.x, drill.y) / 2e6
            circle(hd, x, y, r, 1)
            if attr != pcbnew.PAD_ATTRIB_NPTH:
                circle(pd, x, y, r, 1)
        if attr == pcbnew.PAD_ATTRIB_NPTH:
            continue
        for li, L in enumerate(LAYERS):
            if pad.IsOnLayer(L):
                ps = pcbnew.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                draw_polyset(draws[li], ps, nc + 1)

for t in board.GetTracks():
    nc = t.GetNetCode()
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        for li in (0, 1):
            circle(draws[li], p.x / 1e6, p.y / 1e6, t.GetWidth(pcbnew.F_Cu) / 2e6, nc + 1)
        circle(hd, p.x / 1e6, p.y / 1e6, t.GetDrill() / 2e6, 1)
    else:
        li = 0 if t.GetLayer() == pcbnew.F_Cu else 1
        a = px(t.GetStart().x / 1e6, t.GetStart().y / 1e6)
        b = px(t.GetEnd().x / 1e6, t.GetEnd().y / 1e6)
        w = t.GetWidth() / 1e6 / STEP
        draws[li].line([a, b], fill=nc + 1, width=int(round(w)))
        r = t.GetWidth() / 2e6
        circle(draws[li], t.GetStart().x / 1e6, t.GetStart().y / 1e6, r, nc + 1)
        circle(draws[li], t.GetEnd().x / 1e6, t.GetEnd().y / 1e6, r, nc + 1)

for z in board.Zones():
    if z.GetIsRuleArea():
        # keepout: mark as foreign on layers
        for li, L in enumerate(LAYERS):
            if z.IsOnLayer(L) and z.GetDoNotAllowTracks():
                draw_polyset(draws[li], z.Outline(), -1)
        continue
    nc = z.GetNetCode()
    if z.GetNetname() == "GND" and "--keepgnd" not in sys.argv:
        continue  # GND pour is refilled around new copper
    for li, L in enumerate(LAYERS):
        if z.IsOnLayer(L):
            draw_polyset(draws[li], z.GetFilledPolysList(L), nc + 1)

lab = [np.array(im) for im in imgs]
holem = np.array(holes) > 0
pthm = np.array(pth) > 0
insidem = np.array(inside) > 0
target = board.FindNet(NET).GetNetCode() + 1

# edge distance
edge_dist = ndimage.distance_transform_edt(insidem) * STEP

def foreign_dist(li):
    foreign = (lab[li] != 0) & (lab[li] != target)
    return ndimage.distance_transform_edt(~foreign) * STEP

fd = [foreign_dist(li) for li in (0, 1)]
hole_dist = ndimage.distance_transform_edt(~holem) * STEP

half = WIDTH / 2.0
free = [(fd[li] >= CLEAR + half - 1e-6) & (edge_dist >= EDGE + half) & (hole_dist >= 0.25 + half) for li in (0, 1)]
via_free = (fd[0] >= CLEAR + VIA_D / 2 - 1e-6) & (fd[1] >= CLEAR + VIA_D / 2 - 1e-6) & (edge_dist >= EDGE + VIA_D / 2) \
    & (hole_dist >= 0.25 + VIA_DRILL / 2) 
# via to PTH pad hole edge-to-edge >= 0.45
pth_dist = ndimage.distance_transform_edt(~pthm) * STEP
via_free &= pth_dist >= 0.45 + VIA_DRILL / 2
# also keep new vias away from existing via holes by 0.25 hole-to-hole (covered by hole_dist) 

# target copper cells per layer (same net copper) -> connected components across layers through vias
same = [lab[li] == target for li in (0, 1)]

# label clusters: union-find over same-net cells, connecting layers at via positions of this net
comp = [ndimage.label(same[li], structure=np.ones((3, 3)))[0] for li in (0, 1)]
n0 = comp[0].max()
parent = list(range(n0 + comp[1].max() + 1))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb
for t in board.GetTracks():
    if t.GetClass() == "PCB_VIA" and t.GetNetCode() + 1 == target:
        cx, cy = px(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6)
        ix, iy = int(round(cx)), int(round(cy))
        a, b_ = comp[0][iy, ix], comp[1][iy, ix]
        if a and b_:
            union(a, n0 + b_)
# through pads connect layers
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetCode() + 1 == target and pad.IsOnLayer(pcbnew.F_Cu) and pad.IsOnLayer(pcbnew.B_Cu):
            cx, cy = px(pad.GetPosition().x / 1e6, pad.GetPosition().y / 1e6)
            ix, iy = int(round(cx)), int(round(cy))
            a, b_ = comp[0][iy, ix], comp[1][iy, ix]
            if a and b_:
                union(a, n0 + b_)

def cluster_of(li, iy, ix):
    c = comp[li][iy, ix]
    if c == 0:
        return 0
    return find(c if li == 0 else n0 + c)

clusters = {}
for li in (0, 1):
    ys, xs = np.nonzero(same[li])
    for iy, ix in zip(ys, xs):
        clusters.setdefault(cluster_of(li, iy, ix), []).append((li, iy, ix))
print("clusters:", {k: len(v) for k, v in clusters.items()})
if len(clusters) < 2:
    print("already connected")
    sys.exit(0)

# choose goal = largest cluster
goal_id = max(clusters, key=lambda k: len(clusters[k]))
goal = np.zeros((2, NY, NX), dtype=bool)
for li, iy, ix in clusters[goal_id]:
    goal[li, iy, ix] = True

def astar(starts):
    pq = []
    dist = {}
    parentm = {}
    for s in starts:
        dist[s] = 0
        heapq.heappush(pq, (0, s))
    # heuristic: distance to goal bbox
    gys, gxs = np.nonzero(goal.any(axis=0))
    gy0, gy1, gx0, gx1 = gys.min(), gys.max(), gxs.min(), gxs.max()
    def h(li, iy, ix):
        dx = max(gx0 - ix, 0, ix - gx1)
        dy = max(gy0 - iy, 0, iy - gy1)
        return dx + dy
    found = None
    it = 0
    while pq:
        f, cur = heapq.heappop(pq)
        li, iy, ix = cur
        if goal[li, iy, ix] and cur not in startset:
            found = cur
            break
        it += 1
        d0 = dist[cur]
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ny, nx = iy + dy, ix + dx
            if ny < 0 or nx < 0 or ny >= NY or nx >= NX:
                continue
            nxt = (li, ny, nx)
            if not (free[li][ny, nx] or goal[li, ny, nx] or same[li][ny, nx]):
                continue
            if dx and dy:
                if not (free[li][iy, nx] or same[li][iy, nx]) or not (free[li][ny, ix] or same[li][ny, ix]):
                    continue
            nd = d0 + (1.414 if dx and dy else 1.0)
            if nd < dist.get(nxt, 1e18):
                dist[nxt] = nd
                parentm[nxt] = cur
                heapq.heappush(pq, (nd + h(*nxt), nxt))
        if via_free[iy, ix]:
            nxt = (1 - li, iy, ix)
            nd = d0 + 30
            if nd < dist.get(nxt, 1e18):
                dist[nxt] = nd
                parentm[nxt] = cur
                heapq.heappush(pq, (nd + h(*nxt), nxt))
    if not found:
        return None
    path = [found]
    while path[-1] in parentm:
        path.append(parentm[path[-1]])
    path.reverse()
    return path

results = []
for cid, cells in clusters.items():
    if cid == goal_id:
        continue
    starts = []
    startset = set()
    for li, iy, ix in cells:
        # start cells must be able to leave: allow any same-net cell
        s = (li, iy, ix)
        starts.append(s)
        startset.add(s)
    path = astar(starts)
    print("cluster", cid, "path", None if path is None else len(path))
    if path:
        results.append(path)

def to_mm(ix, iy):
    return (X0 + ix * STEP, Y0 + iy * STEP)

nets = board.FindNet(NET)
for path in results:
    # compress into segments
    pts = [(li, *to_mm(ix, iy)) for li, iy, ix in path]
    print("  start", pts[0], "end", pts[-1])
    segs = []
    vias = []
    i = 0
    while i < len(pts) - 1:
        li = pts[i][0]
        if pts[i + 1][0] != li:
            vias.append((pts[i][1], pts[i][2]))
            i += 1
            continue
        j = i + 1
        dx = pts[j][1] - pts[i][1]
        dy = pts[j][2] - pts[i][2]
        while j + 1 < len(pts) and pts[j + 1][0] == li:
            dx2 = pts[j + 1][1] - pts[j][1]
            dy2 = pts[j + 1][2] - pts[j][2]
            if abs(dx2 * dy - dy2 * dx) < 1e-9 and dx2 * dx + dy2 * dy > 0:
                j += 1
            else:
                break
        segs.append((li, pts[i][1], pts[i][2], pts[j][1], pts[j][2]))
        i = j
    for li, x1, y1, x2, y2 in segs:
        print(f"  seg L{li} ({x1:.3f},{y1:.3f})->({x2:.3f},{y2:.3f})")
    for x, y in vias:
        print(f"  via ({x:.3f},{y:.3f})")
    if DRY:
        continue
    for li, x1, y1, x2, y2 in segs:
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(float(x1)), pcbnew.FromMM(float(y1))))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(float(x2)), pcbnew.FromMM(float(y2))))
        t.SetWidth(pcbnew.FromMM(WIDTH))
        t.SetLayer(LAYERS[li])
        t.SetNet(nets)
        board.Add(t)
    for x, y in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y))))
        v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(VIA_D))
        v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetNet(nets)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        board.Add(v)

if not DRY and results:
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("saved")

if "--map" in sys.argv:
    # print ascii maps around a window: args --map x1 y1 x2 y2
    k = sys.argv.index("--map")
    wx1, wy1, wx2, wy2 = map(float, sys.argv[k+1:k+5])
    for li in (0, 1):
        print("LAYER", li)
        iy1, ix1 = int((wy1 - Y0) / STEP), int((wx1 - X0) / STEP)
        iy2, ix2 = int((wy2 - Y0) / STEP), int((wx2 - X0) / STEP)
        hdr = "       " + "".join(str(int((X0 + ix) )) [-1] if ix % 20 == 0 else " " for ix in range(ix1, ix2))
        print(hdr)
        for iy in range(iy1, iy2, 4):
            row = ""
            for ix in range(ix1, ix2, 2):
                if same[li][iy, ix]:
                    ch = "*"
                elif lab[li][iy, ix] == -1:
                    ch = "K"
                elif lab[li][iy, ix] != 0:
                    ch = "#"
                elif free[li][iy, ix]:
                    ch = "."
                else:
                    ch = ":"
                if via_free[iy, ix] and ch == ".":
                    ch = "o"
                row += ch
            print(f"{Y0 + iy*STEP:6.2f} " + row)
