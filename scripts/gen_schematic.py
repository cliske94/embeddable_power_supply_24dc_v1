#!/usr/bin/env python3
"""Generate the KiCad 9 schematic (hardware/eps24dc.kicad_sch), the project symbol library
(hardware/symbols/eps24.kicad_sym) and the library tables.

The circuit is defined once in CIRCUIT below (reference, symbol, value, footprint, manufacturer data and
the net of every pin). Every pin gets a short wire stub and a net label, so connectivity is explicit and
ERC can check it. Channel 2 is generated from the same template as channel 1 with its own references
and its own net names (V2_*, COM2): the two channels share no net.

Run: python3 scripts/gen_schematic.py   (then scripts/check.sh runs ERC / netlist export)
"""
import re, uuid, math, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.join(ROOT, 'hardware')
KLIB = '/snap/kicad/current/usr/share/kicad/symbols/'
PROJ = 'eps24dc'
U = lambda: str(uuid.uuid4())
DV = json.load(open(os.path.join(ROOT, 'calculations', 'design_values.json')))['efuse']
fmt_k = lambda k: ('%gk' % k) if k < 1000 else ('%gM' % (k / 1000))

# ------------------------------------------------------------------------------------ symbol library access
_libcache = {}
def _lib(lib):
    if lib not in _libcache: _libcache[lib] = open(KLIB + lib + '.kicad_sym').read()
    return _libcache[lib]
def _block(text, name):
    i = text.index('\t(symbol "%s"\n' % name); d = 0
    for j in range(i, len(text)):
        if text[j] == '(': d += 1
        elif text[j] == ')':
            d -= 1
            if d == 0: return text[i:j + 1]
def getsym(lib, name):
    """returns (block renamed to lib:name with 'extends' flattened, pins{num: (x, y, angle)})"""
    global CUSTOM_LIB
    if lib == 'eps24' and ('(symbol "%s"' % name) not in CUSTOM_LIB:
        flat, _ = getsym('Transistor_FET', name)
        flat = flat.replace('(symbol "Transistor_FET:%s"' % name, '(symbol "%s"' % name, 1)
        CUSTOM_LIB = CUSTOM_LIB.rstrip()[:-1].rstrip() + '\n\t' + flat.replace('\n', '\n') + '\n)\n'
    t = _lib(lib) if lib != 'eps24' else CUSTOM_LIB
    b = _block(t, name)
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        parent = _block(t, m.group(1))
        props = re.findall(r'\n\t\t\(property "([^"]+)" .*?\n\t\t\)', b, re.S)
        pb = parent.replace('(symbol "%s"' % m.group(1), '(symbol "%s"' % name, 1)
        pb = pb.replace('(symbol "%s_' % m.group(1), '(symbol "%s_' % name)
        # child properties override parent properties
        for pm in re.finditer(r'\n\t\t\(property "([^"]+)" .*?\n\t\t\)', b, re.S):
            key = pm.group(1)
            pb = re.sub(r'\n\t\t\(property "%s" .*?\n\t\t\)' % re.escape(key), lambda _: pm.group(0), pb, count=1, flags=re.S)
        b = pb
    pins = {}
    for pm in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d. ]+)\)(.*?)\(number "([^"]*)"', b, re.S):
        x, y, a = (list(map(float, pm.group(2).split())) + [0])[:3]
        pins[pm.group(4)] = (x, y, a, 'hide' in pm.group(3).split('(name')[0])
    return b.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, name), 1), pins

# ------------------------------------------------------------------------------------ custom symbols
CUSTOM_LIB = '''(kicad_symbol_lib
	(version 20241209)
	(generator "eps24_gen")
	(generator_version "9.0")
	(symbol "LOP-300-24"
		(exclude_from_sim yes)
		(in_bom yes)
		(on_board yes)
		(property "Reference" "PS"
			(at 0 13.97 0)
			(effects (font (size 1.27 1.27)))
		)
		(property "Value" "LOP-300-24"
			(at 0 11.43 0)
			(effects (font (size 1.27 1.27)))
		)
		(property "Footprint" "eps24:MeanWell_LOP-300_Mount"
			(at 0 -16.51 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)
		(property "Datasheet" "https://www.meanwell.com/Upload/PDF/LOP-300/LOP-300-SPEC.PDF"
			(at 0 -19.05 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)
		(property "Description" "Mean Well 300 W (180 W convection) 24 V open-frame AC/DC, 4x2 in. Mounting/FG pads only; CN1/CN2 connect by harness."
			(at 0 0 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)
		(symbol "LOP-300-24_0_1"
			(rectangle (start -10.16 10.16) (end 10.16 -10.16)
				(stroke (width 0.254) (type default))
				(fill (type background))
			)
			(text "AC/DC 24 V"
				(at 0 6.35 0)
				(effects (font (size 1.27 1.27)))
			)
			(text "CN1 = AC in (harness)"
				(at 0 2.54 0)
				(effects (font (size 1 1)))
			)
			(text "CN2 = 24 V out (harness)"
				(at 0 0 0)
				(effects (font (size 1 1)))
			)
			(text "FG = mounting holes"
				(at 0 -2.54 0)
				(effects (font (size 1 1)))
			)
		)
		(symbol "LOP-300-24_1_1"
			(pin passive line (at -12.7 -5.08 0) (length 2.54) (name "FG" (effects (font (size 1.27 1.27)))) (number "FG1" (effects (font (size 1.27 1.27)))))
			(pin passive line (at -12.7 -7.62 0) (length 2.54) (name "FG" (effects (font (size 1.27 1.27)))) (number "FG2" (effects (font (size 1.27 1.27)))))
			(pin passive line (at 12.7 -7.62 180) (length 2.54) (name "FG" (effects (font (size 1.27 1.27)))) (number "FG3" (effects (font (size 1.27 1.27)))))
		)
		(embedded_fonts no)
	)
)
'''.replace('\t\t\t(pin', '\t\t\t(pin')

# ------------------------------------------------------------------------------------ circuit definition
R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'
LED = 'LED_SMD:LED_0603_1608Metric'
def yageo(v):
    # YAGEO RC series value code: 8.87k -> 8K87, 4.7k -> 4K7, 432k -> 432K
    code = v[:-1].replace('.', 'K') if (v.endswith('k') and '.' in v) else v.upper()
    return dict(Manufacturer='YAGEO', MPN='RC0603FR-07%sL' % code)

# component: ref, lib, sym, value, fp, nets{pin: net}, props, (x, y, rot)
COMPS = []
def comp(ref, lib, sym, val, fp, nets, props=None, at=(0, 0, 0), nc=()):
    COMPS.append(dict(ref=ref, lib=lib, sym=sym, val=val, fp=fp, nets=nets, props=props or {}, at=at, nc=set(nc)))

# --- AC input section (x 25..115) -------------------------------------------------------------------------
comp('J1', 'Connector', 'Screw_Terminal_01x03', 'AC IN L/N/PE', 'TerminalBlock_WAGO:TerminalBlock_WAGO_236-203_1x03_P7.50mm_45Degree',
     {'1': 'L_IN', '2': 'N_IN', '3': 'PE'}, dict(Manufacturer='WAGO', MPN='236-203', Description='PCB terminal block 3-pole 7.5 mm, 2.5 mm2, 24 A'), (40, 70, 0))
comp('F1', 'Device', 'Fuse', 'T6.3A 250V', 'Fuse:Fuseholder_Cylinder-5x20mm_Schurter_FAB_0031-355x_Horizontal_Closed',
     {'1': 'L_IN', '2': 'L_F'}, dict(Manufacturer='Littelfuse / SCHURTER', MPN='021506.3MXP (fuse) + 0031.3551 (holder FAB)',
     Description='5x20 mm ceramic time-lag 6.3 A 250 VAC 1500 A IR, in shock-safe PCB holder'), (62, 62, 90))
comp('RV1', 'Device', 'Varistor', 'TMOV 275VAC', 'eps24:TMOV14R_P7.5mm',
     {'1': 'L_F', '2': 'N_IN'}, dict(Manufacturer='Littelfuse', MPN='TMOV14RP275E', Description='Thermally protected MOV 14 mm 275 VAC'), (80, 75, 0))
comp('C1', 'Device', 'C', '100n X2 310VAC', 'Capacitor_THT:C_Rect_L13.0mm_W5.0mm_P10.00mm_FKS3_FKP3_MKS4',
     {'1': 'L_F', '2': 'N_IN'}, dict(Manufacturer='KEMET', MPN='R463F310040M1M', Description='X2 MKP 0.1 uF 310 VAC, 10 mm pitch'), (95, 75, 0))
comp('J2', 'Connector_Generic', 'Conn_01x02', 'PS1 CN1 (AC)', 'Connector_JST:JST_VH_B2P3-VH_1x02_P7.92mm_Vertical',
     {'1': 'L_F', '2': 'N_IN'}, dict(Manufacturer='JST', MPN='B2P3-VH', Description='VH header 2 contacts in 3-way pitch, harness to PS1 CN1 (VHR-3N both ends, pos. 1 and 3)'), (112, 60, 0))
comp('J3', 'Connector_Generic', 'Conn_01x02', 'PS2 CN1 (AC)', 'Connector_JST:JST_VH_B2P3-VH_1x02_P7.92mm_Vertical',
     {'1': 'L_F', '2': 'N_IN'}, dict(Manufacturer='JST', MPN='B2P3-VH', Description='VH header, harness to PS2 CN1'), (112, 85, 0))
comp('PS1', 'eps24', 'LOP-300-24', 'LOP-300-24', 'eps24:MeanWell_LOP-300_Mount',
     {'FG1': 'PE', 'FG2': 'PE', 'FG3': 'PE'}, dict(Manufacturer='MEAN WELL', MPN='LOP-300-24', Description='AC/DC 24 V, 180 W convection / 300 W 10.98 CFM; channel 1 source'), (70, 125, 0))
comp('PS2', 'eps24', 'LOP-300-24', 'LOP-300-24', 'eps24:MeanWell_LOP-300_Mount',
     {'FG1': 'PE', 'FG2': 'PE', 'FG3': 'PE'}, dict(Manufacturer='MEAN WELL', MPN='LOP-300-24', Description='AC/DC 24 V; channel 2 source'), (70, 165, 0))
comp('H1', 'Mechanical', 'MountingHole_Pad', 'PE bond M3', 'MountingHole:MountingHole_3.2mm_M3_Pad_Via',
     {'1': 'PE'}, dict(Description='Board mounting hole, bonds board PE to chassis (star washer)'), (40, 100, 0))
for i, (x, y) in enumerate([(40, 110), (40, 120), (40, 130)]):
    comp('H%d' % (i + 2), 'Mechanical', 'MountingHole', 'M3 NPTH', 'MountingHole:MountingHole_3.2mm_M3', {},
         dict(Description='Board mounting hole, non-plated; use nylon standoff (SELV side)'), (x, y, 0))

# --- channel template ---------------------------------------------------------------------------------------
def channel(n, X, Y, refs):
    V, G = 'V%d_' % n, 'COM%d' % n
    r = refs
    comp(r['J_MOD'], 'Connector_Generic', 'Conn_01x06', 'PS%d CN2 (24V)' % n, 'Connector_JST:JST_VH_B6P-VH_1x06_P3.96mm_Vertical',
         {'1': V + 'RAW', '2': V + 'RAW', '3': V + 'RAW', '4': G, '5': G, '6': G},
         dict(Manufacturer='JST', MPN='B6P-VH', Description='VH header 6-way, harness to PS%d CN2 (VHR-6N both ends)' % n), (X, Y + 20, 0))
    comp(r['C_IN'], 'Device', 'C', '1u 100V X7R', C1206, {'1': V + 'RAW', '2': G},
         dict(Manufacturer='Murata', MPN='GRM31CR72A105KA01L'), (X + 22, Y + 20, 0))
    comp(r['Q_B'], 'eps24', 'CSD19537Q3', 'CSD19537Q3', 'eps24:TI_CSD19537Q3_VSON-8_Gate0.4',
         {'1': V + 'RAW', '2': V + 'RAW', '3': V + 'RAW', '4': V + 'BG', '5': V + 'IN'},
         dict(Manufacturer='Texas Instruments', MPN='CSD19537Q3', Description='100 V N-MOSFET, reverse-current blocking'), (X + 40, Y + 6, 90))
    comp(r['Q_P'], 'eps24', 'BSS138', 'BSS138', 'Package_TO_SOT_SMD:SOT-23',
         {'1': V + 'DRV', '2': V + 'RAW', '3': V + 'BG'}, dict(Manufacturer='onsemi', MPN='BSS138', Description='Blocking-FET gate pull-down'), (X + 40, Y + 24, 0))
    comp(r['U'], 'Power_Management', 'TPS26631PWP', 'TPS26631PWPR', 'eps24:TI_PWP0020A_HTSSOP-20-1EP_ExactPitch',
         {'1': V + 'IN', '2': V + 'IN', '3': V + 'IN', '4': V + 'BG', '5': V + 'DRV', '6': V + 'RAW', '7': V + 'UV', '8': V + 'OV',
          '9': G, '21': G, '10': V + 'DVDT', '11': V + 'ILIM', '12': V + 'MODE', '15': V + 'FLT', '16': V + 'PGTH',
          '18': V + 'OUT', '19': V + 'OUT', '20': V + 'OUT'},
         dict(Manufacturer='Texas Instruments', MPN='TPS26631PWPR', Description='60 V 6 A industrial eFuse, OVP cut-off, 2x pulse'),
         (X + 75, Y + 25, 0), nc=('13', '14', '17'))
    comp(r['R_UV1'], 'Device', 'R', fmt_k(DV['R1_k']), R0603, {'1': V + 'RAW', '2': V + 'UV'}, yageo(fmt_k(DV['R1_k'])), (X + 20, Y + 62, 0))
    comp(r['R_UV2'], 'Device', 'R', fmt_k(DV['R2_k']), R0603, {'1': V + 'UV', '2': V + 'OV'}, yageo(fmt_k(DV['R2_k'])), (X + 30, Y + 62, 0))
    comp(r['R_UV3'], 'Device', 'R', fmt_k(DV['R3_k']), R0603, {'1': V + 'OV', '2': G}, yageo(fmt_k(DV['R3_k'])), (X + 40, Y + 62, 0))
    comp(r['R_ILIM'], 'Device', 'R', fmt_k(DV['R_ILIM_k']), R0603, {'1': V + 'ILIM', '2': G}, yageo(fmt_k(DV['R_ILIM_k'])), (X + 50, Y + 62, 0))
    comp(r['C_DVDT'], 'Device', 'C', '33n 50V', C0603, {'1': V + 'DVDT', '2': G}, dict(Manufacturer='Murata', MPN='GRM188R71H333KA61D'), (X + 60, Y + 62, 0))
    comp(r['R_MODE'], 'Device', 'R', '0', R0603, {'1': V + 'MODE', '2': G}, dict(Manufacturer='YAGEO', MPN='RC0603JR-070RL',
         Description='MODE = COM: auto-retry. Leave unfitted for latch-off'), (X + 70, Y + 62, 0))
    comp(r['R_PG1'], 'Device', 'R', fmt_k(DV['R_PG1_k']), R0603, {'1': 'VCC%d' % n, '2': V + 'PGTH'}, yageo(fmt_k(DV['R_PG1_k'])), (X + 80, Y + 62, 0))
    comp(r['R_PG2'], 'Device', 'R', fmt_k(DV['R_PG2_k']), R0603, {'1': V + 'PGTH', '2': G}, yageo(fmt_k(DV['R_PG2_k'])), (X + 90, Y + 62, 0))
    comp(r['R_FLT'], 'Device', 'R', fmt_k(DV['R_LED_k']), R0603, {'1': V + 'IN', '2': V + 'FLTA'}, yageo(fmt_k(DV['R_LED_k'])), (X + 100, Y + 62, 0))
    comp(r['D_FLT'], 'Device', 'LED', 'RED FAULT', LED, {'2': V + 'FLTA', '1': V + 'FLT'},
         dict(Manufacturer='Lite-On', MPN='LTST-C191KRKT', Description='Red 0603: lit = eFuse fault / UVLO / OVP'), (X + 110, Y + 62, 270))
    comp(r['C_EO'], 'Device', 'C', '1u 100V X7R', C1206, {'1': V + 'OUT', '2': G}, dict(Manufacturer='Murata', MPN='GRM31CR72A105KA01L'), (X + 100, Y + 20, 0))
    comp(r['L'], 'Device', 'L', '2.2u 34A', 'Inductor_SMD:L_Coilcraft_XAL1010-XXX', {'1': V + 'OUT', '2': 'VCC%d' % n},
         dict(Manufacturer='Coilcraft', MPN='XAL1010-222MED', Description='2.2 uH, DCR 2.8 mOhm max, Isat 34 A'), (X + 115, Y + 8, 90))
    comp(r['C_BULK'], 'Device', 'C_Polarized', '470u 50V', 'Capacitor_THT:CP_Radial_D12.5mm_P5.00mm', {'1': 'VCC%d' % n, '2': G},
         dict(Manufacturer='Panasonic', MPN='EEU-FR1H471', Description='Low-ESR 105 C 10000 h, 12.5x20 mm'), (X + 130, Y + 20, 0))
    comp(r['C_HF'], 'Device', 'C', '1u 100V X7R', C1206, {'1': 'VCC%d' % n, '2': G}, dict(Manufacturer='Murata', MPN='GRM31CR72A105KA01L'), (X + 140, Y + 20, 0))
    comp(r['D_TVS'], 'Device', 'D_Zener', 'SMCJ30A', 'Diode_SMD:D_SMC', {'1': 'VCC%d' % n, '2': G},
         dict(Manufacturer='Littelfuse', MPN='SMCJ30A', Description='TVS unidirectional 30 V VRWM, 1500 W; pin 1 = cathode'), (X + 150, Y + 20, 90))
    comp(r['R_ON'], 'Device', 'R', fmt_k(DV['R_LED_k']), R0603, {'1': 'VCC%d' % n, '2': V + 'ONA'}, yageo(fmt_k(DV['R_LED_k'])), (X + 160, Y + 12, 90))
    comp(r['D_ON'], 'Device', 'LED', 'GRN OUT ON', LED, {'2': V + 'ONA', '1': G},
         dict(Manufacturer='Lite-On', MPN='LTST-C191KGKT', Description='Green 0603: output present'), (X + 160, Y + 28, 270))
    comp(r['J_OUT'], 'Connector', 'Screw_Terminal_01x02', 'OUT%d +24V/COM%d' % (n, n),
         'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal', {'1': 'VCC%d' % n, '2': G},
         dict(Manufacturer='Phoenix Contact', MPN='1715721', Description='MKDS 1,5/ 2-5,08 PCB terminal block'), (X + 175, Y + 20, 0))
    for net in (V + 'RAW', V + 'IN', G):
        PWRFLAGS.append(net)

PWRFLAGS = []
REF1 = dict(J_MOD='J4', C_IN='C2', Q_B='Q1', Q_P='Q2', U='U1', R_UV1='R1', R_UV2='R2', R_UV3='R3', R_ILIM='R4', C_DVDT='C3',
            R_MODE='R9', R_PG1='R5', R_PG2='R6', R_FLT='R7', D_FLT='D1', C_EO='C6', L='L1', C_BULK='C4', C_HF='C5', D_TVS='D2',
            R_ON='R8', D_ON='D3', J_OUT='J5')
REF2 = dict(J_MOD='J6', C_IN='C7', Q_B='Q3', Q_P='Q4', U='U2', R_UV1='R11', R_UV2='R12', R_UV3='R13', R_ILIM='R14', C_DVDT='C8',
            R_MODE='R19', R_PG1='R15', R_PG2='R16', R_FLT='R17', D_FLT='D4', C_EO='C11', L='L2', C_BULK='C9', C_HF='C10', D_TVS='D5',
            R_ON='R18', D_ON='D6', J_OUT='J7')
channel(1, 150, 40, REF1)
channel(2, 150, 120, REF2)

# ------------------------------------------------------------------------------------ build schematic
ROOTU = U()
libs, items, wires, labels, ncs = {}, [], [], [], []
STUB = 2.54
def snap(v): return round(v / 1.27) * 1.27
for c in COMPS:
    lid = c['lib'] + ':' + c['sym']
    if lid not in libs: libs[lid] = getsym(c['lib'], c['sym'])
    block, pins = libs[lid]
    x, y, rot = snap(c['at'][0]), snap(c['at'][1]), c['at'][2]
    a = math.radians(rot); ca, sa = round(math.cos(a)), round(math.sin(a))
    ispwr = c['ref'].startswith('#')
    props = dict(Reference=c['ref'], Value=c['val'], Footprint=c['fp'], Datasheet=c['props'].pop('Datasheet', '~'))
    props.update(c['props'])
    s = f'\t(symbol (lib_id "{lid}") (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if c["ref"][0] == "H" else "yes"}) (on_board yes) (dnp no) (uuid "{U()}")\n'
    for k, (kk, v) in enumerate(props.items()):
        hide = kk not in ('Reference', 'Value')
        py = y - 5.08 + (2.54 if kk == 'Value' else 0) if kk in ('Reference', 'Value') else y
        px = x + (7.62 if kk in ('Reference', 'Value') else 0)
        s += f'\t\t(property "{kk}" "{v}" (at {px:.2f} {py:.2f} 0) (effects (font (size 1.27 1.27)) (justify left){" (hide yes)" if hide else ""}))\n'
    for pn in pins: s += f'\t\t(pin "{pn}" (uuid "{U()}"))\n'
    s += f'\t\t(instances (project "{PROJ}" (path "/{ROOTU}" (reference "{c["ref"]}") (unit 1))))\n\t)\n'
    items.append(s)
    seen = {}
    for pn, (px, py, pa, hidden) in pins.items():
        # pin end in sheet coordinates (symbol y axis points up)
        rx, ry = px * ca - py * sa, px * sa + py * ca
        ex, ey = round(x + rx, 2), round(y - ry, 2)
        net = c['nets'].get(pn)
        key = (ex, ey)
        if key in seen:
            assert seen[key] == net, (c['ref'], pn, net, seen[key]); continue
        seen[key] = net
        if pn in c['nc'] or net is None:
            ncs.append((ex, ey)); continue
        # outward direction = pin angle + 180 (+ symbol rotation)
        d = math.radians(pa + 180 + rot); dx, dy = round(math.cos(d)), -round(math.sin(d))
        sx, sy = round(ex + dx * STUB, 2), round(ey + dy * STUB, 2)
        wires.append(((ex, ey), (sx, sy)))
        ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
        labels.append((net, sx, sy, ang))
    unused = set(c['nets']) - set(pins)
    assert not unused, (c['ref'], unused)

# PWR_FLAGs for nets that feed power_in pins
pwr_lid = 'power:PWR_FLAG'
libs[pwr_lid] = getsym('power', 'PWR_FLAG')
for i, net in enumerate(PWRFLAGS):
    x, y = snap(150 + (i % 3) * 15), snap(15 + (i // 3) * 80 + (0 if i < 3 else 0))
    x, y = snap(300 + (i % 3) * 20), snap(20 + (i // 3) * 8)
    items.append(f'\t(symbol (lib_id "{pwr_lid}") (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{U()}")\n'
                 f'\t\t(property "Reference" "#FLG{i+1:02d}" (at {x:.2f} {y-3:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                 f'\t\t(property "Value" "PWR_FLAG" (at {x:.2f} {y-3.81:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                 f'\t\t(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                 f'\t\t(property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                 f'\t\t(pin "1" (uuid "{U()}"))\n\t\t(instances (project "{PROJ}" (path "/{ROOTU}" (reference "#FLG{i+1:02d}") (unit 1))))\n\t)\n')
    wires.append(((x, y), (x, y + 2.54)))
    labels.append((net, x, round(y + 2.54, 2), 270))

texts = [
    (30, 30, 'AC INPUT 100-220 VAC 60 Hz (85-264 VAC usable). MAINS - HAZARDOUS VOLTAGE', 2.0),
    (30, 35, 'F1 then RV1 (thermally protected) and C1 (X2) across L-N. PE to J1-3, H1 and all module FG pads.', 1.5),
    (30, 145, 'PS1 / PS2: MEAN WELL LOP-300-24. AC by harness J2/J3 -> CN1 (VHR-3N, pos. 1 and 3, 18 AWG).', 1.5),
    (30, 150, 'DC by harness CN2 -> J4/J6 (VHR-6N, 6 x 18 AWG). FG = 3 plated mounting pads; 4th hole insulated (nylon).', 1.5),
    (30, 155, 'Modules provide reinforced (2xMOPP) mains-to-output insulation. COM1/COM2 are NOT connected to PE, N or each other.', 1.5),
    (150, 30, 'CHANNEL 1 (SELV, isolated): 24 V / 5 A. Q1 = reverse-current blocking FET, U1 = eFuse (I(OL) %.1f A, OVP %.1f V, UVLO %.1f V)' % (DV['I_OL'], DV['V_OV'], DV['V_UV']), 1.5),
    (150, 110, 'CHANNEL 2 (SELV, isolated): identical to channel 1, own module, own eFuse, own ground COM2', 1.5),
    (300, 12, 'PWR_FLAG: nets driven by module outputs through harness', 1.27),
]

# ---------------------------------------------------------------------------------------- write files
s = f'(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n\t(uuid "{ROOTU}")\n\t(paper "A2")\n'
s += ('\t(title_block (title "EPS-24DC v1 - Embeddable dual isolated 24 V / 5 A power supply") (date "2026-12-04") (rev "0.1 PROTOTYPE")\n'
      '\t\t(company "Engineering prototype - not safety reviewed, not certified")\n'
      '\t\t(comment 1 "Generated by scripts/gen_schematic.py - edit the script, not this file")\n'
      '\t\t(comment 2 "2 x Mean Well LOP-300-24 + per-channel TI TPS26631 eFuse protection")\n'
      '\t\t(comment 3 "Isolation: mains-SELV reinforced (modules), SELV-SELV functional, see calculations/isolation_analysis.md"))\n')
s += '\t(lib_symbols\n' + ''.join('\t' + b.replace('\n', '\n\t') + '\n' for b, _ in libs.values()) + '\t)\n'
for a, b in wires:
    s += f'\t(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) (stroke (width 0) (type default)) (uuid "{U()}"))\n'
for net, x, y, ang in labels:
    just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
    s += f'\t(label "{net}" (at {x:.2f} {y:.2f} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{U()}"))\n'
for x, y in ncs:
    s += f'\t(no_connect (at {x:.2f} {y:.2f}) (uuid "{U()}"))\n'
for x, y, t, sz in texts:
    s += f'\t(text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {sz} {sz})) (justify left bottom)) (uuid "{U()}"))\n'
s += ''.join(items)
s += '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n'
open(os.path.join(HW, PROJ + '.kicad_sch'), 'w').write(s)
open(os.path.join(HW, 'symbols', 'eps24.kicad_sym'), 'w').write(CUSTOM_LIB)
open(os.path.join(HW, 'sym-lib-table'), 'w').write('(sym_lib_table\n\t(version 7)\n\t(lib (name "eps24") (type "KiCad") (uri "${KIPRJMOD}/symbols/eps24.kicad_sym") (options "") (descr "EPS-24DC project symbols"))\n)\n')
open(os.path.join(HW, 'fp-lib-table'), 'w').write('(fp_lib_table\n\t(version 7)\n\t(lib (name "eps24") (type "KiCad") (uri "${KIPRJMOD}/footprints/eps24.pretty") (options "") (descr "EPS-24DC project footprints"))\n)\n')
json.dump(dict(root_uuid=ROOTU), open(os.path.join(HW, '.gen_state.json'), 'w'))
print(f'{len(COMPS)} components, {len(labels)} labels, {len(ncs)} no-connects')
