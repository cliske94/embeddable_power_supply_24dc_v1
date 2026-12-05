#!/usr/bin/env python3
"""Engineering calculations for the embeddable dual isolated 24 V supply (EPS-24DC v1).

Writes calculations/power_budget.md, thermal_analysis.md, protection_analysis.md,
isolation_analysis.md and calculations/design_values.json (consumed by the schematic generator).

Pure standard-library Python. Every number that comes from a datasheet is tagged with its source;
every assumption is listed in the ASSUMPTIONS table of each output file.
Run:  python3 scripts/design_calcs.py
"""
import json, math, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALC = os.path.join(ROOT, 'calculations')
TODAY = '2026-12-04'

# ----------------------------------------------------------------------------------------------
# Datasheet data (source in comment). Mean Well LOP-300-SPEC 2026-09-02 (datasheets/LOP-300-SPEC.pdf)
LOP300 = dict(
    vout=24.0, i_conv=7.5, p_conv=180.0, p_fan=300.0, i_peak=12.5,  # peak 3 s
    ripple_mvpp=200, tol=0.02, line_reg=0.005, load_reg=0.01, eff_typ=0.93,  # 230 VAC, full load
    ovp=(26.4, 31.2), olp=(1.05, 1.80),  # OLP x rated power, hiccup
    withstand=dict(io='4 kVAC', ifg='2 kVAC', ofg='1.5 kVAC'),
    leak_class1_uA=500,
    inrush_cold=dict(v115=40, v230=80),
    # Derating curve (convection, horizontal mounting), read from the datasheet graph:
    #   115 VAC: 180 W flat to 45 C, then linear to 80 W at 70 C
    #   230 VAC: 180 W flat to 50 C, then linear to 80 W at 70 C
    #   Output derating vs input voltage: 70 % at 80 VAC rising linearly to 100 % at 115 VAC
)
def lop_conv_limit(ta, vac):
    knee = 45.0 if vac < 200 else 50.0
    if ta <= knee: p = 180.0
    elif ta <= 70: p = 180.0 - (180.0 - 80.0) * (ta - knee) / (70.0 - knee)
    else: p = 0.0
    k_in = 1.0 if vac >= 115 else max(0.70, 0.70 + 0.30 * (vac - 80) / (115 - 80))
    return p * k_in   # conservative: temperature and input derating applied multiplicatively

# TI TPS2663 (SLVSE94G, datasheets/TPS2663_datasheet.pdf)
TPS = dict(vref=1.2, vref_tol=0.02, ron_25=30.44e-3, ron_85_max=45e-3, rth_ja_pwp=32.2,
           k_ilim=18.0, ilim_tol=0.07, ilim_min_r=3.0, gain_dvdt=25.0, idvdt=2e-6,
           tdvdt_k=20.8e3, pulse_mult=2.0, tsd=165)
# TI CSD19537Q3 (datasheets/TI_CSD19537Q3.pdf): RDS(on) at VGS = 10 V
CSD = dict(rds_typ=12.1e-3, rds_max=14.5e-3, rth_ja=55.0, tc_125_factor=1.7)  # factor read from RDS(on) vs TJ curve (approx.)
# Coilcraft XAL1010-222ME (Coilcraft doc 804, rev 02/25/26, via family table): DCR max, Isat
XAL = dict(L=2.2e-6, dcr_max=2.8e-3, isat=34.0, irms20=24.5)

# Design inputs
SPEC = dict(vac_min=90.0, vac_nom_lo=100.0, vac_nom_hi=220.0, vac_max=264.0, f=60.0,
            vout=24.0, iout=5.0, pout=120.0, nch=2)

out = {}
def md_table(rows, head):
    s = '| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head) + '\n'
    for r in rows: s += '| ' + ' | '.join(str(c) for c in r) + ' |\n'
    return s
def e96(x):
    base = [1.00,1.02,1.05,1.07,1.10,1.13,1.15,1.18,1.21,1.24,1.27,1.30,1.33,1.37,1.40,1.43,1.47,1.50,1.54,1.58,1.62,1.65,1.69,1.74,1.78,1.82,1.87,1.91,1.96,2.00,2.05,2.10,2.15,2.21,2.26,2.32,2.37,2.43,2.49,2.55,2.61,2.67,2.74,2.80,2.87,2.94,3.01,3.09,3.16,3.24,3.32,3.40,3.48,3.57,3.65,3.74,3.83,3.92,4.02,4.12,4.22,4.32,4.42,4.53,4.64,4.75,4.87,4.99,5.11,5.23,5.36,5.49,5.62,5.76,5.90,6.04,6.19,6.34,6.49,6.65,6.81,6.98,7.15,7.32,7.50,7.68,7.87,8.06,8.25,8.45,8.66,8.87,9.09,9.31,9.53,9.76]
    d = 10 ** math.floor(math.log10(x)); return min((b * d for b in base + [10.0]), key=lambda v: abs(v - x))

# ----------------------------------------------------------------------------------------------
# 1. eFuse settings
R_ILIM = 3.0  # kOhm, minimum allowed by UL 2367 listing (RILIM >= 3 kOhm)
I_OL = TPS['k_ilim'] / R_ILIM
I_OL_min, I_OL_max = I_OL * (1 - TPS['ilim_tol']), I_OL * (1 + TPS['ilim_tol'])
V_OV_target, V_UV_target = 27.5, 19.0
R3 = 20.0  # kOhm, chosen
Rt = R3 * V_OV_target / TPS['vref']
R23 = TPS['vref'] * Rt / V_UV_target
R2 = e96(R23 - R3); R1 = e96(Rt - R23); Rt_a = R1 + R2 + R3
V_OV = TPS['vref'] * Rt_a / R3; V_UV = TPS['vref'] * Rt_a / (R2 + R3)
tol_div = 0.02 + 2 * 0.01   # reference +-2 %, two 1 % resistors (worst case, approx.)
R_PG1, R_PG2 = 499.0, 56.0
V_PG = TPS['vref'] * (R_PG1 + R_PG2) / R_PG2
C_DVDT = 33e-9
t_ramp = TPS['tdvdt_k'] * SPEC['vout'] * C_DVDT
C_OUT_board = 470e-6 + 1e-6 + 1e-6
inrush_board = C_OUT_board * SPEC['vout'] / t_ramp
C_load_max = (I_OL_min - 0.5) * t_ramp / SPEC['vout']   # capacitive load that can be charged within the ramp without hitting I_OL (0.5 A resistive margin)
R_LED = 4.7  # kOhm
I_LED = (SPEC['vout'] - 2.0) / R_LED
out['efuse'] = dict(R_ILIM_k=R_ILIM, I_OL=I_OL, R1_k=R1, R2_k=R2, R3_k=R3, V_OV=V_OV, V_UV=V_UV,
                    R_PG1_k=R_PG1, R_PG2_k=R_PG2, V_PG=V_PG, C_DVDT=C_DVDT, t_ramp=t_ramp, R_LED_k=R_LED)

# 2. Losses per channel at full load (5 A)
I = SPEC['iout']
P_efuse = I ** 2 * TPS['ron_85_max']
P_q1 = I ** 2 * CSD['rds_max'] * 1.4          # hot-RDS(on) allowance (~100 C junction)
P_l1 = I ** 2 * XAL['dcr_max'] * 1.3          # copper tempco allowance
P_conn = I ** 2 * (3 * 0.010 / 9) * 2 + I ** 2 * 0.004 * 2   # VH: 3 parallel contacts each way (assume 10 mOhm/contact), terminal 4 mOhm/pole (assumed)
P_trace = I ** 2 * 0.004 * 2                  # ~4 mOhm per polarity, 2 oz copper (estimate, see PCB current table)
P_ind = 2 * (SPEC['vout'] - 2) ** 2 / (R_LED * 1e3)  # two LEDs worst case (fault LED + output LED)
P_div = SPEC['vout'] ** 2 / (Rt_a * 1e3) + SPEC['vout'] ** 2 / ((R_PG1 + R_PG2) * 1e3)
P_carrier_ch = P_efuse + P_q1 + P_l1 + P_conn + P_trace + P_ind + P_div
V_drop = I * (TPS['ron_85_max'] + CSD['rds_max'] * 1.4 + XAL['dcr_max'] * 1.3 + 2 * 0.004 + 2 * 0.0033 + 2 * 0.004)
out['loss'] = dict(P_efuse=P_efuse, P_q1=P_q1, P_l1=P_l1, P_conn=P_conn, P_trace=P_trace, P_ind=P_ind, P_div=P_div,
                   P_carrier_ch=P_carrier_ch, V_drop=V_drop)

# module efficiency vs input (datasheet gives 93 % typ at 230 VAC full load; assume lower at low line)
EFF = {90: 0.905, 100: 0.91, 115: 0.915, 220: 0.925, 264: 0.925}   # ASSUMPTION (see table), conservative vs 93 % typ
rows = []
for vac, eta in EFF.items():
    p_mod_out = SPEC['pout'] + P_carrier_ch          # module supplies load + carrier losses
    p_in_ch = p_mod_out / eta
    p_in = SPEC['nch'] * p_in_ch
    pf = 0.98 if vac < 200 else 0.95
    i_in = p_in / (vac * pf)
    rows.append((vac, eta, p_mod_out, p_in_ch - p_mod_out, p_in, i_in, SPEC['nch'] * SPEC['pout'] / p_in))
out['budget'] = rows

# 3. Module thermal margin vs ambient / input
derate_rows = []
for ta in (25, 40, 45, 50, 55, 60):
    r = [ta]
    for vac in (90, 100, 115, 230):
        lim = lop_conv_limit(ta, vac); need = SPEC['pout'] + P_carrier_ch
        m = round(100 * (lim / need - 1)); r.append('%.0f W (%s)' % (lim, ('%+d %%' % m if m != 0 else '±0 %') if lim > 0 else '—'))
    derate_rows.append(r)
# Guaranteed envelope: highest ambient where limit >= need at 90 VAC
def max_ta(vac):
    need = SPEC['pout'] + P_carrier_ch; t = 25.0
    while lop_conv_limit(t + 0.5, vac) >= need: t += 0.5
    return t
TA_MAX = {v: max_ta(v) for v in (90, 100, 115, 230)}
out['ta_max'] = TA_MAX

# 4. Semiconductor temperatures on the carrier (carrier local ambient = enclosure ambient + 10 C module heating, ASSUMPTION)
th_rows = []
for ta in (25, 40, 50):
    tl = ta + 10
    tj_ef = tl + P_efuse * TPS['rth_ja_pwp']
    tj_q1 = tl + P_q1 * CSD['rth_ja']
    th_rows.append((ta, tl, '%.0f' % tj_ef, '%.0f' % tj_q1))

# 5. PCB current capacity, IPC-2221 external layers: I = k * dT^0.44 * A^0.725, A in mil^2, k = 0.048
def ipc_width_mm(i, dT, oz):
    A = (i / (0.048 * dT ** 0.44)) ** (1 / 0.725)
    return A / (1.378 * oz) * 0.0254
pcb_rows = []
# 'Used' = narrowest copper actually on the board (gen_pcb.py): AC tracks 2.5 mm, PE tracks 3.5 mm, channel power path is
# F.Cu zones whose narrowest neck is the eFuse-output band (2.4 mm drawn, about 2.0 mm after clearance pull-back) plus
# the B.Cu COM pour for the return. The 12.8 A pulse lasts at most the eFuse fault timer, so the steady-state IPC width
# does not apply to it (row kept for information).
for name, i, w in [('AC input (L, N) at 90 VAC', None, 2.5), ('Channel power path (continuous 5 A)', 5.0, 2.0),
                   ('Channel power path (eFuse 2x pulse, 12.8 A, transient)', 12.84, 2.0),
                   ('PE bonding (IEC 62368-1 test current 2 x 6.3 A)', 2 * 6.3, 3.5)]:
    if i is None: i = rows[0][5]
    need10 = ipc_width_mm(i, 10, 2); need20 = ipc_width_mm(i, 20, 2)
    r_mohm = 1.72e-8 * 1e-3 / (w * 1e-3 * 70e-6) * 1e3 * 1.0  # mOhm per mm length? -> per mm
    pcb_rows.append((name, '%.2f A' % i, '%.2f mm' % need10, '%.2f mm' % need20, '%.1f mm' % w, '%.2f' % (1.72e-8 * 1e-2 / (w * 1e-3 * 70e-6) * 1e3)))

# 6. Fuse
I_in_max = rows[0][5]
fuse_rating = 6.3
fuse_ratio = I_in_max / fuse_rating
inrush_i2t = 2 * ((LOP300['inrush_cold']['v230']) ** 2 * 0.002 / 2)   # ASSUMPTION: each inrush ~half-sine-like decay, 2 ms effective
fuse_i2t = 128.75   # A^2 s typical melting (distributor data for 021506.3MXP)

json.dump(dict(out, generated=TODAY), open(os.path.join(CALC, 'design_values.json'), 'w'), indent=1, default=float)

# ---------------------------------------------------------------------------------------------- write markdown
A_COMMON = [
    ('A1', 'Module efficiency at 50–67 % load: 90.5 % at 90 VAC, 91 % at 100 VAC, 91.5 % at 115 VAC, 92.5 % at 220–264 VAC', 'Datasheet gives 93 % typ. at 230 VAC, rated load only; values reduced for low line and partial load (conservative, verify on bench)'),
    ('A2', 'Power factor 0.98 (low line) / 0.95 (high line)', 'LOP-300 PF spec at full load'),
    ('A3', 'Temperature and input-voltage derating multiply', 'Mean Well publishes them as separate curves; multiplying is the conservative reading'),
    ('A4', 'Carrier-board local air = enclosure ambient + 10 °C', 'Heating from two modules dissipating ~11 W each in the same enclosure; verify with thermocouples'),
    ('A5', 'Horizontal mounting, free convection, no obstruction above the modules ≥ 25 mm', 'Basis of the Mean Well "Horizontal" derating curve'),
]
def assumptions(extra=()):
    return '## Assumptions\n\n' + md_table(list(A_COMMON) + list(extra), ['#', 'Assumption', 'Basis']) + '\n'

hdr = lambda t: f'# {t}\n\nGenerated by `scripts/design_calcs.py` on {TODAY}. Re-run the script after changing any value; do not hand-edit numbers.\n\n'

# power_budget.md
s = hdr('Power budget and efficiency')
s += '## Per-channel losses on the carrier board (5 A, worst case)\n\n'
s += md_table([
    ('eFuse U1/U3 internal FET', f'{P_efuse:.2f} W', 'RON 45 mΩ max at 85 °C (TPS2663 §6.5)'),
    ('Blocking FET Q1/Q3', f'{P_q1:.2f} W', 'RDS(on) 14.5 mΩ max at VGS = 10 V, ×1.4 for hot junction (CSD19537Q3)'),
    ('Filter inductor L1/L2', f'{P_l1:.2f} W', 'DCR 2.8 mΩ max, ×1.3 copper tempco (XAL1010-222ME)'),
    ('Connectors (VH header + harness, output terminal)', f'{P_conn:.2f} W', 'ASSUMED contact resistances (10 mΩ per VH contact, 3 in parallel; 4 mΩ per terminal pole)'),
    ('PCB copper', f'{P_trace:.2f} W', '~4 mΩ per polarity, 2 oz (estimate)'),
    ('Indicator LEDs + dividers', f'{P_ind + P_div:.2f} W', 'worst case both LEDs lit'),
    ('**Total carrier loss per channel**', f'**{P_carrier_ch:.2f} W**', ''),
    ('Output voltage drop module → terminal', f'{V_drop * 1000:.0f} mV', 'at 5 A, hot; trim module SVR to about +0.2 V at production test (design decision D-9)'),
], ['Item', 'Loss', 'Source'])
s += '\n## System power budget, both channels at 120 W\n\n'
s += md_table([(f'{r[0]} VAC', f'{r[1]*100:.1f} %', f'{r[2]:.1f} W', f'{r[3]:.1f} W', f'{r[4]:.0f} W', f'{r[5]:.2f} A', f'{r[6]*100:.1f} %') for r in rows],
              ['Input', 'Module η (A1)', 'Module output / ch', 'Module loss / ch', 'Total input', 'Input current (rms)', 'Overall η'])
s += f'\nTotal heat released inside the enclosure at 100 VAC: **{rows[1][4] - 240:.0f} W** (two modules + carrier).\n\n'
s += '## Load cases\n\n' + md_table([
    ('Both channels 5 A', '240 W', 'Design point; guaranteed envelope below'),
    ('One channel 5 A, other open', '120 W', 'Each module independent; no interaction'),
    ('Peak (PLC start, solenoid inrush)', 'up to 2 × 6.0 A for ≤ tCB', 'eFuse 2× pulse mode (TPS26631); module peak 12.5 A for 3 s'),
    ('No load', '< 1 W', 'LOP-300 no-load consumption + LEDs + dividers'),
], ['Case', 'Output', 'Note'])
s += '\n' + assumptions()
open(os.path.join(CALC, 'power_budget.md'), 'w').write(s)

# thermal_analysis.md
s = hdr('Thermal analysis')
s += ('## Module capability vs. requirement\n\nRequirement per module = 120 W load + %.1f W carrier loss = **%.1f W**.\n'
      'Available convection-cooled output of one LOP-300-24 (datasheet derating, assumption A3), with margin over the requirement:\n\n') % (P_carrier_ch, SPEC['pout'] + P_carrier_ch)
s += md_table(derate_rows, ['Ambient around module', '90 VAC', '100 VAC', '115 VAC', '230 VAC'])
s += '\n**Guaranteed continuous 2 × 120 W envelope (convection, horizontal):** ' + ', '.join(
    f'≤ {TA_MAX[v]:.1f} °C at {v} VAC' for v in (90, 100, 115, 230)) + '.\n\n'
s += ('Above these temperatures the design still runs but must be derated, or a 10.98 CFM fan added (LOP-300 '
      'fan-cooled rating 300 W; the module provides a 12 V / 0.5 A fan supply on CN101).\n\n')
s += '## Semiconductors on the carrier\n\n' + md_table(th_rows, ['Enclosure ambient (°C)', 'Local air (A4, °C)', 'TPS26631 TJ (°C)', 'CSD19537Q3 TJ (°C)'])
s += (f'\nθJA used: TPS26631 HTSSOP-20 {TPS["rth_ja_pwp"]} °C/W (JEDEC board, datasheet §6.4); CSD19537Q3 {CSD["rth_ja"]} °C/W (datasheet max, '
      'minimum-pad board). The carrier uses 2 oz copper pours on both layers under these parts, so real values should be lower. '
      f'All junctions stay below 125 °C and far from the {TPS["tsd"]} °C thermal shutdown of the eFuse.\n\n')
s += ('## Enclosure guidance\n\n'
      f'* Total heat at 100 VAC full load is about {rows[1][4] - 240:.0f} W. In a sealed IP54 sheet-steel enclosure, the internal air rise '
      'is roughly ΔT = P / (k·A) with k ≈ 5.5 W/m²K: a 400 × 300 × 200 mm box (≈ 0.52 m² effective) rises about '
      f'{(rows[1][4] - 240) / (5.5 * 0.52):.0f} °C above room air from this supply alone.\n'
      '* Mount the board horizontally (components up) with ≥ 25 mm free air above the modules and keep the modules\' '
      'heat sinks away from cable ducts.\n'
      '* If the enclosure air can exceed the envelope above, use the fan option or derate the outputs.\n\n')
s += ('## Electrolytic capacitor life (output C4/C9, Panasonic EEU-FR1H471, 10 000 h at 105 °C)\n\n'
      'Ripple current after the LC filter is a few mA, so self-heating is negligible. Using the Arrhenius rule (life doubles per 10 °C): '
      f'at 60 °C capacitor temperature L ≈ 10 000 × 2^((105−60)/10) ≈ {10000 * 2 ** 4.5 / 8760:.0f} years; at 70 °C ≈ {10000 * 2 ** 3.5 / 8760:.0f} years. '
      'The modules\' internal capacitors set the product lifetime; Mean Well rates them separately.\n\n')
s += assumptions()
open(os.path.join(CALC, 'thermal_analysis.md'), 'w').write(s)

# protection_analysis.md
s = hdr('Protection analysis')
s += '## Per-channel protection chain\n\n'
s += ('`LOP-300-24 → J4 (VH) → Q1 reverse-current blocking FET → U1 TPS26631 eFuse → L1/C4 filter → D2 TVS → J5 output`\n\n')
s += md_table([
    ('Overcurrent (steady)', f'eFuse I(OL) = 18 / R(ILIM) = 18 / {R_ILIM:.2f} kΩ = **{I_OL:.2f} A** (±7 %: {I_OL_min:.2f}–{I_OL_max:.2f} A)',
     f'{(I_OL_min / I - 1) * 100:.0f} % above 5 A minimum; R(ILIM) = 3.0 kΩ is the smallest value covered by the UL 2367 recognition'),
    ('Transient overload', f'2 × I(OL) = {2*I_OL:.1f} A pulse (TPS26631 variant), then current limit', 'Lets PLCs, relay banks and solenoid valves start; module itself delivers 12.5 A peak for 3 s'),
    ('Short circuit', 'eFuse fast-trip, then auto-retry (MODE = COM)', 'Other channel unaffected: separate module, separate eFuse, separate ground'),
    ('Fault response', 'Auto-retry (MODE tied to COM)', 'Change to latch-off by leaving MODE open (one 0 Ω link, R9/R19)'),
    ('Output overvoltage (module regulation failure)', f'eFuse OVP cut-off at {V_OV:.2f} V nominal (≈ ±{tol_div*100:.0f} %: {V_OV*(1-tol_div):.1f}–{V_OV*(1+tol_div):.1f} V)',
     'Below the module OVP (26.4–31.2 V) and below the 30 V upper limit of IEC 61131-2 24 V DC equipment'),
    ('Second-level OVP', 'Module OVP 26.4–31.2 V, shut down, re-power to recover', 'Independent of the carrier'),
    ('Undervoltage', f'eFuse UVLO {V_UV:.2f} V rising (78 mV hysteresis)', 'Output stays off while the module output is below 19 V (brown-out, hiccup)'),
    ('Reverse current / back-feed', 'Q1 blocks when V(OUT) > V(IN_SYS) by > 1 V (0.17 µs typ.)', 'Protects against DC-UPS / buffer modules, paralleled supplies, regenerating loads'),
    ('Reversed input (crossed DC harness)', 'Q1 back-to-back with the eFuse FET blocks negative input down to −60 V (datasheet §8.1, §8.3.5)', 'Output stays off; nothing on the channel conducts reverse current'),
    ('External surge / EFT on output wiring', 'D2 SMCJ30A: VRWM 30 V, VBR 33.3–36.8 V, VC 48.4 V @ 31 A (10/1000 µs), 1500 W', 'Above module OVP max (31.2 V) so it never conducts in normal fault states; below eFuse abs. max 67 V'),
    ('Inrush to load capacitance', f'dV/dt ramp {t_ramp*1e3:.1f} ms (C(dVdT) = {C_DVDT*1e9:.0f} nF): board capacitance draws {inrush_board:.2f} A',
     f'Load capacitance up to ≈ {C_load_max*1e3:.1f} mF charges inside the ramp without reaching current limit; larger loads are charged in thermal regulation (datasheet §8.3.1)'),
    ('Thermal', 'eFuse TSD 165 °C; module OTP (auto recovery or re-power)', ''),
    ('Indication', 'Green LED = output present (D3/D6); red LED = eFuse fault/UVLO/OVP (D1/D4, FLT pin)', f'LED current ≈ {I_LED:.1f} mA'),
], ['Function', 'Implementation / setting', 'Notes'])
s += '\n## Divider calculation (TPS2663 Eq. 9, 10)\n\n'
s += (f'Targets: V(OV) = {V_OV_target} V, V(UV) = {V_UV_target} V. Chosen R3 = {R3} kΩ ⇒ R(total) = {Rt:.1f} kΩ, R2 + R3 = {R23:.2f} kΩ.\n'
      f'E96 values: **R1 = {R1:g} kΩ, R2 = {R2:g} kΩ, R3 = {R3:g} kΩ** ⇒ V(OV) = {V_OV:.2f} V, V(UV) = {V_UV:.2f} V; '
      f'divider current {SPEC["vout"]/Rt_a*1e3:.0f} µA (≫ 20 × pin leakage).\n\n'
      f'PGTH divider {R_PG1:g} kΩ / {R_PG2:g} kΩ ⇒ fast-recovery threshold {V_PG:.1f} V (datasheet §8.3.2.1).\n\n')
s += '## AC input protection\n\n' + md_table([
    ('Fuse F1', f'Littelfuse 021506.3MXP, 6.3 A time-lag ceramic 5 × 20 mm, 250 VAC, 1500 A breaking', f'Max input current {I_in_max:.2f} A rms at 90 VAC ⇒ {fuse_ratio*100:.0f} % of rating (≤ 75 % recommended for continuous operation)'),
    ('Inrush', f'Two modules, cold start: 2 × {LOP300["inrush_cold"]["v230"]} A peak at 230 VAC (internal NTC/limiter)', f'Estimated combined I²t ≈ {inrush_i2t:.0f} A²s vs fuse melting I²t ≈ {fuse_i2t} A²s (distributor data). Margin acceptable; verify with hot-restart test (NTC warm)'),
    ('Surge', 'RV1 Littelfuse TMOV14RP275E across L–N after the fuse (thermally protected MOV)', 'Modules themselves pass IEC 61000-4-5 level 4 (4 kV L–FG, 2 kV L–N). RV1 shares stress between the two modules and protects the carrier'),
    ('Sustained overvoltage', 'Above 264 VAC the modules are out of spec; RV1 conducts heavily above ~350 VAC and its thermal disconnect / F1 open', 'Miswiring to 400 VAC L–L destroys RV1 safely rather than the modules (to be confirmed in test)'),
    ('EMI', 'C1 0.1 µF X2 across L–N; modules contain EN 55032 class B filters', 'Combined emissions of two modules to be verified in pre-compliance'),
    ('Upstream device', 'Branch protection by the installer: C-curve 10 A breaker or larger', 'Two cold-start inrush peaks occur together'),
], ['Item', 'Implementation', 'Check'])
s += ('\n## Channel independence\n\nEach channel has its own module, eFuse, current sense (internal), feedback (inside the module), '
      'output disconnect (eFuse FET) and ground (COM1 / COM2). The only coupling between channels is the shared AC input '
      'and the modules\' output-to-FG Y capacitors (capacitive, not galvanic). A short on one channel puts that module in '
      'eFuse current limit at most 6.4 A; it never reaches the module\'s own OLP threshold, so the shared mains input sees no disturbance.\n\n')
s += assumptions([('A6', 'Inrush current decays with ≈ 2 ms effective duration', 'Typical NTC-limited bulk-capacitor charge; not specified by Mean Well')])
open(os.path.join(CALC, 'protection_analysis.md'), 'w').write(s)

# PCB current table appended to power budget
with open(os.path.join(CALC, 'power_budget.md'), 'a') as f:
    f.write('\n## PCB conductor sizing (IPC-2221, external layer, 2 oz Cu)\n\n')
    f.write(md_table(pcb_rows, ['Conductor', 'Current', 'Width for ΔT 10 °C', 'Width for ΔT 20 °C', 'Used (min.)', 'mΩ per 10 mm']))
    f.write('\nPower paths are copper pours wider than the minimum shown over most of their length; the minimum is the narrowest neck. '
            'The PE tracks are 3.5 mm so that the protective-bonding test current of IEC 62368-1 (200 % of the 6.3 A fuse rating) stays within a 20 °C rise.\n')

print('calculations written; key values:')
print(f'  I_OL={I_OL:.2f} A  R1/R2/R3={R1}/{R2}/{R3} k  OV={V_OV:.2f} UV={V_UV:.2f}  ramp={t_ramp*1e3:.1f} ms')
print(f'  carrier loss/ch={P_carrier_ch:.2f} W  Pin(100VAC)={rows[1][4]:.0f} W  Iin(90VAC)={rows[0][5]:.2f} A')
print('  TA max:', TA_MAX)
