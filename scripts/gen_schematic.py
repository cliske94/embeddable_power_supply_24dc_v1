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
# project symbols copied from a KiCad library: name -> (source lib, source symbol, edits applied to the flattened block)
CUSTOM_FROM = {
    # XP Power ITQ06 single-output, -H (3 kVDC) option. The library has the 3.3 V model; the 5 V model has the same pinout.
    # -Vout is made passive: both converters return to the one logic ground, and two power outputs on one net is an ERC error.
    'ITQ2405SA-H': ('Converter_DCDC', 'ITQ2403SA-H', [('"ITQ2403SA-H', '"ITQ2405SA-H'),
                    ('Single Output Voltage 3.3V, ±1500mA', 'Single Output Voltage 5V, 1200mA'),
                    (re.compile(r'\(pin power_out (line[^(]*\(at [-\d. ]+\)(?:(?!\(pin ).)*?\(number "7")', re.S), r'(pin passive \1')]),
}
def getsym(lib, name):
    """returns (block renamed to lib:name with 'extends' flattened, pins{num: (x, y, angle)})"""
    global CUSTOM_LIB
    if lib == 'eps24' and ('(symbol "%s"' % name) not in CUSTOM_LIB:
        slib, sname, edits = CUSTOM_FROM.get(name, ('Transistor_FET', name, []))
        flat, _ = getsym(slib, sname)
        flat = flat.replace('(symbol "%s:%s"' % (slib, sname), '(symbol "%s"' % sname, 1)
        for a, b in edits:
            if isinstance(a, str):
                assert a in flat, (name, a)
                flat = flat.replace(a, b)
            else:
                flat, k = a.subn(b, flat)
                assert k == 1, (name, a.pattern, k)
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
        pins[pm.group(4)] = (x, y, a, 'hide' in pm.group(3).split('(name')[0], pm.group(1))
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
          '18': V + 'OUT', '19': V + 'OUT', '20': V + 'OUT', '13': V + 'SHDN', '14': V + 'IMON'},
         dict(Manufacturer='Texas Instruments', MPN='TPS26631PWPR', Description='60 V 6 A industrial eFuse, OVP cut-off, 2x pulse'),
         (X + 75, Y + 25, 0), nc=('17',))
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

# --- v2: per-channel isolated monitor (references n01..n99: 101.. = channel 1, 201.. = channel 2) ---------------------
# Lives on the channel side (netclass S1/S2) except the logic-side pins of the two parts that bridge the barrier:
#   PSn01 (XP ITQ2405SA-H, 3 kVDC) feeds the logic domain from this channel, Un03 (TI ISO1644, 5 kVrms) carries I2C + 3 GPIO.
# Fail-safe: ISO1644 GPIO outputs go LOW when their input side is unpowered or the input floats (datasheet table 8-1),
# so the shut-down request is active HIGH through an inverting BSS138: a dead or resetting logic side leaves the output ON.
R0805 = 'Resistor_SMD:R_0805_2012Metric'; C0805 = 'Capacitor_SMD:C_0805_2012Metric'; C1210 = 'Capacitor_SMD:C_1210_3225Metric'
MLCC100N = dict(Manufacturer='Murata', MPN='GRM188R71H104KA93D', Description='100 nF 50 V X7R 0603')
MLCC10U = dict(Manufacturer='Murata', MPN='GRM21BR61A106KE19L', Description='10 uF 10 V X5R 0805')
def monitor(n, X, Y):
    V, G, b = 'V%d_' % n, 'COM%d' % n, 100 * n
    R = lambda k: 'R%d' % (b + k); C = lambda k: 'C%d' % (b + k)
    L5, SDA, SCL = 'LG_5V%s' % 'AB'[n - 1], 'LG_SDA%d' % n, 'LG_SCL%d' % n
    # isolated auxiliary supply for the logic domain, fed from the module output before the eFuse (comms survive an eFuse trip)
    comp('F%d' % (b + 1), 'Device', 'Fuse', '0.5A 63V', 'Fuse:Fuse_1206_3216Metric', {'1': V + 'RAW', '2': V + 'AUX'},
         dict(Manufacturer='Littelfuse', MPN='0466.500NR', Description='Fast 0.5 A 63 V 1206: limits a fault in the auxiliary circuits to the module output'), (X, Y + 15, 90))
    comp('C%d' % (b + 1), 'Device', 'C', '10u 50V X7R', C1210, {'1': V + 'AUX', '2': G},
         dict(Manufacturer='Murata', MPN='GRM32ER71H106KA12L', Description='ITQ input capacitor (datasheet: 10 uF)'), (X + 12, Y + 15, 0))
    comp('PS%d' % (b + 1), 'eps24', 'ITQ2405SA-H', 'ITQ2405SA-H', 'eps24:XP_ITQ_SIP7_Pad1.5',
         {'1': G, '2': V + 'AUX', '6': L5, '7': 'LG_GND'},
         dict(Manufacturer='XP Power', MPN='ITQ2405SA-H', Description='6 W isolated DC/DC 9-36 V in, 5 V 1.2 A out, 3000 VDC (-H). Channel side: pins 1-3; logic side: 6-8'),
         (X + 30, Y + 15, 0), nc=('3', '8'))
    comp('C%d' % (b + 2), 'Device', 'C', '10u 10V', C0805, {'1': L5, '2': 'LG_GND'}, dict(MLCC10U), (X + 48, Y + 15, 0))
    comp('D%d' % (b + 1), 'Device', 'D_Schottky', 'SS14', 'Diode_SMD:D_SMA', {'2': L5, '1': 'LG_5V'},
         dict(Manufacturer='onsemi', MPN='SS14', Description='Schottky 1 A 40 V: ORs the two isolated 5 V rails'), (X + 58, Y + 15, 180))
    comp('U%d' % (b + 1), 'Regulator_Linear', 'LM2936-3.3', 'LM2936MP-3.3', 'Package_TO_SOT_SMD:SOT-223-3_TabPin2',
         {'1': V + 'AUX', '2': G, '3': V + '3V3'},
         dict(Manufacturer='Texas Instruments', MPN='LM2936MP-3.3/NOPB', Description='40 V LDO 50 mA, channel-side 3.3 V for ADC and isolator side 1'), (X + 80, Y + 15, 0))
    comp('C%d' % (b + 3), 'Device', 'C', '1u 100V X7R', C1206, {'1': V + 'AUX', '2': G}, dict(Manufacturer='Murata', MPN='GRM31CR72A105KA01L'), (X + 68, Y + 15, 0))
    comp('C%d' % (b + 4), 'Device', 'C_Polarized', '10u 16V Ta', 'Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A', {'1': V + '3V3', '2': G},
         dict(Manufacturer='KEMET', MPN='T491A106K016AT', Description='Tantalum 10 uF: LM2936 needs ESR 0.3-8 ohm for stability (datasheet)'), (X + 95, Y + 15, 0))
    # ADC: AIN0 = eFuse IMON, AIN1 = terminal voltage, AIN2 = module voltage, AIN3 = NTC near the eFuse
    comp('U%d' % (b + 2), 'Analog_ADC', 'ADS1115IDGS', 'ADS1115IDGS', 'Package_SO:TSSOP-10_3x3mm_P0.5mm',
         {'1': G, '3': G, '4': V + 'IMONF', '5': V + 'VSNS', '6': V + 'RSNS', '7': V + 'NTC', '8': V + '3V3', '9': V + 'SDA', '10': V + 'SCL'},
         dict(Manufacturer='Texas Instruments', MPN='ADS1115IDGSR', Description='16-bit 4-ch I2C ADC, address 0x48 (ADDR = COM)'), (X + 20, Y + 50, 0), nc=('2',))
    comp('C%d' % (b + 5), 'Device', 'C', '100n', C0603, {'1': V + '3V3', '2': G}, dict(MLCC100N), (X + 40, Y + 50, 0))
    comp(R(6), 'Device', 'R', '10k 0.1%', R0603, {'1': V + 'IMON', '2': G},
         dict(Manufacturer='YAGEO', MPN='RT0603BRD0710KL', Description='IMON: 27.9 uA/A x 10 k = 0.279 V/A (6.42 A -> 1.94 V; 2x pulse 12.8 A -> 3.9 V)'), (X + 50, Y + 50, 0))
    comp(R(7), 'Device', 'R', '1k', R0603, {'1': V + 'IMON', '2': V + 'IMONF'}, yageo('1k'), (X + 58, Y + 45, 90))
    comp(C(8), 'Device', 'C', '10n', C0603, {'1': V + 'IMONF', '2': G}, dict(Manufacturer='Murata', MPN='GRM188R71H103KA01D'), (X + 66, Y + 50, 0))
    comp(R(8), 'Device', 'R', '100k', R0603, {'1': 'VCC%d' % n, '2': V + 'VSNS'}, yageo('100k'), (X + 74, Y + 50, 0))
    comp(R(9), 'Device', 'R', '10k', R0603, {'1': V + 'VSNS', '2': G}, yageo('10k'), (X + 82, Y + 50, 0))
    comp(C(9), 'Device', 'C', '100n', C0603, {'1': V + 'VSNS', '2': G}, dict(MLCC100N), (X + 90, Y + 50, 0))
    # module-voltage sense taken after F n01 (V_AUX): at most ~20 mV below V_RAW (fuse ~0.3 ohm x 60 mA)
    comp(R(10), 'Device', 'R', '100k', R0603, {'1': V + 'AUX', '2': V + 'RSNS'}, yageo('100k'), (X + 98, Y + 50, 0))
    comp(R(11), 'Device', 'R', '10k', R0603, {'1': V + 'RSNS', '2': G}, yageo('10k'), (X + 106, Y + 50, 0))
    comp(C(10), 'Device', 'C', '100n', C0603, {'1': V + 'RSNS', '2': G}, dict(MLCC100N), (X + 114, Y + 50, 0))
    comp('TH%d' % (b + 1), 'Device', 'Thermistor', '10k NTC', R0603, {'1': V + 'NTC', '2': G},
         dict(Manufacturer='Murata', MPN='NCP18XH103F03RB', Description='NTC 10 k B3380, placed next to the eFuse'), (X + 122, Y + 50, 0))
    comp(R(12), 'Device', 'R', '10k', R0603, {'1': V + '3V3', '2': V + 'NTC'}, yageo('10k'), (X + 130, Y + 50, 0))
    # isolator, fault sensing, shut-down
    comp('U%d' % (b + 3), 'Isolator', 'ISO1644DWR', 'ISO1644DWR', 'eps24:SOIC-16W_7.5x10.3mm_P1.27mm_SlotSilk',
         {'1': V + '3V3', '2': G, '8': G, '3': V + 'SDA', '6': V + 'SCL', '4': V + 'FLTS', '5': V + '3V3', '7': V + 'OFF',
          '16': 'LG_3V3', '9': 'LG_GND', '15': 'LG_GND', '14': SDA, '11': SCL, '13': 'LG_FLT%d' % n, '12': 'LG_OK%d' % n, '10': 'LG_OFF%d' % n},
         dict(Manufacturer='Texas Instruments', MPN='ISO1644DWR', Description='5 kVrms I2C isolator + 2 fwd/1 rev GPIO, SOIC-16W (8 mm creepage). '
              'INA = FLT sense, INB tied high = channel monitor alive, OUT = shut-down request'), (X + 30, Y + 85, 0))
    comp(C(6), 'Device', 'C', '100n', C0603, {'1': V + '3V3', '2': G}, dict(MLCC100N), (X + 5, Y + 85, 0))
    comp(C(7), 'Device', 'C', '100n', C0603, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC100N), (X + 55, Y + 85, 0))
    comp(R(1), 'Device', 'R', '4.7k', R0603, {'1': V + '3V3', '2': V + 'SDA'}, yageo('4.7k'), (X + 65, Y + 85, 0))
    comp(R(2), 'Device', 'R', '4.7k', R0603, {'1': V + '3V3', '2': V + 'SCL'}, yageo('4.7k'), (X + 73, Y + 85, 0))
    comp(R(3), 'Device', 'R', '2.2k', R0603, {'1': 'LG_3V3', '2': SDA}, yageo('2.2k'), (X + 81, Y + 85, 0))
    comp(R(4), 'Device', 'R', '2.2k', R0603, {'1': 'LG_3V3', '2': SCL}, yageo('2.2k'), (X + 89, Y + 85, 0))
    comp('Q%d' % (b + 1), 'eps24', 'BSS138', 'BSS138', 'Package_TO_SOT_SMD:SOT-23', {'1': V + 'OFF', '2': G, '3': V + 'SHDN'},
         dict(Manufacturer='onsemi', MPN='BSS138', Description='Pulls eFuse SHDN low when the logic requests OFF (inverting, fail-safe ON)'), (X + 100, Y + 85, 0))
    comp(R(5), 'Device', 'R', '100k', R0603, {'1': V + 'OFF', '2': G}, yageo('100k'), (X + 110, Y + 85, 0))
    comp('D%d' % (b + 2), 'Device', 'D_Schottky', 'BAT54WS', 'Diode_SMD:D_SOD-323', {'1': V + 'FLT', '2': V + 'FLTS'},
         dict(Manufacturer='Nexperia', MPN='BAT54WS', Description='Reads the 24 V-side FLT node (shared with the fault LED) as 3.3 V logic'), (X + 120, Y + 85, 0))
    comp(R(13), 'Device', 'R', '10k', R0603, {'1': V + '3V3', '2': V + 'FLTS'}, yageo('10k'), (X + 130, Y + 85, 0))
    PWRFLAGS.append(V + 'AUX')

monitor(1, 360, 15)
monitor(2, 360, 115)

# --- v2: network / logic domain (netclass LOG, nets /LG_*), references 3xx --------------------------------------------
# SELV, floating: isolated from COM1 and COM2 by PS101/PS201 + U103/U203, from the Ethernet cable by the jack's magnetics.
# MCU STM32G0B1CBT6 + WIZnet W5500 (hardwired TCP/IP, SPI) -> Modbus TCP on port 502. Circuit around the W5500 follows
# WIZnet "W5500-Ref-RJ45WithMag" (w5500_sch_v110_use_mag_.pdf, 2015-09-25).
def lg(ref, lib, sym, val, fp, nets, props, at, nc=()):
    comp(ref, lib, sym, val, fp, nets, props, at, nc)
LX, LY = 30, 230
# power: diode-OR of the two isolated 5 V rails -> 3.3 V
lg('C301', 'Device', 'C', '22u 10V', 'Capacitor_SMD:C_1206_3216Metric', {'1': 'LG_5V', '2': 'LG_GND'},
   dict(Manufacturer='Murata', MPN='GRM31CR61A226KE19L', Description='22 uF 10 V X5R 1206'), (LX, LY + 10, 0))
lg('U301', 'Regulator_Linear', 'AP7361C-33E', 'AP7361C-33E', 'Package_TO_SOT_SMD:SOT-223-3_TabPin2', {'1': 'LG_5V', '2': 'LG_GND', '3': 'LG_3V3'},
   dict(Manufacturer='Diodes Inc.', MPN='AP7361C-33E-13', Description='1 A LDO 3.3 V, SOT-223, stable with MLCC'), (LX + 15, LY + 10, 0))
lg('C302', 'Device', 'C', '10u 10V', C0805, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC10U), (LX + 30, LY + 10, 0))
lg('C303', 'Device', 'C', '100n', C0603, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC100N), (LX + 38, LY + 10, 0))
# MCU
MCU = {'4': 'LG_3V3', '5': 'LG_3V3', '6': 'LG_3V3', '7': 'LG_GND', '10': 'LG_NRST',
       # pins chosen by side so each signal leaves the MCU towards its destination (MCU rotated 90 deg on the board):
       # top side -> CH1 isolator U103, bottom side -> CH2 isolator U203 / UI corner, right side -> W5500
       '25': 'LG_SCL1', '26': 'LG_SDA1', '27': 'LG_FLT1', '28': 'LG_OK1', '30': 'LG_OFF1',     # I2C2 PB13/PB14, PB15, PA8, PC6
       '47': 'LG_SCL2', '48': 'LG_SDA2', '8': 'LG_FLT2', '9': 'LG_OK2', '11': 'LG_OFF2',       # I2C1 PB8/PB9, PF0, PF1, PA0
       '13': 'LG_TXD', '14': 'LG_RXD', '15': 'LG_INT', '16': 'LG_SCK', '17': 'LG_MISO', '18': 'LG_MOSI', '19': 'LG_CS', '12': 'LG_ETHRST',
       '35': 'LG_SWDIO', '36': 'LG_SWCLK', '1': 'LG_BTN', '2': 'LG_LEDRUN', '3': 'LG_LEDNET'}
MCU = {k: v for k, v in MCU.items() if v}
lg('U302', 'MCU_ST_STM32G0', 'STM32G0B1CBTx', 'STM32G0B1CBT6', 'Package_QFP:LQFP-48_7x7mm_P0.5mm', MCU,
   dict(Manufacturer='STMicroelectronics', MPN='STM32G0B1CBT6', Description='Cortex-M0+ 64 MHz, 128 kB flash, 144 kB RAM, LQFP-48'), (LX + 80, LY + 60, 0))
for i, (ref, val, net, mpn) in enumerate([('C304', '100n', 'LG_3V3', MLCC100N), ('C305', '4.7u', 'LG_3V3', None), ('C306', '100n', 'LG_3V3', MLCC100N),
                                          ('C307', '100n', 'LG_NRST', MLCC100N)]):
    p = dict(mpn) if mpn else dict(Manufacturer='Murata', MPN='GRM188R61A475KE15D', Description='4.7 uF 10 V X5R 0603')
    lg(ref, 'Device', 'C', val, C0603, {'1': net, '2': 'LG_GND'}, p, (LX + 30 + 8 * i, LY + 40, 0))
lg('J301', 'Connector', 'Conn_ARM_JTAG_SWD_10', 'SWD', 'Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical',
   {'1': 'LG_3V3', '2': 'LG_SWDIO', '3': 'LG_GND', '4': 'LG_SWCLK', '5': 'LG_GND', '9': 'LG_GND', '10': 'LG_NRST'},
   dict(Manufacturer='Samtec', MPN='FTSH-105-01-L-DV-K', Description='Cortex 10-pin 1.27 mm SWD header (ST-LINK V3 / J-Link)'), (LX + 20, LY + 110, 0))
lg('J302', 'Connector_Generic', 'Conn_01x03', 'UART 3V3', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
   {'1': 'LG_GND', '2': 'LG_TXD', '3': 'LG_RXD'}, dict(Manufacturer='Amphenol', MPN='77311-118-03LF', Description='Service console 115200 8N1, 3.3 V logic: 1 GND, 2 TX (out), 3 RX (in)'), (LX + 20, LY + 140, 0))
lg('SW301', 'Switch', 'SW_Push', 'FACTORY RESET', 'Button_Switch_SMD:SW_SPST_TL3342', {'1': 'LG_BTN', '2': 'LG_GND'},
   dict(Manufacturer='E-Switch', MPN='TL3342F160QG', Description='Held 5 s at power-up: restore default network settings'), (LX + 45, LY + 140, 0))
for i, (dref, rref, col, mpn, net) in enumerate([('D301', 'R301', 'GRN RUN', 'LTST-C191KGKT', 'LG_LEDRUN'), ('D302', 'R302', 'YEL MODBUS', 'LTST-C191KSKT', 'LG_LEDNET')]):
    lg(rref, 'Device', 'R', '1k', R0603, {'1': 'LG_3V3', '2': 'LG_LED%d' % (i + 1)}, yageo('1k'), (LX + 60 + 20 * i, LY + 120, 0))
    lg(dref, 'Device', 'LED', col, LED, {'2': 'LG_LED%d' % (i + 1), '1': net}, dict(Manufacturer='Lite-On', MPN=mpn), (LX + 60 + 20 * i, LY + 140, 270))
lg('U303', 'Memory_EEPROM', '24AA02E-OT', '24AA02E48', 'Package_TO_SOT_SMD:SOT-23-5', {'1': 'LG_SCL1', '2': 'LG_GND', '3': 'LG_SDA1', '4': 'LG_3V3'},
   dict(Manufacturer='Microchip', MPN='24AA02E48T-I/OT', Description='2 kbit EEPROM with factory EUI-48 MAC address (0xFA-0xFF), I2C 0x50'), (LX + 120, LY + 130, 0), nc=('5',))
lg('C308', 'Device', 'C', '100n', C0603, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC100N), (LX + 140, LY + 130, 0))
# Ethernet controller
W = {'1': 'LG_TXN', '2': 'LG_TXP', '3': 'LG_GND', '4': 'LG_3V3A', '5': 'LG_RXN', '6': 'LG_RXP', '8': 'LG_3V3A', '9': 'LG_GND',
     '10': 'LG_EXRES', '11': 'LG_3V3A', '14': 'LG_GND', '15': 'LG_3V3A', '16': 'LG_GND', '17': 'LG_3V3A', '19': 'LG_GND',
     '20': 'LG_TOCAP', '21': 'LG_3V3A', '22': 'LG_1V2', '23': 'LG_GND', '25': 'LG_LINK', '27': 'LG_ACT', '28': 'LG_3V3', '29': 'LG_GND',
     '30': 'LG_XI', '31': 'LG_XO', '32': 'LG_CS', '33': 'LG_SCK', '34': 'LG_MISO', '35': 'LG_MOSI', '36': 'LG_INT', '37': 'LG_ETHRST', '48': 'LG_GND'}
lg('U304', 'Interface_Ethernet', 'W5500', 'W5500', 'Package_QFP:LQFP-48_7x7mm_P0.5mm', W,
   dict(Manufacturer='WIZnet', MPN='W5500', Description='Hardwired TCP/IP 10/100 Ethernet MAC+PHY, SPI up to 80 MHz, 8 sockets'), (LX + 230, LY + 60, 0),
   nc=('7', '12', '13', '18', '24', '26', '38', '39', '40', '41', '42', '43', '44', '45', '46', '47'))
lg('L301', 'Device', 'FerriteBead', '120R@100M', 'Inductor_SMD:L_0603_1608Metric', {'1': 'LG_3V3', '2': 'LG_3V3A'},
   dict(Manufacturer='Murata', MPN='BLM18PG121SN1D', Description='Ferrite 120 ohm @ 100 MHz, 2 A: digital -> analog 3.3 V (WIZnet ref)'), (LX + 160, LY + 10, 90))
for i, ref in enumerate(['C309', 'C310', 'C311', 'C312', 'C313', 'C314']):
    lg(ref, 'Device', 'C', '100n', C0603, {'1': 'LG_3V3A', '2': 'LG_GND'}, dict(MLCC100N), (LX + 175 + 8 * i, LY + 10, 0))
lg('C315', 'Device', 'C', '10u 10V', C0805, {'1': 'LG_3V3A', '2': 'LG_GND'}, dict(MLCC10U), (LX + 223, LY + 10, 0))
lg('C316', 'Device', 'C', '10u 10V', C0805, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC10U), (LX + 231, LY + 10, 0))
lg('C317', 'Device', 'C', '100n', C0603, {'1': 'LG_3V3', '2': 'LG_GND'}, dict(MLCC100N), (LX + 239, LY + 10, 0))
lg('R303', 'Device', 'R', '12.4k 1%', R0603, {'1': 'LG_EXRES', '2': 'LG_GND'}, yageo('12.4k'), (LX + 190, LY + 110, 0))
lg('C318', 'Device', 'C', '4.7u', C0603, {'1': 'LG_TOCAP', '2': 'LG_GND'},
   dict(Manufacturer='Murata', MPN='GRM188R61A475KE15D', Description='TOCAP 4.7 uF, trace to pin 20 as short as possible'), (LX + 198, LY + 110, 0))
lg('C319', 'Device', 'C', '10n', C0603, {'1': 'LG_1V2', '2': 'LG_GND'}, dict(Manufacturer='Murata', MPN='GRM188R71H103KA01D'), (LX + 206, LY + 110, 0))
lg('R304', 'Device', 'R', '10k', R0603, {'1': 'LG_3V3', '2': 'LG_ETHRST'}, yageo('10k'), (LX + 214, LY + 110, 0))
lg('Y301', 'Device', 'Crystal', '25MHz', 'Crystal:Crystal_SMD_HC49-SD', {'1': 'LG_XI', '2': 'LG_XO'},
   dict(Manufacturer='Abracon', MPN='ABLS-25.000MHZ-B4-T', Description='25 MHz HC-49/US SMD, CL 18 pF, +-30 ppm, 1 mW max drive (W5500 asks 59 uW/MHz)'), (LX + 230, LY + 140, 0))
lg('R305', 'Device', 'R', '1M', R0603, {'1': 'LG_XI', '2': 'LG_XO'}, yageo('1M'), (LX + 230, LY + 125, 90))
lg('C320', 'Device', 'C', '18p C0G', C0603, {'1': 'LG_XI', '2': 'LG_GND'}, dict(Manufacturer='Murata', MPN='GRM1885C1H180JA01D'), (LX + 218, LY + 150, 0))
lg('C321', 'Device', 'C', '18p C0G', C0603, {'1': 'LG_XO', '2': 'LG_GND'}, dict(Manufacturer='Murata', MPN='GRM1885C1H180JA01D'), (LX + 242, LY + 150, 0))
# MDI: TX biased to 3V3A through 49.9 ohm, centre tap through 10 ohm + 22 nF; RX AC-coupled (6.8 nF) with 49.9 ohm to the RCT node
lg('R306', 'Device', 'R', '49.9 1%', R0603, {'1': 'LG_3V3A', '2': 'LG_TXP'}, yageo('49.9'), (LX + 280, LY + 30, 0))
lg('R307', 'Device', 'R', '49.9 1%', R0603, {'1': 'LG_3V3A', '2': 'LG_TXN'}, yageo('49.9'), (LX + 288, LY + 30, 0))
lg('R308', 'Device', 'R', '10 1%', R0603, {'1': 'LG_3V3A', '2': 'LG_TCT'}, yageo('10'), (LX + 296, LY + 30, 0))
lg('C322', 'Device', 'C', '22n', C0603, {'1': 'LG_TCT', '2': 'LG_GND'}, dict(Manufacturer='Murata', MPN='GRM188R71H223KA01D'), (LX + 304, LY + 30, 0))
lg('C323', 'Device', 'C', '6.8n', C0603, {'1': 'LG_RXP', '2': 'LG_RDP'}, dict(Manufacturer='Murata', MPN='GRM188R71H682KA01D'), (LX + 280, LY + 85, 90))
lg('C324', 'Device', 'C', '6.8n', C0603, {'1': 'LG_RXN', '2': 'LG_RDN'}, dict(Manufacturer='Murata', MPN='GRM188R71H682KA01D'), (LX + 280, LY + 100, 90))
lg('R309', 'Device', 'R', '49.9 1%', R0603, {'1': 'LG_RXP', '2': 'LG_RCT'}, yageo('49.9'), (LX + 268, LY + 120, 0))
lg('R310', 'Device', 'R', '49.9 1%', R0603, {'1': 'LG_RXN', '2': 'LG_RCT'}, yageo('49.9'), (LX + 276, LY + 120, 0))
lg('C325', 'Device', 'C', '10n', C0603, {'1': 'LG_RCT', '2': 'LG_GND'}, dict(Manufacturer='Murata', MPN='GRM188R71H103KA01D'), (LX + 284, LY + 120, 0))
lg('J303', 'Connector', 'RJ45_Hanrun_HR911105A_Horizontal', 'ETH MODBUS/TCP', 'Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal',
   {'1': 'LG_TXP', '2': 'LG_TXN', '4': 'LG_TCT', '3': 'LG_RDP', '6': 'LG_RDN', '5': 'LG_RCT', '8': 'LG_SHIELD', 'SH': 'LG_SHIELD',
    '12': 'LG_3V3', '11': 'LG_LEDYK', '9': 'LG_3V3', '10': 'LG_LEDGK'},
   dict(Manufacturer='HanRun', MPN='HR911105A', Description='RJ45 with 10/100 magnetics (1500 Vrms) and LEDs; pins 9/12 LED anodes (green/yellow)'), (LX + 330, LY + 60, 0), nc=('7',))
lg('R311', 'Device', 'R', '330', R0603, {'1': 'LG_LEDGK', '2': 'LG_LINK'}, yageo('330'), (LX + 330, LY + 110, 0))
lg('R312', 'Device', 'R', '330', R0603, {'1': 'LG_LEDYK', '2': 'LG_ACT'}, yageo('330'), (LX + 340, LY + 110, 0))
lg('C326', 'Device', 'C', '1n 2kV', 'Capacitor_SMD:C_1808_4520Metric', {'1': 'LG_SHIELD', '2': 'LG_GND'},
   dict(Manufacturer='KEMET', MPN='C1808C102KGRACTU', Description='1 nF 2 kV X7R 1808: cable shield to logic ground (HF only)'), (LX + 350, LY + 110, 0))
lg('R313', 'Device', 'R', '1M', 'Resistor_SMD:R_1206_3216Metric', {'1': 'LG_SHIELD', '2': 'LG_GND'},
   dict(Manufacturer='YAGEO', MPN='RC1206FR-071ML', Description='Static bleed, cable shield to logic ground'), (LX + 360, LY + 110, 0))
PWRFLAGS.extend(['LG_5V', 'LG_GND', 'LG_3V3A', 'LG_SHIELD'])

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
    for pn, (px, py, pa, hidden, ptype) in pins.items():
        # pin end in sheet coordinates (symbol y axis points up)
        rx, ry = px * ca - py * sa, px * sa + py * ca
        ex, ey = round(x + rx, 2), round(y - ry, 2)
        net = c['nets'].get(pn)
        key = (ex, ey)
        if key in seen:
            assert seen[key] == net, (c['ref'], pn, net, seen[key]); continue
        seen[key] = net
        if pn in c['nc'] or net is None:
            if ptype != 'no_connect': ncs.append((ex, ey))   # a no-connect pin type needs no flag (ERC: dangling flag)
            continue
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
    (360, 10, 'v2 CHANNEL 1 MONITOR (S1 side, refs 1xx): PS101 + U103 are the only parts bridging S1 <-> logic (3 kVDC / 5 kVrms)', 1.5),
    (360, 110, 'v2 CHANNEL 2 MONITOR (S2 side, refs 2xx): identical to channel 1, own fuse, LDO, ADC (0x48 on its own bus) and isolator', 1.5),
    (360, 212, 'Fail-safe: ISO1644 outputs default LOW when their input side is unpowered, so OFF is active HIGH (Qn01 inverts): no logic power = outputs stay ON', 1.27),
    (30, 222, 'v2 NETWORK / LOGIC DOMAIN (SELV, floating; refs 3xx): STM32G0B1 + W5500, Modbus TCP port 502. Powered from either channel (PS101/PS201 diode-ORed)', 2.0),
    (30, 226, 'Isolation: from COM1/COM2 by PS101, PS201 (3 kVDC) and U103, U203 (5 kVrms); from the cable by the HR911105A magnetics (1500 Vrms). Not connected to PE.', 1.5),
    (250, 395, 'W5500 circuit per WIZnet W5500-Ref-RJ45WithMag (2015-09-25): TX 2 x 49.9R to 3V3A + TCT 10R/22nF, RX 6.8nF AC coupling + 2 x 49.9R to RCT/10nF', 1.27),
]

# ---------------------------------------------------------------------------------------- write files
s = f'(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n\t(uuid "{ROOTU}")\n\t(paper "A1")\n'
s += ('\t(title_block (title "EPS-24DC v2 - Embeddable dual isolated 24 V / 5 A power supply, Modbus TCP") (date "2026-12-07") (rev "0.2 PROTOTYPE")\n'
      '\t\t(company "Engineering prototype - not safety reviewed, not certified")\n'
      '\t\t(comment 1 "Generated by scripts/gen_schematic.py - edit the script, not this file")\n'
      '\t\t(comment 2 "2 x Mean Well LOP-300-24 + per-channel TI TPS26631 eFuse protection")\n'
      '\t\t(comment 3 "Isolation: mains-SELV reinforced (modules), SELV-SELV functional, see calculations/isolation_analysis.md")\n'
      '\t\t(comment 4 "v2: isolated Ethernet / Modbus TCP logic domain (STM32G0B1 + W5500), per-channel isolated monitoring and remote OFF"))\n')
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
