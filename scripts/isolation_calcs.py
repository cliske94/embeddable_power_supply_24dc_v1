#!/usr/bin/env python3
"""Insulation coordination for the EPS-24DC carrier board.

Derives the required clearances and creepage distances from the operating conditions and table values of
IEC 62368-1:2018 (Tables 10 and 17) with IEC 60664-1:2020 as cross-check, then adds the design margins.
Writes calculations/isolation_analysis.md and calculations/isolation_values.json; scripts/gen_pcb.py reads the
JSON to build the KiCad netclasses and the custom DRC rules, so the board rules come from this derivation.

The table rows below were transcribed by hand for the conditions that apply here. The standards are not on this
machine: before a safety review, check every row against the purchased edition (design_risks R-03).
Run: python3 scripts/isolation_calcs.py
"""
import json, os, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALC = os.path.join(ROOT, 'calculations')
TODAY = datetime.date.today().isoformat()

# ------------------------------------------------------------------ operating conditions (each one is a decision, see design_decisions.md D-6)
COND = dict(
    mains_nominal_max=240,          # V rms: upper end of the rating marked on the product (spec asks 100-220 V; modules accept 85-264 V)
    working_voltage=250,            # V rms row used in creepage tables (>= 240 V)
    peak_working=340,               # V peak = 240 * sqrt(2)
    ovc='II',                       # equipment powered from the building installation through a plug or a branch circuit
    transient=2500,                 # V peak, IEC 60664-1 Table F.1 / IEC 62368-1 Table 12, 150 V < U <= 300 V, OVC II
    transient_ovc3=4000,            # V peak, same table, OVC III (sensitivity case)
    temp_overvoltage=2000,          # V peak, IEC 62368-1 5.4.2.3.2.4 (mains <= 250 V)
    pollution_degree=2,             # inside an enclosure; non-conductive pollution, occasional condensation
    material_group='IIIb',          # plain FR-4, CTI not specified (100 <= CTI < 175), worst case
    altitude_m=2000,                # no altitude correction up to 2000 m
)
# ------------------------------------------------------------------ table rows used (PD2)
# IEC 62368-1:2018 Table 10 / IEC 60664-1 Table F.2 (case A, inhomogeneous field), clearance in mm vs required withstand voltage
CLEARANCE_PD2 = {1500: 0.5, 2500: 1.5, 4000: 3.0, 6000: 5.5}
# IEC 62368-1:2018 Table 17 / IEC 60664-1 Table F.5, creepage in mm, PD2, by rms working voltage and material group
CREEPAGE_PD2 = {250: {'I': 1.25, 'II': 1.8, 'IIIa': 2.5, 'IIIb': 2.5}, 320: {'I': 1.6, 'II': 2.2, 'IIIa': 3.2, 'IIIb': 3.2}}
X_GROOVE = {1: 0.25, 2: 1.0, 3: 1.5}          # IEC 60664-1 Table 2 (minimum width of a groove that interrupts creepage)
NEXT_STEP = {1500: 2500, 2500: 4000, 4000: 6000}

U = max(COND['transient'], COND['temp_overvoltage'], COND['peak_working'])
cl_basic = CLEARANCE_PD2[U]
cl_reinf = CLEARANCE_PD2[NEXT_STEP[U]]
cp_basic = CREEPAGE_PD2[COND['working_voltage']][COND['material_group']]
cp_reinf = 2 * cp_basic
cl_basic3 = CLEARANCE_PD2[COND['transient_ovc3']]; cl_reinf3 = CLEARANCE_PD2[NEXT_STEP[COND['transient_ovc3']]]

# ------------------------------------------------------------------ barriers on the carrier board and the design values chosen
# required = max(clearance, creepage) because on a bare PCB surface the creepage path is the governing one
BARRIERS = [
    # key, between, insulation, required clearance, required creepage, design value, reason for margin
    ('LN', 'L / L_F to N (same mains circuit)', 'functional', None, cp_basic, 2.5,
     'No safety requirement (a failure blows F1). Basic creepage used anyway so that tracking cannot start a fire.'),
    ('MAINS_PE', 'Mains (L_IN, L_F, N_IN) to PE', 'basic', cl_basic, cp_basic, 4.0,
     '+60 % over creepage: covers PD2 at 320 V working voltage (3.2 mm), FR-4 batch variation and the OVC III clearance (3.0 mm).'),
    ('MAINS_SELV', 'Mains to SELV (S1, S2)', 'reinforced', cl_reinf, cp_reinf, 8.0,
     'The reinforced barrier is inside the modules (2xMOPP, 4 kVac). On the carrier the two domains are > 100 mm apart; '
     '8 mm is the DRC floor so that any later edit keeps OVC III reinforced clearance (5.5 mm) plus margin.'),
    ('SELV_PE', 'SELV (S1, S2) to PE', 'functional (ES1 to earth); keeps module O/P-FG rating', None, 1.5, 3.0,
     'Outputs must float. The module is rated O/P-FG 1.5 kVac; 3 mm keeps the carrier from becoming the weak point in that hipot '
     '(1.5 kVac = 2.1 kV peak, clearance 1.5 mm at the 2.5 kV row) with 2x margin.'),
    ('S1_S2', 'S1 to S2 (channel 1 to channel 2)', 'functional (customer requirement: galvanic isolation)', None, 1.5, 6.0,
     'Not a safety barrier (both ES1). 6 mm plus a 2 mm routed slot keeps a 1.5 kVac channel-to-channel hipot well inside air '
     'breakdown and stops a channel-1 fault arc from reaching channel 2.'),
    ('S_LOG', 'S1, S2 to network/logic domain LOG (v2)', 'functional (keeps COM1-COM2 isolation through the monitoring circuits)', None, 1.5, 6.0,
     'Same basis as S1-S2: the LOG domain sits in series between the channels, so each barrier alone must stand the 1.5 kVac '
     'channel hipot. Bridged only by XP ITQ2405SA-H (3 kVDC) and TI ISO1644DW (5 kVrms, 8 mm package creepage); ITQ pads reduced '
     'to 1.5 mm so pin 3 to pin 6 is 6.12 mm. Each boundary also has a 2 mm routed slot.'),
    ('MAINS_EDGE', 'Mains copper to board edge', 'basic (board edge may touch earthed metal)', cl_basic, cp_basic, 4.0,
     'Edge of a board on metal standoffs can be within mm of an earthed panel.'),
    ('MAINS_HOLE', 'Mains copper to mounting hole wall', 'basic (metal screw is earthed)', cl_basic, cp_basic, 7.0,
     'Hole wall to screw-head edge is up to 3 mm for M3 (head dia 5.5-6 mm), so 7 mm leaves >= 4 mm to the head.'),
    ('SELV_HOLE', 'SELV copper to mounting hole wall', 'functional (metal screw is earthed)', None, 1.5, 6.0,
     'Same as SELV to PE (3 mm) measured from the screw head, i.e. 3 mm + head overhang.'),
]
# measured on the routed board by KiCad DRC (inflated-rule run, see calculations/isolation_analysis.md section 5)
_mp = os.path.join(CALC, 'isolation_measured.json')     # written by scripts/measure_isolation.py after the board exists
MEASURED = {k: min(v.values()) for k, v in json.load(open(_mp)).items()} if os.path.exists(_mp) else {}

values = {k: d for k, _, _, _, _, d, _ in BARRIERS}
json.dump(dict(generated=TODAY, conditions=COND, required=dict(clearance_basic=cl_basic, clearance_reinforced=cl_reinf,
               creepage_basic=cp_basic, creepage_reinforced=cp_reinf), design=values, slot_width=2.0, x_groove=X_GROOVE[2]),
          open(os.path.join(CALC, 'isolation_values.json'), 'w'), indent=1)

fmt = lambda v: '—' if v is None else '%.2f mm' % v
rows = []
for k, between, ins, cl, cp, d, why in BARRIERS:
    req = max(v for v in (cl, cp) if v is not None)
    rows.append('| %s | %s | %s | %s | %s | **%.1f mm** | %s | %s |' % (between, ins, fmt(cl), fmt(cp), '%.2f mm' % req, d,
                ('%.2f mm' % MEASURED[k]) if k in MEASURED else 'not measured', why))

md = f"""# Isolation analysis (insulation coordination)

Generated by `scripts/isolation_calcs.py` on {TODAY}. The board's netclasses and custom DRC rules
(`hardware/eps24dc.kicad_dru`) are built from `calculations/isolation_values.json`, which this script writes.

> **Status:** engineering prototype. These distances come from table values transcribed by hand; they have not been
> checked by a safety engineer or a test house, and the board has not been hipot-tested. KiCad DRC passing is not
> evidence of compliance.

## 1. Which standards apply

| Item | Standard | Applies to | Note |
|---|---|---|---|
| AC/DC modules PS1, PS2 | IEC/UL 62368-1 (CB, UL, TÜV), IEC 60335-1, IEC 61558-1/-2-16, IEC 60601-1 (2xMOPP) | the modules | Certified by Mean Well (LOP-300-SPEC 2026-09-02, "Safety standards"). Certification covers the module only, under its conditions of acceptability. |
| Carrier board (this design) | IEC 62368-1:2018 for creepage and clearance, IEC 60664-1:2020 as cross-check | mains section, PE, SELV outputs | Same standard as the modules, so their conditions of acceptability carry over. |
| End product in an industrial control panel | IEC 61010-1 + IEC 61010-2-201 (control equipment) or UL 61010-2-201 / UL 508; panel to UL 508A / IEC 60204-1 | the equipment the supply is built into | Not evaluated here. IEC 61010-1 uses OVC II and the same 60664-1 basis; its tables were not available on this machine, so its values are **not** transcribed. The 8 mm mains-to-SELV floor is ≥ 2.6× the 62368-1 reinforced clearance and is expected to cover 61010-1, but this must be checked against the edition used. |
| EMC | IEC 61000-6-2 (industrial immunity), IEC 61000-6-4 (industrial emission) | end product | Modules are tested to EN 55032 class B and IEC 61000-4-2/-3/-4/-5/-6/-8/-11 (levels in `architecture.md`). |

## 2. Operating conditions (inputs to the tables)

| Parameter | Value | Basis |
|---|---|---|
| Rated mains voltage | 100–240 V, 50/60 Hz | Spec asks 100–220 V, 60 Hz; marking 240 V max covers it and matches the modules |
| Working voltage (rms) for creepage | {COND['working_voltage']} V row | ≥ 240 V rated maximum (IEC 62368-1 5.4.1.8) |
| Peak working voltage | {COND['peak_working']} V | 240 V × √2 |
| Overvoltage category | {COND['ovc']} | Equipment supplied from a branch circuit / plug. If wired directly at the distribution board, use OVC III (sensitivity case below) |
| Mains transient voltage | {COND['transient']} V peak | IEC 60664-1 Table F.1 / IEC 62368-1 Table 12, 150 V < U ≤ 300 V, OVC II |
| Temporary overvoltage | {COND['temp_overvoltage']} V peak | IEC 62368-1 5.4.2.3.2.4 |
| Required withstand voltage | {U} V peak | max(transient, temporary overvoltage, peak working voltage) |
| Pollution degree | {COND['pollution_degree']} | Inside an enclosure; non-conductive pollution with occasional condensation. PD3 (conductive dust) would need re-evaluation |
| Material group | {COND['material_group']} | Standard FR-4 with unspecified CTI (worst case). Specifying CTI ≥ 175 (IIIa) or ≥ 400 (II) would allow smaller creepage; not used |
| Altitude | ≤ {COND['altitude_m']} m | No correction factor |

## 3. Required distances

| Insulation | Clearance | Source | Creepage | Source |
|---|---|---|---|---|
| Basic / supplementary | {cl_basic} mm | Table 10 at {U} V (60664-1 F.2: same) | {cp_basic} mm | Table 17, {COND['working_voltage']} V, PD2, group {COND['material_group']} (60664-1 F.5: same) |
| Reinforced | {cl_reinf} mm | Table 10 at next step {NEXT_STEP[U]} V | {cp_reinf} mm | 2 × basic |
| Basic, OVC III (sensitivity) | {cl_basic3} mm | Table 10 at {COND['transient_ovc3']} V | {cp_basic} mm | unchanged |
| Reinforced, OVC III (sensitivity) | {cl_reinf3} mm | Table 10 at {NEXT_STEP[COND['transient_ovc3']]} V | {cp_reinf} mm | unchanged |

Grooves narrower than X = {X_GROOVE[2]} mm (PD2, IEC 60664-1) do not interrupt a creepage path. The S1/S2 slot is 2.0 mm wide, so it counts.

## 4. Barriers on the carrier board and design values

The design value is the DRC floor for the netclass pair; it is always ≥ the required value.

| Barrier | Insulation | Req. clearance | Req. creepage | Required | Design floor | Measured min. (DRC) | Why the margin |
|---|---|---|---|---|---|---|---|
""" + '\n'.join(rows) + f"""

Netclasses: **Mains** = /L_IN, /L_F, /N_IN · **PE** = /PE · **S1** = /V1_*, /VCC1, /COM1 · **S2** = /V2_*, /VCC2, /COM2 ·
**LOG** (v2 network/logic domain) = /LG_*. LOG is SELV and is checked against Mains (8 mm), PE (3 mm) and the mounting
holes like S1/S2.

## 5. How the board was checked

1. `kicad-cli pcb drc` with `hardware/eps24dc.kicad_dru` (clearance **and** `creepage` constraints per netclass pair,
   edge clearance for Mains, hole clearance for the NPTH mounting holes): **0 violations** at the design values.
2. To prove the rules are really evaluated (a malformed rule file is ignored silently: this happened during development,
   see design_decisions D-14), the same board was checked with every rule inflated to 150 mm; each rule then reported
   violations, and the smallest "actual" value per rule (clearance, creepage, edge or hole clearance, whichever KiCad reports)
   is the "Measured min." column above (`scripts/measure_isolation.py`, `calculations/isolation_measured.json`).
3. KiCad's creepage check follows the board surface, including slots and board edges; it does not model component
   bodies, conformal coating or the air path above the board. Air paths from the modules' own primary parts to carrier
   copper (module on 10 mm standoffs, carrier has no copper under the module except its PE pads) are not in the
   DRC and were judged by geometry only (≥ 10 mm).

## 6. What provides each isolation requirement

| Requirement (spec section 2) | Provided by | Carrier contribution |
|---|---|---|
| Mains ↔ COM1, COM2 (reinforced) | LOP-300-24 internal 2xMOPP barrier, 4 kVac I/P-O/P | Mains and SELV copper never closer than 8 mm (actually > 100 mm); no copper, trace or via crosses between domains |
| COM1, COM2 ↔ PE | Module O/P-FG insulation, 1.5 kVac | No connection from COM to PE on the carrier (checked by netlist: /COM1 and /COM2 contain no PE node); 3 mm floor |
| COM1 ↔ COM2 | Two separate modules; series path O/P1–FG–O/P2 | Separate copper regions, 6 mm floor + 2 mm slot, separate connectors, no shared sense or LED circuits |
| COM ↔ N | Module I/P-O/P barrier | No connection on the carrier |
| COM1, COM2 ↔ network logic (v2) | XP ITQ2405SA-H isolated DC/DC, 3 kVDC; TI ISO1644DW, 5 kVrms | 6 mm floor + 2 mm slot per boundary (S_LOG); only these four parts bridge; checked by netlist (no net spans S and LOG) |
| Network logic ↔ Ethernet cable (v2) | HanRun HR911105A magnetics, 1500 Vrms (IEEE 802.3) | Cable shield to logic ground through 1 nF 2 kV ∥ 1 MΩ only; no PE connection |

## 7. Items to confirm before a safety review

* Check every transcribed table row against the purchased editions of IEC 62368-1, IEC 60664-1 and, for the end product, IEC 61010-1 / 61010-2-201.
* WAGO 236-203 rated voltage and approvals (datasheet not obtained; see `datasheets/README.md`).
* TMOV14RP275E body dimensions (footprint outline is an assumption).
* v2: HR911105A isolation rating and the ITQ2405SA-H -H option (3 kVDC) on the ordered parts; hipot channel-to-network (1.5 kVac) on the first article.
* Harness wire insulation rating for the mains harness (specify UL 1015, 600 V, 18 AWG) and routing that keeps mains wires away from the SELV terminals.
* Hipot of the assembled board: I/P–O/P 4 kVac is a type test of the module; on the assembled carrier test at the routine level agreed with the test house (typically 3 kVac I/P–O/P for reinforced at 240 V, 1.5 kVac I/P–PE) with the modules fitted.
"""
open(os.path.join(CALC, 'isolation_analysis.md'), 'w').write(md)
print('isolation_analysis.md written; design floors:', values)
