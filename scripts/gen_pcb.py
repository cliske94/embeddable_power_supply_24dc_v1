#!/usr/bin/env python3
"""Generate hardware/eps24dc.kicad_pcb (and the board part of eps24dc.kicad_pro + eps24dc.kicad_dru).

Run with KiCad's Python bindings:  scripts/kipy.sh scripts/gen_pcb.py
Needs hardware/schematic/eps24dc.net (kicad-cli sch export netlist), written by scripts/build.sh.

Board: 205 x 126 mm, 2 layers, 2 oz (70 um) outer copper, FR-4 1.6 mm.
  x   0..44   AC input (mains)              -> netclass Mains (L_IN, L_F, N_IN) and PE
  x  46..148  PS1 (y 5..56) / PS2 (y 70..121) Mean Well LOP-300-24 on M3 standoffs; no copper under them except FG pads
  x 151..205  channel 1 (y 0..60, SELV S1) and channel 2 (y 66..126, SELV S2), separated by a 2 mm routed slot
PE runs along the top edge, between the modules and along the bottom edge, joined by a spine at x = 40
that separates the mains strip from the module area.
Channel 2 is channel 1 translated by DY; nothing is shared between them.
All dimensions in mm, board-local (origin top-left); written to the file with an offset (OX, OY).
"""
import os, re, sys, json, math
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.join(ROOT, 'hardware')
FPLIB = '/snap/kicad/current/usr/share/kicad/footprints/'
PROJLIB = os.path.join(HW, 'footprints', 'eps24.pretty')
PCB = os.path.join(HW, 'eps24dc.kicad_pcb')
OX, OY = 30.0, 30.0
W, H = 205.0, 126.0
DY = 65.0                        # channel 2 offset
MM = pcbnew.FromMM
# Two passes, each in a fresh process: 'build' writes the board, .kicad_pro and .kicad_dru; 'fill' reloads them (so the
# net classes and isolation rules are active), fills the zones, adds COM stitching vias, refills and saves.
STAGE = sys.argv[1] if len(sys.argv) > 1 else 'build'

def V(x, y): return pcbnew.VECTOR2I(MM(x + OX), MM(y + OY))

# ------------------------------------------------------------------ rules (also written to .kicad_pro / .kicad_dru)
CLR = 0.20          # default copper clearance (HTSSOP pad gap is 0.2 mm; check fab capability for 2 oz)
W_SIG = 0.25
W_MAINS = 2.5
W_PE = 3.5
VIA_D, VIA_HOLE = 0.6, 0.3
EDGE = 0.5
# isolation floors come from the insulation-coordination script (scripts/isolation_calcs.py)
ISO = json.load(open(os.path.join(ROOT, 'calculations', 'isolation_values.json')))['design']

# ------------------------------------------------------------------ netlist
def sexp(t):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', t); st = [[]]
    for k in toks:
        if k == '(': st.append([])
        elif k == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(k[1:-1] if k[0] == '"' else k)
    return st[0][0]
def find(n, key): return [c for c in n if isinstance(c, list) and c and c[0] == key]
def get(n, key):
    f = find(n, key); return f[0] if f else None
NET = sexp(open(os.path.join(HW, 'schematic', 'eps24dc.net')).read())
COMPS = {}
for c in find(get(NET, 'components'), 'comp'):
    COMPS[get(c, 'ref')[1]] = dict(fp=get(c, 'footprint')[1], val=get(c, 'value')[1], ts=get(c, 'tstamps')[1])
PADNET = {}
NETNAMES = []
for n in find(get(NET, 'nets'), 'net'):
    name = get(n, 'name')[1]; NETNAMES.append(name)
    for x in find(n, 'node'): PADNET[(get(x, 'ref')[1], get(x, 'pin')[1])] = name

# ------------------------------------------------------------------ board
board = pcbnew.CreateEmptyBoard()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(1.6))
NETS = {}
for name in NETNAMES:
    ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); NETS[name] = ni
def net(name):
    n = name if name.startswith('/') or name.startswith('unconnected') else '/' + name
    return board.FindNet(n)

# ------------------------------------------------------------------ placement
REF = {1: dict(J_MOD='J4', C_IN='C2', Q_B='Q1', Q_P='Q2', U='U1', R_UV1='R1', R_UV2='R2', R_UV3='R3', R_ILIM='R4', C_DVDT='C3',
               R_MODE='R9', R_PG1='R5', R_PG2='R6', R_FLT='R7', D_FLT='D1', C_EO='C6', L='L1', C_BULK='C4', C_HF='C5', D_TVS='D2',
               R_ON='R8', D_ON='D3', J_OUT='J5'),
       2: dict(J_MOD='J6', C_IN='C7', Q_B='Q3', Q_P='Q4', U='U2', R_UV1='R11', R_UV2='R12', R_UV3='R13', R_ILIM='R14', C_DVDT='C8',
               R_MODE='R19', R_PG1='R15', R_PG2='R16', R_FLT='R17', D_FLT='D4', C_EO='C11', L='L2', C_BULK='C9', C_HF='C10', D_TVS='D5',
               R_ON='R18', D_ON='D6', J_OUT='J7')}
# channel-1 placement by role: (x, y, rotation)
CH_PLACE = dict(J_MOD=(153.0, 38.0, 90), C_IN=(160.5, 28.5, 90), Q_B=(165.0, 31.4, 0), Q_P=(160.5, 34.0, 0), U=(172.5, 34.0, 0),
                C_DVDT=(168.3, 40.5, 270), R_UV3=(166.8, 40.5, 270), R_UV2=(165.3, 40.5, 90), R_UV1=(163.0, 40.5, 90),
                R_FLT=(167.5, 28.3, 0), D_FLT=(170.5, 28.3, 180), C_EO=(177.8, 29.2, 0), L=(189.0, 30.0, 270),
                R_ILIM=(176.3, 40.5, 270), R_MODE=(177.8, 40.5, 270), R_PG2=(179.3, 40.5, 270), R_PG1=(180.8, 40.5, 90),
                R_ON=(182.3, 40.5, 90), D_ON=(182.3, 37.4, 270), C_HF=(184.2, 42.5, 270), D_TVS=(188.75, 44.0, 270),
                J_OUT=(197.5, 40.5, 270), C_BULK=(180.0, 52.0, 180))
PLACE = {'J1': (6.5, 35.0, 90), 'F1': (6.5, 50.0, 270), 'J2': (21.0, 38.0, 0), 'RV1': (21.0, 52.0, 0), 'C1': (21.0, 68.0, 0),
         'J3': (21.0, 88.0, 0), 'PS1': (46.0, 5.0, 0), 'PS2': (46.0, 70.0, 0),
         'H1': (5.0, 5.0, 0), 'H2': (200.0, 5.0, 0), 'H3': (200.0, 121.0, 0), 'H4': (5.0, 121.0, 0)}
for ch in (1, 2):
    for role, (x, y, a) in CH_PLACE.items():
        PLACE[REF[ch][role]] = (x, y + (ch - 1) * DY, a)

FP = {}
for ref, c in sorted(COMPS.items()):
    lib, name = c['fp'].split(':')
    path = PROJLIB if lib == 'eps24' else FPLIB + lib + '.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    assert fp, c['fp']
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(c['val'])
    fp.SetPath(pcbnew.KIID_PATH('/' + c['ts']))
    x, y, a = PLACE[ref]
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(a)
    for p in fp.Pads():
        nn = PADNET.get((ref, p.GetNumber()))
        if nn: p.SetNet(NETS[nn])
    fp.Value().SetVisible(False)
    small = fp.GetFPID().GetLibItemName().wx_str().split('_')[0] in ('R', 'C', 'LED', 'SOT-23') or ref.startswith('D')
    if small and ref not in ('C4', 'C9'):     # dense 0603/1206/SOT rows: designators go to the assembly (Fab) layer
        fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); fp.Reference().SetTextThickness(MM(0.12))
    board.Add(fp); FP[ref] = fp
missing = set(COMPS) - set(PLACE); assert not missing, missing
# designator positions where the footprint default collides with neighbouring silkscreen
REFPOS = {'J1': (12.0, 11.3), 'F1': (2.2, 66.0, 90)}
for ch in (1, 2):
    dy = (ch - 1) * DY
    REFPOS[REF[ch]['J_MOD']] = (157.5, 42.5 + dy);
for ref, pos in REFPOS.items():
    FP[ref].Reference().SetPosition(V(pos[0], pos[1]))
    if len(pos) > 2: FP[ref].Reference().SetTextAngleDegrees(pos[2])

def P(ref, num):
    """board-local position of pad num of ref"""
    p = FP[ref].FindPadByNumber(num).GetPosition()
    return (pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY)

# ------------------------------------------------------------------ copper helpers
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
def track(netname, pts, w=W_SIG, layer='F'):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(w))
        t.SetLayer(LAY[layer]); t.SetNet(net(netname)); board.Add(t)
def via(netname, x, y, d=VIA_D, hole=VIA_HOLE):
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetDrill(MM(hole))
    try: v.SetWidth(MM(d))
    except TypeError: v.SetWidth(pcbnew.F_Cu, MM(d))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net(netname)); board.Add(v); return v
def zone(netname, layer, pts, prio=0, name=None, min_w=0.25, clearance=None):
    z = pcbnew.ZONE(board); z.SetLayer(LAY[layer]); z.SetNet(net(netname))
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(MM(x + OX), MM(y + OY))
    z.SetAssignedPriority(prio); z.SetMinThickness(MM(min_w))
    z.SetLocalClearance(MM(clearance if clearance is not None else CLR))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if name: z.SetZoneName(name)
    board.Add(z); return z
def keepout(x, y, r, name):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for k in range(32):
        t = 2 * math.pi * k / 32; ol.Append(MM(x + OX + r * math.cos(t)), MM(y + OY + r * math.sin(t)))
    z.SetZoneName(name); board.Add(z)
def edge_line(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b))
    s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s)
def edge_arc(c, start, angle):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(*c)); s.SetStart(V(*start))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
def slot(x0, x1, yc, w):
    """stadium-shaped routed slot, horizontal"""
    r = w / 2
    edge_line((x0, yc - r), (x1, yc - r)); edge_line((x0, yc + r), (x1, yc + r))
    edge_arc((x1, yc), (x1, yc - r), 180); edge_arc((x0, yc), (x0, yc + r), 180)
def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, angle=0, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(angle); board.Add(t)

# ------------------------------------------------------------------ outline, slot, keepouts
for a, b in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]: edge_line(a, b)
SLOT_Y = 63.0
slot(150.0, 201.0, SLOT_Y, 2.0)                 # S1 / S2 separation
for ref in ('H2', 'H3', 'H4'):
    x, y, _ = PLACE[ref]; keepout(x, y, 6.0, 'KEEPOUT_' + ref)
# no copper under the modules except their own FG pads
for ref in ('PS1', 'PS2'):
    x, y, _ = PLACE[ref]
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for px, py in [(x + 8, y + 8), (x + 93, y + 8), (x + 93, y + 43), (x + 8, y + 43)]: ol.Append(MM(px + OX), MM(py + OY))
    z.SetZoneName('NO_POUR_' + ref); board.Add(z)

# ------------------------------------------------------------------ AC input (mains)
track('L_IN', [P('J1', '1'), P('F1', '1')], W_MAINS)
track('L_F', [P('F1', '2'), (21.0, P('F1', '2')[1])], W_MAINS)
track('L_F', [P('J2', '1'), P('RV1', '1'), P('C1', '1'), P('J3', '1')], W_MAINS)      # L_F bus x = 21
NB = 33.0                                                                               # N bus x
track('N_IN', [P('J1', '2'), (NB, P('J1', '2')[1]), (NB, P('J3', '2')[1])], W_MAINS)
for ref in ('J2', 'RV1', 'C1', 'J3'):
    track('N_IN', [P(ref, '2'), (NB, P(ref, '2')[1])], W_MAINS)
# ------------------------------------------------------------------ PE
FG = {r: {k: P(r, k) for k in ('FG1', 'FG2', 'FG3')} for r in ('PS1', 'PS2')}
YT, YM, YB, XS = 2.5, (55.8 + 70.0) / 2, H - 2.5, 40.5
track('PE', [P('J1', '3'), (P('J1', '3')[0], 6.0)], W_PE)                              # J1 PE -> H1
track('PE', [P('H1', '1'), (5.0, YT), (FG['PS1']['FG2'][0], YT), FG['PS1']['FG2']], W_PE)
track('PE', [(FG['PS1']['FG1'][0], YT), FG['PS1']['FG1']], W_PE)
track('PE', [(XS, YT), (XS, YB)], W_PE)                                                 # spine
track('PE', [(XS, YM), (FG['PS1']['FG3'][0], YM)], W_PE)
track('PE', [FG['PS1']['FG3'], (FG['PS1']['FG3'][0], YM), FG['PS2']['FG2']], W_PE)
track('PE', [FG['PS2']['FG1'], (FG['PS2']['FG1'][0], YM)], W_PE)
track('PE', [(XS, YB), (FG['PS2']['FG3'][0], YB), FG['PS2']['FG3']], W_PE)

# ------------------------------------------------------------------ channels
def channel(ch):
    r = REF[ch]; dy = (ch - 1) * DY; n = str(ch)
    N = lambda s: ('V%s_%s' % (n, s)) if s not in ('COM', 'VCC') else (s + n)
    Pp = lambda role, num: P(r[role], num)
    def Tc(netr, pts, w=W_SIG, layer='F'):
        """pts: ('role', 'pin') or (x, y) in channel-1 coordinates"""
        out = []
        for p in pts:
            if isinstance(p[0], str): out.append(Pp(*p))
            else: out.append((p[0], p[1] + dy))
        track(N(netr), out, w, layer)
    def Vc(netr, x, y): return via(N(netr), x, y + dy)
    def Zc(netr, layer, pts, prio, name, **kw): return zone(N(netr), layer, [(x, y + dy) for x, y in pts], prio, name, **kw)

    # power zones on F.Cu
    Zc('RAW', 'F', [(151.9, 28.0), (164.0, 28.0), (164.0, 32.0), (158.6, 32.0), (158.6, 44.0), (151.9, 44.0)], 3, 'RAW%s' % n)
    Zc('IN', 'F', [(164.5, 30.0), (170.2, 30.0), (170.2, 32.6), (164.5, 32.6)], 3, 'VIN%s' % n)
    Zc('OUT', 'F', [(174.9, 32.6), (177.0, 32.6), (177.0, 27.6), (186.0, 27.6), (186.0, 25.2), (175.6, 25.2), (175.6, 30.5),
                    (174.9, 30.5)], 3, 'VOUT%s' % n)
    Zc('VCC', 'F', [(183.8, 31.9), (200.5, 31.9), (200.5, 58.8), (179.5, 58.8), (179.5, 42.3), (183.8, 42.3)], 2, 'VCC%s' % n)
    region = [(151.5, 0.6), (204.4, 0.6), (204.4, 60.0), (151.5, 60.0)] if ch == 1 else \
             [(151.5, 66.0 - DY), (204.4, 66.0 - DY), (204.4, H - 0.6 - DY), (151.5, H - 0.6 - DY)]
    Zc('COM', 'F', region, 0, 'COM%s_F' % n)
    Zc('COM', 'B', region, 0, 'COM%s_B' % n)

    # eFuse control pins: staircase fan-out on F.Cu
    u = lambda k: Pp('U', str(k))
    y = lambda k: u(k)[1] - dy
    Tc('BG', [('U', '4'), (161.44, y(4)), ('Q_P', '3')])
    Tc('BG', [('Q_B', '4'), (P(r['Q_B'], '4')[0], y(4))])
    Tc('DRV', [('U', '5'), (164.0, y(5))]); Vc('DRV', 164.0, y(5))
    Tc('DRV', [(164.0, y(5)), (158.0, y(5))], layer='B'); Vc('DRV', 158.0, y(5))
    Tc('DRV', [(158.0, y(5)), (159.0, Pp('Q_P', '1')[1] - dy), ('Q_P', '1')])
    Tc('RAW', [('U', '6'), (162.6, y(6)), (162.6, 36.0), (157.6, 36.0)])
    Tc('RAW', [('Q_P', '2'), (157.6, Pp('Q_P', '2')[1] - dy)])
    Tc('UV', [('U', '7'), (164.4, y(7)), (164.4, 42.3), (165.3, 42.3), ('R_UV2', '1')])
    Tc('UV', [('R_UV1', '2'), (164.4, Pp('R_UV1', '2')[1] - dy)])
    Tc('RAW', [('R_UV1', '1'), (163.0, 43.0), (157.6, 43.0)])
    Tc('OV', [('U', '8'), (166.8, y(8)), ('R_UV3', '1')])
    Tc('OV', [('R_UV2', '2'), (165.3, 38.6), (166.8, 38.6)])
    Tc('COM', [('U', '9'), (171.2, y(9))], 0.3)
    Tc('DVDT', [('U', '10'), (168.3, y(10)), ('C_DVDT', '1')])
    # right side
    Tc('ILIM', [('U', '11'), (176.3, y(11)), ('R_ILIM', '1')])
    Tc('MODE', [('U', '12'), (177.8, y(12)), ('R_MODE', '1')])
    Tc('PGTH', [('U', '16'), (180.8, y(16)), ('R_PG1', '2')])
    Tc('PGTH', [(179.3, y(16)), ('R_PG2', '1')])
    Tc('FLT', [('U', '15'), (177.0, y(15))]); Vc('FLT', 177.0, y(15))
    Tc('FLT', [(177.0, y(15)), (177.0, 28.3), (172.8, 28.3)], layer='B'); Vc('FLT', 172.8, 28.3)
    Tc('FLT', [(172.8, 28.3), ('D_FLT', '1')])
    Tc('FLTA', [('R_FLT', '2'), ('D_FLT', '2')])
    Tc('IN', [('R_FLT', '1'), (Pp('R_FLT', '1')[0], 30.4)])
    Tc('VCC', [('R_PG1', '1'), (180.8, 43.0)], 0.4)
    Tc('VCC', [('R_ON', '1'), (182.3, 43.0)], 0.4)
    Tc('ONA', [('R_ON', '2'), ('D_ON', '2')])
    # COM stitching for SMD COM pads that sit inside power zones
    Tc('COM', [('C_HF', '2'), (184.2, 45.6)], 0.6); Vc('COM', 184.2, 45.6)
    Tc('COM', [('D_TVS', '2'), (188.75, 50.2)], 1.0); Vc('COM', 188.15, 50.2); Vc('COM', 189.35, 50.2)
    # eFuse exposed pad: thermal vias to the B.Cu COM pour
    ux, uy = Pp('U', '21')
    for dx in (-1.0, 0.0, 1.0):
        for dyy in (-2.4, -1.2, 0.0, 1.2, 2.4):
            via(N('COM'), ux + dx, uy + dyy)
    # silkscreen
    jx, jy = Pp('J_OUT', '1')
    text('+24V', jx + 4.0, jy, 1.0, angle=90); text('COM%s' % n, Pp('J_OUT', '2')[0] + 4.0, Pp('J_OUT', '2')[1], 1.0, angle=90)
    text('OUT%s' % n, 197.5, 34.0 + dy, 1.3, bold=True)
    text('CH%s  SELV  24V/5A  ISOLATED' % n, 175.0, 4.0 + dy, 1.3, bold=True)
    text('FAULT', 170.5, 26.6 + dy, 0.8); text('ON', 180.6, 36.7 + dy, 0.8)
    text('PS%s CN2' % n, 153.0, 13.0 + dy, 0.9)

channel(1); channel(2)

# ------------------------------------------------------------------ silkscreen (board level)
text('DANGER - MAINS VOLTAGE', 22.0, 108.0, 1.4, bold=True)
text('100-240VAC 50/60Hz', 22.0, 111.0, 1.1)
text('L', 12.5, P('J1', '1')[1], 1.5, bold=True); text('N', 12.5, P('J1', '2')[1], 1.5, bold=True)
text('PE', 12.5, P('J1', '3')[1], 1.5, bold=True)
text('T6.3A 250V', 13.5, 66.0, 1.0, angle=90)
text('EPS-24DC v1  rev 0.1  ENGINEERING PROTOTYPE - NOT CERTIFIED', 97.0, YM - 2.6, 1.2, bold=True)
text('2 x 24V 5A isolated outputs  |  COM1, COM2 not connected to PE/N/each other', 97.0, YM + 2.6, 1.0)
text('PE BOND', 5.0, 10.5, 0.9)


# ------------------------------------------------------------------ project (.kicad_pro) and custom rules (.kicad_dru)
if STAGE == 'build':
    pcbnew.SaveBoard(PCB, board)  # writes a default .kicad_pro; the net classes are merged into it below
    pro_path = os.path.join(HW, 'eps24dc.kicad_pro')
    pro = json.load(open(pro_path))
    pro['sheets'] = [[json.load(open(os.path.join(HW, '.gen_state.json')))['root_uuid'], 'Root']]
    def cls(name, clr, w, prio, color):
        return {"name": name, "clearance": clr, "track_width": w, "via_diameter": VIA_D, "via_drill": VIA_HOLE,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)", "pcb_color": color, "priority": prio}
    pro["net_settings"] = {
        "classes": [cls("Default", CLR, W_SIG, 2147483647, "rgba(0, 0, 0, 0.000)"),
                    cls("Mains", ISO['LN'], W_MAINS, 0, "rgba(220, 40, 40, 0.800)"),
                    cls("PE", 0.5, W_PE, 1, "rgba(40, 180, 40, 0.800)"),
                    cls("S1", CLR, W_SIG, 2, "rgba(40, 90, 220, 0.800)"),
                    cls("S2", CLR, W_SIG, 3, "rgba(160, 60, 200, 0.800)")],
        "meta": {"version": 4},
        "netclass_patterns": [{"netclass": "Mains", "pattern": p} for p in ("/L_IN", "/L_F", "/N_IN")] +
                             [{"netclass": "PE", "pattern": "/PE"}] +
                             [{"netclass": "S1", "pattern": p} for p in ("/V1_*", "/VCC1", "/COM1", "unconnected-(U1-*")] +
                             [{"netclass": "S2", "pattern": p} for p in ("/V2_*", "/VCC2", "/COM2", "unconnected-(U2-*")]}
    pro["board"] = {"design_settings": {
        "defaults": {"copper_line_width": 0.2, "copper_text_size_h": 1.5, "copper_text_size_v": 1.5, "copper_text_thickness": 0.3,
                     "silk_line_width": 0.12, "silk_text_size_h": 1.0, "silk_text_size_v": 1.0, "silk_text_thickness": 0.15},
        "rules": {"min_clearance": CLR, "min_track_width": 0.2, "min_via_diameter": 0.5, "min_via_annular_width": 0.1,
                  "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25,
                  "min_copper_edge_clearance": EDGE, "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.08,
                  "solder_mask_to_copper_clearance": 0.0, "allow_blind_buried_vias": False, "allow_microvias": False},
        "track_widths": [0.0, W_SIG, 0.5, 1.0, W_MAINS], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": VIA_D, "drill": VIA_HOLE}],
        "rule_severities": {"silk_overlap": "warning", "silk_over_copper": "warning", "silk_edge_clearance": "warning",
                            "lib_footprint_issues": "warning", "lib_footprint_mismatch": "warning"}}}
    json.dump(pro, open(pro_path, 'w'), indent=2)

    def pair(a, b):
        return "(A.hasNetclass('%s') && B.hasNetclass('%s')) || (A.hasNetclass('%s') && B.hasNetclass('%s'))" % (a, b, b, a)
    def multi(a, bs): return ' || '.join('(%s)' % pair(a, b) for b in bs)
    dru = f'''# EPS-24DC v1 isolation rules - generated by scripts/gen_pcb.py
    # Derivation: calculations/isolation_analysis.md (IEC 62368-1 Tables 10/11/17, IEC 60664-1, OVC II, PD2, material group IIIb)
    (version 1)

    (rule "L-N (mains, functional) {ISO['LN']} mm"
      (condition "A.hasNetclass('Mains') && B.hasNetclass('Mains')")
      (constraint clearance (min {ISO['LN']}mm))
      (constraint creepage (min {ISO['LN']}mm)))

    (rule "Mains to PE (basic) {ISO['MAINS_PE']} mm"
      (condition "{pair('Mains', 'PE')}")
      (constraint clearance (min {ISO['MAINS_PE']}mm))
      (constraint creepage (min {ISO['MAINS_PE']}mm)))

    (rule "Mains to SELV (reinforced) {ISO['MAINS_SELV']} mm"
      (condition "{multi('Mains', ['S1', 'S2'])}")
      (constraint clearance (min {ISO['MAINS_SELV']}mm))
      (constraint creepage (min {ISO['MAINS_SELV']}mm)))

    (rule "SELV to PE {ISO['SELV_PE']} mm"
      (condition "{multi('PE', ['S1', 'S2'])}")
      (constraint clearance (min {ISO['SELV_PE']}mm))
      (constraint creepage (min {ISO['SELV_PE']}mm)))

    (rule "S1 to S2 {ISO['S1_S2']} mm"
      (condition "{pair('S1', 'S2')}")
      (constraint clearance (min {ISO['S1_S2']}mm))
      (constraint creepage (min {ISO['S1_S2']}mm)))

    (rule "Mains to board edge {ISO['MAINS_EDGE']} mm"
      (condition "A.hasNetclass('Mains')")
      (constraint edge_clearance (min {ISO['MAINS_EDGE']}mm)))

    (rule "Mains to mounting hole {ISO['MAINS_HOLE']} mm"
      (condition "A.hasNetclass('Mains') && B.Pad_Type == 'NPTH, mechanical'")
      (constraint hole_clearance (min {ISO['MAINS_HOLE']}mm)))

    (rule "SELV to mounting hole {ISO['SELV_HOLE']} mm"
      (condition "(A.hasNetclass('S1') || A.hasNetclass('S2')) && B.Pad_Type == 'NPTH, mechanical' && B.Parent.Reference != 'PS1' && B.Parent.Reference != 'PS2'")
      (constraint hole_clearance (min {ISO['SELV_HOLE']}mm)))
    '''
    import textwrap
    open(os.path.join(HW, 'eps24dc.kicad_dru'), 'w').write('\n'.join(l[4:] if l.startswith('    ') else l for l in dru.split('\n')))
    print('build stage done (board, project, rules written)')
    sys.exit(0)

# ------------------------------------------------------------------ fill, stitch COM, refill
board = pcbnew.LoadBoard(PCB)      # loads .kicad_pro + .kicad_dru so fills honour the isolation rules
board.BuildConnectivity()
def fill():
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
fill()
def com_fill(ch):
    out = {}
    for z in board.Zones():
        if z.GetZoneName() in ('COM%d_F' % ch, 'COM%d_B' % ch):
            out[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
    return out
added = 0
blocked = []          # (x, y, r): existing vias and pads (board-local) that a stitching via must keep away from
for t in board.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        q = t.GetPosition(); blocked.append((pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY, 1.0))
for fp in board.GetFootprints():
    for pd in fp.Pads():
        bb = pd.GetBoundingBox(); c = bb.GetCenter()
        blocked.append((pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY, 0.6 + pcbnew.ToMM(max(bb.GetWidth(), bb.GetHeight())) / 2))
for ch in (1, 2):
    polys = com_fill(ch); dy = (ch - 1) * DY
    for gx in [153.0 + 4.0 * i for i in range(13)]:
        for gy in [2.0 + 4.0 * j for j in range(15)]:
            y = gy + dy
            if gy > 58.5: continue
            ok = True
            for k in range(8):
                t = 2 * math.pi * k / 8
                pt = V(gx + 0.75 * math.cos(t), y + 0.75 * math.sin(t))
                if not all(polys[L].Contains(pt) for L in (pcbnew.F_Cu, pcbnew.B_Cu)): ok = False; break
            if ok and any(math.hypot(gx - bx, y - by) < br for bx, by, br in blocked): ok = False
            if ok and all(polys[L].Contains(V(gx, y)) for L in (pcbnew.F_Cu, pcbnew.B_Cu)):
                via('COM%d' % ch, gx, y); added += 1
fill()
print('stitching vias:', added)
pcbnew.SaveBoard(PCB, board)
print('board written:', PCB)


# ------------------------------------------------------------------ 2 oz stackup (the Python API does not expose it; patch the saved file)
STACKUP = '''	(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.07))
			(layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.07))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)
'''
t = open(PCB).read()
if '(stackup' not in t:
    t = t.replace('\t(setup\n', STACKUP, 1)
    open(PCB, 'w').write(t)
print('stackup: 2 oz (0.070 mm) outer copper, 1.6 mm total')
