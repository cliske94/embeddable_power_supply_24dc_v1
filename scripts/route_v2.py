#!/usr/bin/env python3
"""Route the v2 additions (channel monitors and the network/logic domain) on hardware/eps24dc.kicad_pcb.

Run with KiCad's Python bindings between the two gen_pcb.py stages (scripts/build.sh does this):
    scripts/kipy.sh scripts/gen_pcb.py build
    scripts/kipy.sh scripts/route_v2.py
    scripts/kipy.sh scripts/gen_pcb.py fill

A small two-layer router written for this board (no external autorouter is used in this project): A* on a 0.25 mm grid,
8 directions plus vias, with negotiated congestion (PathFinder): nets may overlap during the iterations at a cost that grows
each round and with each cell's history, until no two nets overlap. If nets are left over, the script restarts from the
unrouted board with those nets first (up to 4 attempts).

Scope: only nets that touch a v2 part (reference 100 or higher); the v1 copper is a fixed obstacle. Ground and the v1 power
nets connect through the copper pours; every SMD ground pad of a v2 part (and v1 COM pads in the window without a nearby
via) first gets a short fan-out via, and the ground nets (LG_GND, COM1, COM2) are additionally joined as thin routed trees
so routed tracks cannot cut them into pockets. A ground piece the tree cannot reach is repaired: the link crossing the fewest
routed signals is found, those signals are ripped up and rerouted around the new link, and the board is restored exactly if
any of them fails. Item order is fixed (sorted), so with build.sh's PYTHONHASHSEED the result is reproducible. Keep-outs: the two isolation bands (rule areas, dilated by the item size), everything left of
x = 151.7 mm (modules, PE, mains), the v1 power pours on F.Cu, the bottom copper under the eFuse thermal pads, top copper under
the LQFP bodies, and vias in SMD pads. Clearance is the 0.2 mm board minimum plus 0.02 mm; KiCad DRC is the final check.

Debug options (environment): ROUTE_MAPDUMP=x0,y0,x1,y1 (obstacle maps as PNG), ROUTE_ONLY=net,... (route single nets, no
save), ROUTE_DEBUG=1 (conflict locations), ROUTE_ITERS (negotiation rounds, default 80).
"""
import os, sys, math, heapq, time, re
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'eps24dc.kicad_pcb')
OX, OY = 30.0, 30.0
G = 0.25                               # grid pitch, mm
X0, X1 = 151.0, 205.0                  # routing window (board-local mm)
CLR, MARGIN = 0.20, 0.02
W_SIG, W_PWR = 0.20, 0.40
VIA_D, VIA_HOLE = 0.6, 0.3
XMIN_COPPER = 151.7                    # nothing left of this (PE spine / modules); keeps SELV-PE >= 3 mm
VIA_COST, B_COST, DIAG = 8.0, 2.0, math.sqrt(2)
MM = pcbnew.FromMM; ToMM = pcbnew.ToMM
FL, BL = pcbnew.F_Cu, pcbnew.B_Cu
LAYERS = (FL, BL)

board = pcbnew.LoadBoard(PCB)        # always the freshly built, unrouted board (scripts/build.sh runs gen_pcb.py build first)
# KiCad orders footprints and tracks by UUID, which changes with every schematic regeneration: iterate in a fixed order
def FPS(): return sorted(board.GetFootprints(), key=lambda f: f.GetReference())
def TRK(): return sorted(board.GetTracks(), key=lambda t: (t.GetClass(), t.GetNetname(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
H = ToMM(board.GetBoardEdgesBoundingBox().GetHeight())
Y0, Y1 = 0.0, H
NX, NY = int(round((X1 - X0) / G)) + 1, int(round((Y1 - Y0) / G)) + 1
DY = 119.0                             # channel-2 offset (gen_pcb.py DY)

def cell(x, y): return int(round((x - X0) / G)), int(round((y - Y0) / G))
def ctr(i, j): return X0 + i * G, Y0 + j * G
def bl(p): return ToMM(p.x) - OX, ToMM(p.y) - OY            # board internal -> board-local mm
def V(x, y): return pcbnew.VECTOR2I(MM(x + OX), MM(y + OY))

# ------------------------------------------------------------------ occupancy maps
# one map per inflation: key 'w0.2' / 'w0.4' (track centre lines of that width) and 'via' (via centres).
# value per cell: 0 free, -1 blocked for everybody, >0 net code that owns it (passable for that net only).
INFL = {'w%.1f' % W_SIG: W_SIG / 2 + CLR + MARGIN, 'w%.1f' % W_PWR: W_PWR / 2 + CLR + MARGIN, 'via': VIA_D / 2 + CLR + MARGIN}
MAPS = {k: {L: [0] * (NX * NY) for L in LAYERS} for k in INFL}

def poly_points(ps):
    out = []
    for k in range(ps.OutlineCount()):
        o = ps.Outline(k)
        out.append([bl(o.CPoint(n)) for n in range(o.PointCount())])
    return out

def raster(polys):
    """cells (i, j) whose centres lie inside the polygons (even-odd scanline at the cell-centre rows; exact, no outline)"""
    cells = []
    for pts in polys:
        if len(pts) < 3: continue
        ys = [p[1] for p in pts]
        j0, j1 = max(0, int(math.ceil((min(ys) - Y0) / G))), min(NY - 1, int(math.floor((max(ys) - Y0) / G)))
        n = len(pts)
        for jj in range(j0, j1 + 1):
            y = Y0 + jj * G
            xs = []
            for k in range(n):
                (xa, ya), (xb, yb) = pts[k], pts[(k + 1) % n]
                if (ya <= y < yb) or (yb <= y < ya):
                    xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for a, b in zip(xs[0::2], xs[1::2]):
                i0 = max(0, int(math.floor((a - X0) / G)) + 1) if (a - X0) / G != int((a - X0) / G) else max(0, int((a - X0) / G))
                i1 = min(NX - 1, int(math.ceil((b - X0) / G)) - 1)
                for ii in range(i0, i1 + 1): cells.append((ii, jj))
    return cells

def dilate(cells, r):
    n = int(math.ceil(r / G)); offs = [(a, b) for a in range(-n, n + 1) for b in range(-n, n + 1) if (a * a + b * b) * G * G <= r * r + 1e-9]
    out = set()
    for i, j in cells:
        for a, b in offs:
            if 0 <= i + a < NX and 0 <= j + b < NY: out.add((i + a, j + b))
    return out

def mark(key, L, cells, owner):
    m = MAPS[key][L]
    for i, j in cells:
        k = j * NX + i
        cur = m[k]
        if cur == 0: m[k] = owner
        elif cur != owner: m[k] = -1

def item_polys(item, L, extra):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, L, MM(extra), MM(0.005), pcbnew.ERROR_OUTSIDE)
    return poly_points(ps)

def add_obstacle(item, owner):
    """rasterise an existing copper item (pad, track, via) into every map"""
    for L in LAYERS:
        if not item.IsOnLayer(L): continue
        for key, infl in INFL.items():
            mark(key, L, raster(item_polys(item, L, infl)), owner)

def add_area(polys, owner=-1, layers=LAYERS, keys=None):
    for L in layers:
        for key in (keys or INFL):
            mark(key, L, raster(polys), owner)

def shape_inflated(shape, d):
    ps = pcbnew.SHAPE_POLY_SET()
    shape.TransformShapeToPolygon(ps, pcbnew.Edge_Cuts, MM(d), MM(0.005), pcbnew.ERROR_OUTSIDE)
    return poly_points(ps)

t0 = time.time()
# window limits: nothing left of XMIN_COPPER, nothing within 0.5 mm of the outer board edge (edge cuts below add the rest)
for i in range(NX):
    for j in range(NY):
        x, y = ctr(i, j)
        if x < XMIN_COPPER or x > 204.5 - 0.0 or y < 0.5 or y > H - 0.5:
            for key in INFL:
                for L in LAYERS: MAPS[key][L][j * NX + i] = -1
# edge cuts (outline and the routed slots), inflated by 0.5 mm edge clearance + half width
for d in board.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        for key, infl in INFL.items():
            for L in LAYERS:
                mark(key, L, raster(shape_inflated(d, 0.5 + infl - CLR)), -1)
# copper: pads, tracks, vias
NET = {}            # net code -> name
for n, ni in board.GetNetsByNetcode().items(): NET[n] = ni.GetNetname()
for fp in FPS():
    for p in fp.Pads():
        add_obstacle(p, p.GetNetCode() if p.GetNetCode() > 0 else -1)
for t in TRK():
    add_obstacle(t, t.GetNetCode())
# rule areas: isolation gaps and mounting-hole keep-outs block tracks and vias
for z in board.Zones():
    if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()) and not z.GetZoneName().startswith('NO_POUR'):
        cs = raster(poly_points(z.Outline()))
        for key in INFL:            # dilate by the item's half-size so track/via edges stay outside the keep-out
            r = (VIA_D / 2 if key == 'via' else float(key[1:]) / 2) + 0.05 + G     # + one cell: rasterising drops the edge row
            for L in LAYERS: mark(key, L, dilate(cs, r), -1)
# no via inside or touching an SMD pad (via-in-pad would wick solder): block the via map around every SMD pad, own net too
for fp in FPS():
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            for i, j in raster(item_polys(p, FL, VIA_D / 2 + 0.05)):
                for L in LAYERS: MAPS['via'][L][j * NX + i] = -1
# v1 power pours on F.Cu (their nets are not routed; their copper must stay whole) and B.Cu under the eFuse thermal pads
POWER_POURS = re.compile(r'^(RAW|VIN|VOUT|VCC)[12]$')
for z in board.Zones():
    if not z.GetIsRuleArea() and POWER_POURS.match(z.GetZoneName()):
        add_area(poly_points(z.Outline()), layers=(FL,))
for ch in (1, 2):
    dy = (ch - 1) * DY
    add_area([[(170.0, 29.0 + dy), (175.6, 29.0 + dy), (175.6, 39.0 + dy), (170.0, 39.0 + dy)]], layers=(BL,))
print('maps built in %.1f s, grid %d x %d' % (time.time() - t0, NX, NY))
if os.environ.get('ROUTE_MAPDUMP'):
    from PIL import Image
    ax0, ay0, ax1, ay1 = [float(v) for v in os.environ['ROUTE_MAPDUMP'].split(',')]
    for key in ('w0.2', 'via'):
        for L, ln in ((FL, 'F'), (BL, 'B')):
            i0, j0 = cell(ax0, ay0); i1, j1 = cell(ax1, ay1); im = Image.new('RGB', (i1 - i0, j1 - j0))
            for j in range(j0, j1):
                for i in range(i0, i1):
                    v = MAPS[key][L][j * NX + i]
                    im.putpixel((i - i0, j - j0), (0, 0, 0) if v == 0 else (200, 40, 40) if v < 0 else ((v * 53) % 200 + 55, (v * 97) % 200 + 55, 255))
            im.resize((im.size[0] * 8, im.size[1] * 8), Image.NEAREST).save('/tmp/claude-1000/s/838185648269/scratchpad/map_%s_%s.png' % (key, ln))
    sys.exit(0)

# ------------------------------------------------------------------ helpers to commit copper
NEW_TRACKS = []
def commit_track(net, a, b, w, L):
    t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(w)); t.SetLayer(L)
    t.SetNetCode(net); board.Add(t); NEW_TRACKS.append(t)
    add_obstacle(t, net)
def commit_via(net, x, y):
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetDrill(MM(VIA_HOLE))
    try: v.SetWidth(MM(VIA_D))
    except TypeError: v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
    v.SetLayerPair(FL, BL); v.SetNetCode(net); board.Add(v); NEW_TRACKS.append(v)
    add_obstacle(v, net)

def free(key, L, i, j, net):
    if not (0 <= i < NX and 0 <= j < NY): return False
    v = MAPS[key][L][j * NX + i]
    return v == 0 or v == net

def is_v2(ref):
    m = re.match(r'[A-Z]+(\d+)$', ref)
    return bool(m) and int(m.group(1)) >= 100

# ------------------------------------------------------------------ ground fan-out
GND_NETS = {'/COM1', '/COM2', '/LG_GND'}
fan = 0; FAN_VIAS = []
for fp in FPS():
    v1 = not is_v2(fp.GetReference())
    for p in fp.Pads():
        if p.GetNetname() not in GND_NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
        if v1:      # v1 COM pads inside the routing window get a fan-out too, unless a via of their net is already close
            px_, py_ = bl(p.GetPosition())
            if px_ < XMIN_COPPER + 1.0 or any(t.GetClass() == 'PCB_VIA' and t.GetNetCode() == p.GetNetCode() and
                                              math.hypot(bl(t.GetPosition())[0] - px_, bl(t.GetPosition())[1] - py_) < 2.5
                                              for t in TRK()): continue
        net = p.GetNetCode(); px, py = bl(p.GetPosition())
        # outward direction: from the footprint centre through the pad, snapped to the pad's axis for IC pins
        cx, cy = bl(fp.GetPosition()); ux, uy = px - cx, py - cy
        if len(fp.Pads()) > 4:
            ux, uy = (math.copysign(1, ux), 0.0) if abs(ux) > abs(uy) else (0.0, math.copysign(1, uy))
        n0 = math.hypot(ux, uy) or 1.0; ux, uy = ux / n0, uy / n0
        base = math.atan2(uy, ux)
        tries = [(r, base) for r in (1.2, 1.5, 1.8, 2.2, 2.6)]
        if len(fp.Pads()) >= 16:        # LQFP without exposed pad: GND pins go inward to vias under the body first
            tries = [(r, base + math.pi) for r in (1.6, 1.9, 2.2)] + tries
        if len(fp.Pads()) <= 4:
            tries += [(r, base + s * k * math.pi / 8) for r in (1.0, 1.3, 1.7, 2.2) for k in range(1, 9) for s in (1, -1)]
        done = False
        for r, a in tries:
                vx, vy = px + r * math.cos(a), py + r * math.sin(a)
                i, j = cell(vx, vy); vx, vy = ctr(i, j)
                if not all(free('via', L, i, j, net) for L in LAYERS): continue
                if any(math.hypot(vx - ax, vy - ay) < VIA_D + 0.3 for ax, ay in FAN_VIAS): continue
                # stub from the pad centre to the via: every cell along it must be free for a 0.2 mm track on F.Cu
                n = int(max(abs(vx - px), abs(vy - py)) / (G / 2)) + 1
                if all(free('w%.1f' % W_SIG, FL, *cell(px + (vx - px) * s / n, py + (vy - py) * s / n), net) or
                       p.HitTest(V(px + (vx - px) * s / n, py + (vy - py) * s / n)) for s in range(n + 1)):
                    commit_track(net, (px, py), (vx, vy), 0.25, FL); commit_via(net, vx, vy); fan += 1; done = True
                    FAN_VIAS.append((vx, vy))
                    if os.environ.get('ROUTE_DEBUG'): print('  fan', fp.GetReference(), p.GetNumber(), round(vx, 2), round(vy, 2))
                    break
        if not done: print('  no fan-out via for', fp.GetReference(), p.GetNumber())
print('ground fan-out vias:', fan)
# no top copper under fine-pitch IC bodies (between the pin rows and the exposed pad): only free cells are blocked, so the
# pads themselves stay reachable
for fp in FPS():
    ps = [p for p in fp.Pads() if p.GetNumber() and p.GetNumber().isdigit() and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if len(ps) < 16: continue
    xs = [bl(p.GetPosition())[0] for p in ps]; ys = [bl(p.GetPosition())[1] for p in ps]
    x0, x1, y0, y1 = min(xs) + 0.55, max(xs) - 0.55, min(ys) + 0.55, max(ys) - 0.55
    if x1 <= x0 or y1 <= y0: continue
    for key in INFL:
        m = MAPS[key][FL]
        for i, j in raster([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]):
            if m[j * NX + i] == 0: m[j * NX + i] = -1

# ------------------------------------------------------------------ connections to route
SKIP = GND_NETS | {'/VCC1', '/VCC2', '/V1_RAW', '/V2_RAW'}
PWR = re.compile(r'/(LG_5V[AB]?|V[12]_AUX)$')          # 0.4 mm; the 3.3 V rails (< 200 mA) use 0.2 mm to reach 0.5 mm-pitch pins
nets = {}
for fp in FPS():
    for p in fp.Pads():
        nm = p.GetNetname()
        if not nm or nm.startswith('unconnected') or nm in SKIP: continue
        if is_v2(fp.GetReference()): nets.setdefault(nm, p.GetNetCode())
# channel 2: the fuse F201 takes the module voltage from a via placed inside the RAW2 pour
SPECIAL_VIAS = {'/V2_RAW': [(156.6, 40.5 + DY)]}
for nm, pts in SPECIAL_VIAS.items():
    code = board.FindNet(nm).GetNetCode()
    for x, y in pts: commit_via(code, x, y)
    nets[nm] = code

def groups_for(code):
    """connected groups of the net's existing copper (pads, tracks, vias), each a list of items"""
    items = [p for fp in FPS() for p in fp.Pads() if p.GetNetCode() == code]
    if NET[code] == '/V2_RAW':        # only the fuse pad and the pour via take part; the rest is joined by the pour
        items = [p for p in items if p.GetParentFootprint().GetReference() == 'F201']
    items += [t for t in TRK() if t.GetNetCode() == code and
              (NET[code] != '/V2_RAW' or t.GetClass() == 'PCB_VIA')]
    par = list(range(len(items)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def touch(a, b):
        for L in LAYERS:
            if a.IsOnLayer(L) and b.IsOnLayer(L):
                pa = pcbnew.SHAPE_POLY_SET(); a.TransformShapeToPolygon(pa, L, 0, MM(0.005), pcbnew.ERROR_INSIDE)
                pb = pcbnew.SHAPE_POLY_SET(); b.TransformShapeToPolygon(pb, L, 0, MM(0.005), pcbnew.ERROR_INSIDE)
                pa.BooleanIntersection(pb)
                if pa.OutlineCount(): return True
        return False
    for x in range(len(items)):
        for y in range(x + 1, len(items)):
            if f(x) != f(y) and touch(items[x], items[y]): par[f(x)] = f(y)
    gs = {}
    for k, it in enumerate(items): gs.setdefault(f(k), []).append(it)
    return list(gs.values())

def term_cells(items, w):
    """(layer, i, j) cells where a track of width w may end inside the group's copper"""
    out = set()
    for it in items:
        for L in LAYERS:
            if not it.IsOnLayer(L): continue
            cs = raster(item_polys(it, L, -w / 2 if it.GetClass() == 'PAD' else -0.01))
            if not cs and it.GetClass() == 'PAD':       # very narrow pad: its centre cell
                cs = [cell(*bl(it.GetPosition()))]
            for i, j in cs: out.add((0 if L == FL else 1, i, j))
    return out

# ------------------------------------------------------------------ negotiated-congestion routing (PathFinder)
# Fixed copper (v1, pads, fan-outs) is hard: MAPS. Routed v2 nets are soft: they may overlap during the iterations at a
# cost that grows each round (present congestion) and with the history of each cell, until no two nets overlap.
DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, DIAG), (1, -1, DIAG), (-1, 1, DIAG), (-1, -1, DIAG)]
KEYS = list(INFL)
SOFT = {k: [[0] * (NX * NY), [0] * (NX * NY)] for k in KEYS}      # number of routed nets covering each cell
HIST = [[0.0] * (NX * NY), [0.0] * (NX * NY)]
OWN = {}                                                          # net -> {(key, L): set(cell index)}
PRES = [0.0]

def capsule(a, b, r):
    """cell indices whose centres lie within r of segment a-b"""
    (xa, ya), (xb, yb) = a, b
    i0, i1 = max(0, int((min(xa, xb) - r - X0) / G)), min(NX - 1, int((max(xa, xb) + r - X0) / G) + 1)
    j0, j1 = max(0, int((min(ya, yb) - r - Y0) / G)), min(NY - 1, int((max(ya, yb) + r - Y0) / G) + 1)
    dx, dy = xb - xa, yb - ya; ll = dx * dx + dy * dy; r2 = r * r; out = []
    for jj in range(j0, j1 + 1):
        y = Y0 + jj * G
        for ii in range(i0, i1 + 1):
            x = X0 + ii * G
            t = 0.0 if ll == 0 else max(0.0, min(1.0, ((x - xa) * dx + (y - ya) * dy) / ll))
            ex, ey = x - xa - t * dx, y - ya - t * dy
            if ex * ex + ey * ey <= r2: out.append(jj * NX + ii)
    return out

def path_geometry(path, w):
    """tracks [(a, b, w, L)] and vias [(x, y)] for a grid path (merged straight runs)"""
    tracks, vias = [], []
    a = path[0]; d = None; run = None
    for b in path[1:]:
        if b[0] != a[0]:
            vias.append(ctr(a[1], a[2])); run = None; d = None; a = b; continue
        nd = (b[1] - a[1], b[2] - a[2])
        if run is not None and nd == d: run[1] = b
        else: run = [a, b]; tracks.append(run); d = nd
        a = b
    return [(ctr(p[1], p[2]), ctr(q[1], q[2]), w, p[0]) for p, q in tracks], vias

def soft_add(code, geo, sign):
    tracks, vias = geo
    own = OWN.setdefault(code, {})
    cells = {}
    for a, b, w, L in tracks:
        for key in KEYS:
            cells.setdefault((key, L), set()).update(capsule(a, b, w / 2 + INFL[key]))
    for x, y in vias:
        for key in KEYS:
            cs = capsule((x, y), (x, y), VIA_D / 2 + INFL[key])
            for L in (0, 1): cells.setdefault((key, L), set()).update(cs)
    for (key, L), cs in cells.items():
        m = SOFT[key][L]
        if sign > 0:
            new = cs - own.setdefault((key, L), set())
            for k in new: m[k] += 1
            own[(key, L)] |= new
    return cells

def soft_clear(code):
    for (key, L), cs in OWN.pop(code, {}).items():
        m = SOFT[key][L]
        for k in cs: m[k] -= 1

def others(code, key, L, k):
    v = SOFT[key][L][k]
    if v and k in OWN.get(code, {}).get((key, L), ()): v -= 1
    return v

def astar(code, w, src, dst, window):
    key = 'w%.1f' % w
    hard = (MAPS[key][FL], MAPS[key][BL]); hv = (MAPS['via'][FL], MAPS['via'][BL])
    soft = SOFT[key]; sv = SOFT['via']; own = OWN.get(code, {})
    ownk = (own.get((key, 0), set()), own.get((key, 1), set())); ownv = (own.get(('via', 0), set()), own.get(('via', 1), set()))
    pres = PRES[0]
    ia, ja, ib, jb = window
    tx = [c[1] for c in dst]; ty = [c[2] for c in dst]
    ti0, ti1, tj0, tj1 = min(tx), max(tx), min(ty), max(ty)
    def hfun(i, j):
        di = max(ti0 - i, 0, i - ti1); dj = max(tj0 - j, 0, j - tj1)
        return (max(di, dj) - min(di, dj)) + DIAG * min(di, dj)
    def ok(L, i, j):
        if not (ia <= i <= ib and ja <= j <= jb): return False
        v = hard[L][j * NX + i]
        return v == 0 or v == code
    def ccost(L, k):
        o = soft[L][k] - (1 if k in ownk[L] else 0)
        return (1.0 + HIST[L][k]) * (1.0 + pres * o)
    best = {}; prev = {}; pq = []
    for s in src:
        best[s] = 0.0; heapq.heappush(pq, (hfun(s[1], s[2]), 0.0, s))
    while pq:
        f, g, s = heapq.heappop(pq)
        if g > best.get(s, 1e18): continue
        if s in dst:
            path = [s]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path[::-1]
        L, i, j = s
        lc = B_COST if L == 1 else 1.0
        for di, dj, c in DIRS:
            ni, nj = i + di, j + dj
            n = (L, ni, nj)
            if not (ok(L, ni, nj) or n in dst): continue
            if di and dj and not (ok(L, i + di, j) and ok(L, i, j + dj)): continue
            ng = g + c * lc * ccost(L, nj * NX + ni)
            if ng < best.get(n, 1e18):
                best[n] = ng; prev[n] = s; heapq.heappush(pq, (ng + hfun(ni, nj), ng, n))
        k = j * NX + i
        if all(hv[x][k] == 0 or hv[x][k] == code for x in (0, 1)):
            o = sum(sv[x][k] - (1 if k in ownv[x] else 0) for x in (0, 1))
            n = (1 - L, i, j)
            ng = g + VIA_COST * (1.0 + HIST[0][k] + HIST[1][k]) * (1.0 + pres * o)
            if ng < best.get(n, 1e18):
                best[n] = ng; prev[n] = s; heapq.heappush(pq, (ng + hfun(i, j), ng, n))
    return None

# order: high-speed and analogue first (MDI, crystal, IMON), then short nets, wide power nets last
PRIORITY = ['/LG_TXP', '/LG_TXN', '/LG_RXP', '/LG_RXN', '/LG_RDP', '/LG_RDN', '/LG_TCT', '/LG_RCT', '/LG_XI', '/LG_XO',
            '/LG_TOCAP', '/LG_1V2', '/LG_EXRES', '/V1_IMON', '/V2_IMON', '/V1_SHDN', '/V2_SHDN']
def span(code):
    xs = []; ys = []
    for fp in FPS():
        for p in fp.Pads():
            if p.GetNetCode() == code:
                x, y = bl(p.GetPosition()); xs.append(x); ys.append(y)
    return (max(xs) - min(xs) + max(ys) - min(ys)) if xs else 0
FIRST = [n for n in os.environ.get('ROUTE_FIRST', '').split(',') if n]
order = sorted(nets, key=lambda n: (0 if n in FIRST else 1, FIRST.index(n) if n in FIRST else 0,
                                    0 if n in PRIORITY else 1, PRIORITY.index(n) if n in PRIORITY else 0,
                                    1 if PWR.search(n) else 0, span(nets[n])))
WIDTH = {nm: (W_PWR if PWR.search(nm) else W_SIG) for nm in order}
TERMS = {}
for nm in order:
    gs = groups_for(nets[nm])
    if len(gs) >= 2: TERMS[nm] = [term_cells(g, WIDTH[nm]) for g in gs]

def route_net(nm, margin):
    code = nets[nm]; w = WIDTH[nm]
    tree = set(TERMS[nm][0]); rest = [set(t) for t in TERMS[nm][1:]]; paths = []
    while rest:
        dst = set().union(*rest)
        allc = list(tree) + list(dst)
        win = (max(0, min(c[1] for c in allc) - margin), max(0, min(c[2] for c in allc) - margin),
               min(NX - 1, max(c[1] for c in allc) + margin), min(NY - 1, max(c[2] for c in allc) + margin))
        path = astar(code, w, tree, dst, win)
        if path is None: return None, len(rest)
        paths.append(path)
        hit = path[-1]
        k = next(n for n, r in enumerate(rest) if hit in r)
        tree |= rest.pop(k); tree |= set(path)
    return paths, 0

def centre_cells(nm, paths):
    """(key, L, k) of the cells the net's centre lines and via centres occupy"""
    key = 'w%.1f' % WIDTH[nm]; out = set()
    for path in paths:
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                k = a[2] * NX + a[1]; out.add(('via', 0, k)); out.add(('via', 1, k))
        for L, i, j in path: out.add((key, L, j * NX + i))
    return out

def commit_path(code, w, path):
    segs = []
    a = path[0]; d = None
    for b in path[1:]:
        if b[0] != a[0] and (b[1], b[2]) == (a[1], a[2]):         # via
            commit_via(code, *ctr(a[1], a[2])); a = b; d = None; segs.append(None); continue
        nd = (b[1] - a[1], b[2] - a[2])
        if segs and segs[-1] is not None and nd == d:
            segs[-1][1] = b
        else:
            segs.append([a, b]); d = nd
        a = b
    for s in segs:
        if s is None: continue
        p, q = s
        if p[1:] != q[1:]:
            commit_track(code, ctr(p[1], p[2]), ctr(q[1], q[2]), w, FL if p[0] == 0 else BL)

ROUTES = {}; UNROUTABLE = {}; HISTORY = []
LGCODE = board.FindNet('/LG_GND').GetNetCode()
if os.environ.get('ROUTE_ONLY'):
    for nm in os.environ['ROUTE_ONLY'].split(','):
        for t in TERMS.get(nm, []):
            print(nm, 'group', sorted((L, round(ctr(i, j)[0], 2), round(ctr(i, j)[1], 2), MAPS['w0.2'][(FL, BL)[L]][j * NX + i]) for L, i, j in t)[:6])
        print(nm, 'route:', route_net(nm, 100)[1] if nm in TERMS else 'no terms')
    sys.exit(0)
MAXIT = int(os.environ.get('ROUTE_ITERS', '80'))
todo = [n for n in order if n in TERMS]
t1 = time.time()
for it in range(1, MAXIT + 1):
    PRES[0] = min(60.0, 0.5 * (1.6 ** (it - 1)))
    margin = 60 if it < 4 else 100
    for nm in todo:
        code = nets[nm]; soft_clear(code); ROUTES.pop(nm, None)
        paths, nfail = route_net(nm, margin)
        if paths is None:
            if nm not in UNROUTABLE: print('   unroutable at iteration %d: %s' % (it, nm))
            UNROUTABLE[nm] = nfail; continue
        UNROUTABLE.pop(nm, None)
        ROUTES[nm] = paths
        geo = ([], [])
        for pth in paths:
            t, v = path_geometry(pth, WIDTH[nm]); geo[0].extend(t); geo[1].extend(v)
        soft_add(code, geo, +1)
    # conflicts: a net whose centre cells lie in another routed net's clearance area
    bad = []
    for nm, paths in ROUTES.items():
        code = nets[nm]
        lgown = OWN.get(LGCODE, {}) if nm != '/LG_GND' else {}
        over = [(key, L, k) for key, L, k in centre_cells(nm, paths)
                if others(code, key, L, k) - (1 if k in lgown.get((key, L), ()) else 0) > 0]     # a signal on LG_GND: LG_GND moves
        if over:
            bad.append(nm)
            if os.environ.get('ROUTE_DEBUG') and it == MAXIT:
                xs = [X0 + (k % NX) * G for _, _, k in over]; ys = [Y0 + (k // NX) * G for _, _, k in over]
                print('    %-12s %3d cells around (%.1f, %.1f) layers %s' % (nm, len(over), sum(xs) / len(xs), sum(ys) / len(ys), sorted({L for _, L, _ in over})))
            for key, L, k in over: HIST[L][k] += 0.4
    print('iteration %2d: %3d nets in conflict, %d unroutable (pres %.1f, %.0f s)' % (it, len(bad), len(UNROUTABLE), PRES[0], time.time() - t1))
    sys.stdout.flush()
    if not bad: break
    # reroute the conflicting nets and their neighbours on the next round
    HISTORY.append(len(bad))
    stalled = len(HISTORY) >= 4 and min(HISTORY[-4:]) >= min(HISTORY[:-4] or [10 ** 6])
    if stalled:                 # stuck: rip up everything and route again with the accumulated history costs
        todo = [n for n in order if n in TERMS]; HISTORY.clear()
    else:
        todo = [n for n in order if n in bad or n in UNROUTABLE]

failed = dict(UNROUTABLE)
for nm in bad if bad else []:
    if nm == '/LG_GND': ROUTES.pop(nm, None); continue          # falls back to the post-routing tree below
    failed[nm] = len(TERMS[nm]) - 1; ROUTES.pop(nm, None)
failed.pop('/LG_GND', None)
BASE = {k: {L: list(m[L]) for L in LAYERS} for k, m in MAPS.items()}; NBASE = len(NEW_TRACKS)   # fixed copper only
for nm, paths in ROUTES.items():
    for pth in paths: commit_path(nets[nm], WIDTH[nm], pth)

# ground nets as routed trees as well: the pours alone can be cut into pockets by the routed tracks, so every LG_GND
# pad / fan-out via, and every COM pad inside the routing window, is joined by copper here (thin tracks merge into the pours
# afterwards). Pieces that cannot be reached are left to the pours and reported by DRC.
def rebuild_maps():
    for k in MAPS:
        for L in LAYERS: MAPS[k][L][:] = BASE[k][L]
    for t in NEW_TRACKS[NBASE:]: add_obstacle(t, t.GetNetCode())

def snapshot(t):
    if t.GetClass() == 'PCB_VIA': return ('v', t.GetNetCode(), bl(t.GetPosition()))
    return ('t', t.GetNetCode(), bl(t.GetStart()), bl(t.GetEnd()), pcbnew.ToMM(t.GetWidth()), t.GetLayer())

def restore(snap):
    if snap[0] == 'v': commit_via(snap[1], *snap[2])
    else: commit_track(snap[1], snap[2], snap[3], snap[4], snap[5])

def drop(items):
    ids = {id(t) for t in items}
    for t in items: board.Remove(t)
    NEW_TRACKS[:] = [t for t in NEW_TRACKS if id(t) not in ids]

def repair_link(gcode, piece, gtree):
    global MAPS
    live = MAPS; MAPS = BASE; PRES[0] = 50.0           # fixed copper hard, routed signals soft and expensive
    path = astar(gcode, W_SIG, piece, gtree, (0, 0, NX - 1, NY - 1))
    MAPS = live; PRES[0] = 0.0
    if path is None: return 'no path through the fixed copper'
    hit = set()
    for n, (L, i, j) in enumerate(path):
        via = (n + 1 < len(path) and path[n + 1][0] != L) or (n > 0 and path[n - 1][0] != L)
        r = MM((VIA_D if via else W_SIG) / 2 + CLR)
        pt = V(*ctr(i, j))
        for t in NEW_TRACKS[NBASE:]:
            c = t.GetNetCode()
            if c != gcode and c not in hit and (via or t.IsOnLayer((FL, BL)[L])) and t.HitTest(pt, r): hit.add(c)
    names = sorted(NET[c] for c in hit if NET.get(c) in ROUTES)
    if len(names) != len(hit): return 'link would cross a ground link of another net'
    if len(names) > 3: return 'link would cross %d signals, left alone' % len(names)
    old = [t for t in NEW_TRACKS[NBASE:] if NET.get(t.GetNetCode()) in names]
    saved = [snapshot(t) for t in old]; mark0 = len(NEW_TRACKS) - len(old)
    drop(old); rebuild_maps()
    ok = True
    link = astar(gcode, W_SIG, piece, gtree, (0, 0, NX - 1, NY - 1))
    if link is None: ok = False
    else:
        commit_path(gcode, W_SIG, link); newp = {}
        for nm in names:
            paths_, _ = route_net(nm, 400)
            if paths_ is None: ok = False; break
            for pth in paths_: commit_path(nets[nm], WIDTH[nm], pth)
            newp[nm] = paths_
    if not ok:                                          # restore exactly what was there
        drop(NEW_TRACKS[mark0:])
        for sn in saved: restore(sn)
        rebuild_maps()
        return 'rerouting %s failed, restored' % ', '.join(names)
    ROUTES.update(newp)
    return 'joined (rerouted %s)' % (', '.join(names) or 'nothing')

PRES[0] = 0.0
for gname in ([] if '/LG_GND' in ROUTES else ['/LG_GND']) + ['/COM1', '/COM2']:
    gcode = board.FindNet(gname).GetNetCode(); NET[gcode] = gname
    gterms = [t for t in (term_cells(g, W_SIG) for g in groups_for(gcode)) if t]
    if not gterms: continue
    gterms.sort(key=len, reverse=True)
    gtree = set(gterms[0]); grest = [set(t) for t in gterms[1:]]; glinks = 0
    while grest:
        path = astar(gcode, W_SIG, gtree, set().union(*grest), (0, 0, NX - 1, NY - 1))
        if path is None: break
        commit_path(gcode, W_SIG, path); glinks += 1
        k = next(n for n, r in enumerate(grest) if path[-1] in r)
        gtree |= grest.pop(k); gtree |= set(path)
    print('%s tree: %d of %d pieces joined (%d left to the pours)' % (gname, glinks, len(gterms) - 1, len(grest)))
    # repair, for pieces the tree could not reach (routed signals closed them in): the link that crosses the fewest routed
    # signals is found, those signals are ripped up, the link is laid and the signals are routed again. If any of them
    # fails, the board is restored exactly, so the repair never makes the result worse.
    for piece in grest:
        res = repair_link(gcode, piece, gtree)
        print('  %s repair: %s' % (gname, res))
        if res.startswith('joined'): gtree |= piece
# remove vias left connected on one layer only (e.g. a pre-placed escape via the route joined on the top layer)
def _touch(v, L):
    pos = v.GetPosition()
    for t in TRK():
        if t is v or t.GetNetCode() != v.GetNetCode() or t.GetClass() == 'PCB_VIA' or t.GetLayer() != L: continue
        if (t.GetStart() - pos).EuclideanNorm() < v.GetWidth(L) / 2 or (t.GetEnd() - pos).EuclideanNorm() < v.GetWidth(L) / 2: return True
    for fp in FPS():
        for p in fp.Pads():
            if p.GetNetCode() == v.GetNetCode() and p.IsOnLayer(L) and p.HitTest(pos): return True
    return False
removed = 0
CHECK = set(ROUTES) | {'/V1_IMON', '/V2_IMON', '/V1_SHDN', '/V2_SHDN'}
NEWV = {x.m_Uuid.AsString() for x in NEW_TRACKS if x.GetClass() == 'PCB_VIA'}       # router-made vias always join both layers
for v in [t for t in TRK() if t.GetClass() == 'PCB_VIA' and NET.get(t.GetNetCode()) in CHECK and NET.get(t.GetNetCode()) != '/V2_RAW'
          and t.m_Uuid.AsString() not in NEWV]:
    if not (_touch(v, FL) and _touch(v, BL)):
        board.Remove(v); removed += 1
print('one-sided vias removed:', removed)
print('routed %d nets in %.1f s; failed: %s' % (len(ROUTES), time.time() - t1, failed or 'none'))
ATTEMPT = int(os.environ.get('ROUTE_ATTEMPT', '1'))
if failed and ATTEMPT < 4:          # retry from the unrouted board, the failed nets first, with a different hash seed
    print('attempt %d left %d connections; retrying with %s first' % (ATTEMPT, sum(failed.values()), ','.join(failed)))
    sys.stdout.flush()
    env = dict(os.environ, ROUTE_ATTEMPT=str(ATTEMPT + 1), PYTHONHASHSEED=str(ATTEMPT),
               ROUTE_FIRST=','.join(list(failed) + [n for n in FIRST if n not in failed]))
    os.execve(sys.executable, [sys.executable, os.path.abspath(__file__)], env)
pcbnew.SaveBoard(PCB, board)
print('board written with %d new tracks/vias' % len(NEW_TRACKS))
if failed: print('UNROUTED connections remain:', sum(failed.values())); sys.exit(2)
print('all v2 connections routed')
