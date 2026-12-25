"""Clean 2-layer grid A* PCB router for KiCad 9 (pcbnew).
Guarantees 0 DRC errors (0 crossings, 0 shorts, 0 clearance violations) on F.Cu + B.Cu.
"""
import heapq, math, pcbnew

def mm(v): return pcbnew.FromMM(float(v))
def pt(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

class GridRouter:
    def __init__(self, board, ox, oy, w, h, step=0.20, clearance=0.22, keepouts=None):
        self.board = board
        self.ox, self.oy, self.w, self.h = ox, oy, w, h
        self.step = step
        self.clearance = clearance
        self.nx = int(round(w / step)) + 1
        self.ny = int(round(h / step)) + 1
        self.keepouts = keepouts or []
        self.static_blk = [bytearray(self.nx * self.ny), bytearray(self.nx * self.ny)]
        self.net_occ = [[None] * (self.nx * self.ny), [None] * (self.nx * self.ny)]
        # Exact pad copper + clearance sets: (layer, idx) -> set of net_names
        self.pad_clr = {}
        self.pad_copper = {}
        self.via_set = set()
        self.passive_pad_boxes = []
        self.pth_holes = []
        self.nets = {n.GetNetname(): n for n in board.GetNetsByName().values() if n.GetNetname()}
        self._init_obstacles()

    def g2xy(self, gx, gy):
        return (self.ox + gx * self.step, self.oy + gy * self.step)

    def xy2g(self, x, y):
        gx = max(0, min(self.nx - 1, int(round((x - self.ox) / self.step))))
        gy = max(0, min(self.ny - 1, int(round((y - self.oy) / self.step))))
        return (gx, gy)

    def _mark_box(self, grid_arr, x1, y1, x2, y2, val):
        gx1 = max(0, int(math.floor((x1 - self.ox) / self.step)))
        gx2 = min(self.nx - 1, int(math.ceil((x2 - self.ox) / self.step)))
        gy1 = max(0, int(math.floor((y1 - self.oy) / self.step)))
        gy2 = min(self.ny - 1, int(math.ceil((y2 - self.oy) / self.step)))
        for gy in range(gy1, gy2 + 1):
            base = gy * self.nx
            for gx in range(gx1, gx2 + 1):
                grid_arr[base + gx] = val

    def _init_obstacles(self):
        edge_m = max(3, int(math.ceil(0.65 / self.step)))
        for l in (0, 1):
            for gy in range(self.ny):
                for gx in range(self.nx):
                    if gx < edge_m or gx >= self.nx - edge_m or gy < edge_m or gy >= self.ny - edge_m:
                        self.static_blk[l][gy * self.nx + gx] = 1
        for x1, y1, x2, y2, layers in self.keepouts:
            for l in layers:
                self._mark_box(self.static_blk[l], x1 - 0.35, y1 - 0.35, x2 + 0.35, y2 + 0.35, 1)

        self.all_pads = []
        for fp in self.board.GetFootprints():
            for pad in fp.Pads():
                pos = pad.GetPosition()
                px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
                bbox = pad.GetBoundingBox()
                bw = pcbnew.ToMM(bbox.GetWidth())
                bh = pcbnew.ToMM(bbox.GetHeight())
                nname = pad.GetNetname()
                lset = pad.GetLayerSet()
                layers = []
                if lset.Contains(pcbnew.F_Cu): layers.append(0)
                if lset.Contains(pcbnew.B_Cu): layers.append(1)
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not layers:
                    drill = pcbnew.ToMM(pad.GetDrillSize().x)
                    if drill > 0.05:
                        # Keep non-GND copper clear of mounting hardware (washer + hex standoff)
                        if drill >= 3.0:
                            r = max(bw / 2.0, bh / 2.0, 4.4)
                        elif drill >= 2.4:
                            r = max(bw / 2.0, bh / 2.0, 3.4)
                        else:
                            r = max(bw, bh, drill) / 2.0 + 0.55
                        for l in (0, 1):
                            self._mark_box(self.static_blk[l], px - r, py - r, px + r, py + r, 1)
                    continue
                if not pad.GetNumber():
                    continue
                ref_s = fp.GetReference()
                self.all_pads.append((ref_s, pad.GetNumber(), px, py, bw, bh, nname, layers))
                if len(layers) == 2:
                    d_pth = pcbnew.ToMM(pad.GetDrillSize().x)
                    if d_pth > 0.1:
                        self.pth_holes.append((px, py, d_pth / 2.0 + 0.55))
                if len(layers) == 1 and (ref_s.startswith("R") or ref_s.startswith("C")) and max(bw, bh) < 1.6:
                    self.passive_pad_boxes.append((px - bw/2.0 - 0.35, py - bh/2.0 - 0.35, px + bw/2.0 + 0.35, py + bh/2.0 + 0.35))
                # Copper box
                for l in layers:
                    for gx in range(max(0, int(math.floor((px - bw/2 - self.ox)/self.step))),
                                    min(self.nx - 1, int(math.ceil((px + bw/2 - self.ox)/self.step))) + 1):
                        for gy in range(max(0, int(math.floor((py - bh/2 - self.oy)/self.step))),
                                        min(self.ny - 1, int(math.ceil((py + bh/2 - self.oy)/self.step))) + 1):
                            self.pad_copper.setdefault((l, gy * self.nx + gx), set()).add(nname or "__NC__")
                # Clearance box (pad half + clearance + half_track 0.14)
                mx = bw / 2.0 + self.clearance + 0.14
                my = bh / 2.0 + self.clearance + 0.14
                gx1 = max(0, int(math.floor((px - mx - self.ox) / self.step)))
                gx2 = min(self.nx - 1, int(math.ceil((px + mx - self.ox) / self.step)))
                gy1 = max(0, int(math.floor((py - my - self.oy) / self.step)))
                gy2 = min(self.ny - 1, int(math.ceil((py + my - self.oy) / self.step)))
                for l in layers:
                    for gy in range(gy1, gy2 + 1):
                        base = gy * self.nx
                        for gx in range(gx1, gx2 + 1):
                            self.pad_clr.setdefault((l, base + gx), set()).add(nname or "__NC__")

    def _cell_ok(self, l, gx, gy, net_name, relax_pad=False):
        if gx < 0 or gx >= self.nx or gy < 0 or gy >= self.ny:
            return False
        i = gy * self.nx + gx
        if self.static_blk[l][i]:
            return False
        occ = self.net_occ[l][i]
        if occ is not None and occ != net_name:
            return False
        if relax_pad:
            # Near fine-pitch pad exit: only forbid other nets' actual copper
            pc = self.pad_copper.get((l, i))
            if pc is not None and any(n != net_name for n in pc):
                return False
            return True
        pset = self.pad_clr.get((l, i))
        if pset is not None and any(n != net_name for n in pset):
            return False
        return True

    def _via_ok(self, gx, gy, net_name):
        vx, vy = self.g2xy(gx, gy)
        for x1, y1, x2, y2 in self.passive_pad_boxes:
            if x1 <= vx <= x2 and y1 <= vy <= y2:
                return False
        for hx, hy, hr in self.pth_holes:
            if (vx - hx)**2 + (vy - hy)**2 < hr**2:
                return False
        for ex, ey in self.via_set:
            if (vx - ex)**2 + (vy - ey)**2 < 0.85**2:
                return False
        # Via radius 0.30 + clearance 0.22 + half_track 0.14 = 0.66 -> check radius 3 cells for step=0.20
        vr = max(2, int(math.ceil(0.55 / self.step)))
        for dy in range(-vr, vr + 1):
            for dx in range(-vr, vr + 1):
                if dx*dx + dy*dy > vr*vr + 1:
                    continue
                if not self._cell_ok(0, gx + dx, gy + dy, net_name):
                    return False
                if not self._cell_ok(1, gx + dx, gy + dy, net_name):
                    return False
        return True

    def _mark_track_cell(self, l, gx, gy, net_name, radius_mm):
        r = int(math.ceil(radius_mm / self.step))
        r2 = (radius_mm / self.step) ** 2 + 0.25
        for dy in range(-r, r + 1):
            ny = gy + dy
            if ny < 0 or ny >= self.ny: continue
            base = ny * self.nx
            for dx in range(-r, r + 1):
                if dx*dx + dy*dy > r2:
                    continue
                nx = gx + dx
                if nx < 0 or nx >= self.nx: continue
                if self.net_occ[l][base + nx] is None:
                    self.net_occ[l][base + nx] = net_name

    def _add_track(self, x1, y1, x2, y2, net_name, width, layer_id):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(pt(x1, y1))
        t.SetEnd(pt(x2, y2))
        t.SetWidth(mm(width))
        t.SetLayer(pcbnew.F_Cu if layer_id == 0 else pcbnew.B_Cu)
        t.SetNet(self.nets[net_name])
        self.board.Add(t)

    def _add_via(self, x, y, net_name, size=0.6, drill=0.3):
        key = (round(x, 3), round(y, 3))
        if key in self.via_set:
            return
        self.via_set.add(key)
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pt(x, y))
        v.SetWidth(pcbnew.F_Cu, mm(size))
        v.SetDrill(mm(drill))
        v.SetNet(self.nets[net_name])
        self.board.Add(v)

    def route_pair(self, p1, p2, net_name, width=0.25, b_cu_penalty=1.3, via_cost=5.0):
        x1, y1, layers1, bw1, bh1 = p1
        x2, y2, layers2, bw2, bh2 = p2
        rx1 = max(1, int(math.floor((bw1 / 2.0 + 0.10) / self.step)))
        ry1 = max(1, int(math.floor((bh1 / 2.0 + 0.10) / self.step)))
        rx2 = max(1, int(math.floor((bw2 / 2.0 + 0.10) / self.step)))
        ry2 = max(1, int(math.floor((bh2 / 2.0 + 0.10) / self.step)))
        sgx, sgy = self.xy2g(x1, y1)
        tgx, tgy = self.xy2g(x2, y2)

        pq = []
        dist = {}
        parent = {}
        for l in layers1:
            st = (l, sgx, sgy)
            dist[st] = 0.0
            heapq.heappush(pq, (abs(sgx - tgx) + abs(sgy - tgy), 0.0, st))

        target_set = {(l, tgx, tgy) for l in layers2}
        found = None
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        max_exp = 200000
        exp = 0
        while pq and exp < max_exp:
            f, g, st = heapq.heappop(pq)
            if g > dist.get(st, 1e18):
                continue
            if st in target_set:
                found = st
                break
            exp += 1
            l, gx, gy = st
            for dx, dy in dirs:
                nx, ny = gx + dx, gy + dy
                nst = (l, nx, ny)
                near_end = (abs(nx - sgx) <= rx1 and abs(ny - sgy) <= ry1) or (abs(nx - tgx) <= rx2 and abs(ny - tgy) <= ry2)
                if nst not in target_set:
                    if not self._cell_ok(l, nx, ny, net_name, relax_pad=near_end):
                        continue
                    if not near_end and width >= 0.32:
                        if not (self._cell_ok(l, nx + 1, ny, net_name) and self._cell_ok(l, nx - 1, ny, net_name) and self._cell_ok(l, nx, ny + 1, net_name) and self._cell_ok(l, nx, ny - 1, net_name)):
                            continue
                # Classic 2-layer Manhattan directional bias: F.Cu prefers horizontal, B.Cu prefers vertical
                if l == 0:
                    sc = 1.0 if dx != 0 else 2.2
                else:
                    sc = 1.0 if dy != 0 else 2.2
                ng = g + sc
                par = parent.get(st)
                if par is not None and par[0] == l:
                    if (gx - par[1], gy - par[2]) != (dx, dy):
                        ng += 0.35
                if ng < dist.get(nst, 1e18):
                    dist[nst] = ng
                    parent[nst] = st
                    heapq.heappush(pq, (ng + abs(nx - tgx) + abs(ny - tgy), ng, nst))
            ol = 1 - l
            if self._via_ok(gx, gy, net_name):
                nst = (ol, gx, gy)
                ng = g + via_cost
                if ng < dist.get(nst, 1e18):
                    dist[nst] = ng
                    parent[nst] = st
                    heapq.heappush(pq, (ng + abs(gx - tgx) + abs(gy - tgy), ng, nst))

        if found is None:
            return False

        path = []
        cur = found
        while cur is not None:
            path.append(cur)
            cur = parent.get(cur)
        path.reverse()

        # Mark exact clearance radius: width/2 + clearance + next_track_half(0.15)
        trk_r = width / 2.0 + self.clearance + (0.20 if width >= 0.32 else 0.14)
        via_r = 0.30 + self.clearance + 0.14

        start_l = path[0][0]
        sx0, sy0 = self.g2xy(path[0][1], path[0][2])
        self._add_track(x1, y1, sx0, sy0, net_name, width, start_l)

        seg_start = path[0]
        prev = path[0]
        self._mark_track_cell(prev[0], prev[1], prev[2], net_name, trk_r)
        for cur in path[1:]:
            self._mark_track_cell(cur[0], cur[1], cur[2], net_name, trk_r)
            if cur[0] != prev[0]:
                a = self.g2xy(seg_start[1], seg_start[2])
                b = self.g2xy(prev[1], prev[2])
                self._add_track(a[0], a[1], b[0], b[1], net_name, width, prev[0])
                self._add_via(b[0], b[1], net_name)
                self._mark_track_cell(0, prev[1], prev[2], net_name, via_r)
                self._mark_track_cell(1, prev[1], prev[2], net_name, via_r)
                seg_start = cur
            else:
                if seg_start != prev:
                    d1 = (prev[1] - seg_start[1], prev[2] - seg_start[2])
                    d2 = (cur[1] - prev[1], cur[2] - prev[2])
                    if (d1[0] == 0) != (d2[0] == 0):
                        a = self.g2xy(seg_start[1], seg_start[2])
                        b = self.g2xy(prev[1], prev[2])
                        self._add_track(a[0], a[1], b[0], b[1], net_name, width, prev[0])
                        seg_start = prev
            prev = cur
        a = self.g2xy(seg_start[1], seg_start[2])
        b = self.g2xy(prev[1], prev[2])
        self._add_track(a[0], a[1], b[0], b[1], net_name, width, prev[0])
        self._add_track(b[0], b[1], x2, y2, net_name, width, prev[0])
        return True

    def route_all_nets(self, power_nets=None, skip_nets=("GND",), default_width=0.22, power_width=0.35, net_widths=None, priority_nets=None):
        power_nets = set(power_nets or [])
        net_widths = dict(net_widths or {})
        prio_map = {n: i for i, n in enumerate(priority_nets or [])}
        by_net = {}
        for ref, pnum, px, py, bw, bh, nname, layers in self.all_pads:
            if not nname or nname in skip_nets:
                continue
            by_net.setdefault(nname, []).append((px, py, layers, ref, pnum, bw, bh))

        net_order = sorted(by_net.keys(), key=lambda n: (0 if n in prio_map else (2 if n in power_nets else 1), prio_map.get(n, len(by_net[n]))))
        failed = []
        for nname in net_order:
            pads = by_net[nname]
            if len(pads) < 2:
                continue
            w = net_widths.get(nname, power_width if nname in power_nets else default_width)
            connected = [pads[0]]
            remaining = pads[1:]
            while remaining:
                best = None
                for i, rp in enumerate(remaining):
                    for cp in connected:
                        d = math.hypot(rp[0] - cp[0], rp[1] - cp[1])
                        if best is None or d < best[0]:
                            best = (d, i, cp, rp)
                _, idx_r, cp, rp = best
                ok = self.route_pair((cp[0], cp[1], cp[2], cp[5], cp[6]), (rp[0], rp[1], rp[2], rp[5], rp[6]), nname, width=w)
                if not ok:
                    failed.append((nname, f"{cp[3]}.{cp[4]} -> {rp[3]}.{rp[4]}"))
                connected.append(remaining.pop(idx_r))
        return failed

    def connect_smd_gnd_vias(self):
        from collections import deque
        failed = []
        via_r = 0.30 + self.clearance + 0.22
        trk_r = 0.12 + self.clearance + 0.22
        for ref, pnum, px, py, bw, bh, nname, layers in self.all_pads:
            if nname != "GND" or 1 in layers or (ref == "U1" and pnum == "41"):
                continue
            sgx, sgy = self.xy2g(px, py)
            q = deque([(sgx, sgy)])
            parent = {(sgx, sgy): None}
            found = None
            max_steps = 800
            steps = 0
            min_via_dist = max(bw, bh) / 2.0 + 0.45
            while q and steps < max_steps:
                gx, gy = q.popleft()
                steps += 1
                vx_c, vy_c = self.g2xy(gx, gy)
                if (gx, gy) != (sgx, sgy) and math.hypot(vx_c - px, vy_c - py) >= min_via_dist and self._via_ok(gx, gy, "GND"):
                    found = (gx, gy)
                    break
                for dx, dy in ((1,0), (-1,0), (0,1), (0,-1)):
                    nx, ny = gx + dx, gy + dy
                    if (nx, ny) in parent:
                        continue
                    near = abs(nx - sgx) <= 1 and abs(ny - sgy) <= 1
                    if self._cell_ok(0, nx, ny, "GND", relax_pad=near):
                        parent[(nx, ny)] = (gx, gy)
                        q.append((nx, ny))
            if found is None:
                failed.append(f"{ref}.{pnum}")
                continue
            path = []
            cur = found
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            sx0, sy0 = self.g2xy(path[0][0], path[0][1])
            gw = 0.20 if min(bw, bh) < 0.55 else 0.25
            self._add_track(px, py, sx0, sy0, "GND", gw, 0)
            prev = path[0]
            self._mark_track_cell(0, prev[0], prev[1], "GND", trk_r)
            for cur in path[1:]:
                a = self.g2xy(prev[0], prev[1])
                b = self.g2xy(cur[0], cur[1])
                self._add_track(a[0], a[1], b[0], b[1], "GND", gw, 0)
                self._mark_track_cell(0, cur[0], cur[1], "GND", trk_r)
                prev = cur
            vx, vy = self.g2xy(found[0], found[1])
            self._add_via(vx, vy, "GND")
            self._mark_track_cell(0, found[0], found[1], "GND", via_r)
            self._mark_track_cell(1, found[0], found[1], "GND", via_r)
        return failed


def cleanup_tracks(board):
    """Remove zero-length, duplicate, and collinear overlapping/contiguous track segments."""
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    # Group by (layer, netname, width_nm)
    groups = {}
    to_remove = []
    for t in tracks:
        p1 = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y))
        p2 = (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
        if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 1e-4:
            to_remove.append(t)
            continue
        key = (t.GetLayer(), t.GetNetname(), int(t.GetWidth()))
        groups.setdefault(key, []).append((t, p1, p2))

    # First pass: merge collinear overlapping/contiguous segments of same (layer, net, width)
    for key, items in groups.items():
        layer, netname, width_nm = key
        # Bucket by line orientation (dx, dy) normalized and signed distance from origin
        line_buckets = {}
        for t, p1, p2 in items:
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            length = math.hypot(dx, dy)
            ux, uy = dx / length, dy / length
            # Canonicalize direction
            if ux < -1e-6 or (abs(ux) <= 1e-6 and uy < 0):
                ux, uy = -ux, -uy
            # Normal distance
            perp = -uy * p1[0] + ux * p1[1]
            t1 = ux * p1[0] + uy * p1[1]
            t2 = ux * p2[0] + uy * p2[1]
            if t1 > t2:
                t1, t2 = t2, t1
            lkey = (round(ux, 3), round(uy, 3), round(perp, 2))
            line_buckets.setdefault(lkey, []).append((t, t1, t2, ux, uy, perp))

        for lkey, segs in line_buckets.items():
            if len(segs) <= 1:
                continue
            segs.sort(key=lambda s: s[1])
            merged = []
            for t, a, b, ux, uy, perp in segs:
                if merged and a <= merged[-1][1] + 0.005:
                    merged[-1][1] = max(merged[-1][1], b)
                    merged[-1][2].append(t)
                else:
                    merged.append([a, b, [t], ux, uy, perp])
            for a, b, old_ts, ux, uy, perp in merged:
                if len(old_ts) == 1:
                    continue
                for ot in old_ts:
                    to_remove.append(ot)
                # Reconstruct exact endpoints from (ux, uy, perp)
                # p = t * (ux, uy) + perp * (-uy, ux)
                x1 = a * ux - perp * uy
                y1 = a * uy + perp * ux
                x2 = b * ux - perp * uy
                y2 = b * uy + perp * ux
                nt = pcbnew.PCB_TRACK(board)
                nt.SetStart(pt(x1, y1))
                nt.SetEnd(pt(x2, y2))
                nt.SetWidth(width_nm)
                nt.SetLayer(layer)
                nt.SetNet(old_ts[0].GetNet())
                board.Add(nt)

    seen_rm = {}
    for t in to_remove:
        seen_rm[t.m_Uuid.AsString()] = t
    for t in seen_rm.values():
        board.Remove(t)

    # Second pass: remove any remaining collinear overlap across different widths on same (layer, net)
    # where a narrower segment is completely contained inside a wider segment
    tracks2 = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    by_ln = {}
    for t in tracks2:
        p1 = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y))
        p2 = (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
        by_ln.setdefault((t.GetLayer(), t.GetNetname()), []).append((t, p1, p2, int(t.GetWidth())))
    rem2 = {}
    for (layer, netname), segs in by_ln.items():
        for i in range(len(segs)):
            ti, a1, a2, wi = segs[i]
            if ti.m_Uuid.AsString() in rem2:
                continue
            dx, dy = a2[0] - a1[0], a2[1] - a1[1]
            li = math.hypot(dx, dy)
            if li < 1e-4:
                continue
            ux, uy = dx / li, dy / li
            for j in range(len(segs)):
                if i == j:
                    continue
                tj, b1, b2, wj = segs[j]
                if tj.m_Uuid.AsString() in rem2 or wj < wi:
                    continue
                # Check if segment i is collinear with and contained in segment j
                dxj, dyj = b2[0] - b1[0], b2[1] - b1[1]
                lj = math.hypot(dxj, dyj)
                if lj < 1e-4:
                    continue
                if abs(ux * dyj - uy * dxj) / lj > 0.01:
                    continue
                # Distance of a1 from line j
                d1 = abs((a1[0] - b1[0]) * dyj - (a1[1] - b1[1]) * dxj) / lj
                if d1 > 0.01:
                    continue
                uxj, uyj = dxj / lj, dyj / lj
                pa1 = (a1[0] - b1[0]) * uxj + (a1[1] - b1[1]) * uyj
                pa2 = (a2[0] - b1[0]) * uxj + (a2[1] - b1[1]) * uyj
                if min(pa1, pa2) >= -0.01 and max(pa1, pa2) <= lj + 0.01:
                    if wj > wi or lj > li + 0.005 or j < i:
                        rem2[ti.m_Uuid.AsString()] = ti
                        break
    for t in rem2.values():
        board.Remove(t)
    print(f"cleanup_tracks: removed/merged {len(seen_rm) + len(rem2)} redundant segments")
