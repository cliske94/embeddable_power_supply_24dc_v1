#!/usr/bin/env python3
"""SPICE simulations of one output channel (the two channels are identical and independent).

Uses the ngspice shared library bundled with the KiCad snap (no separate install needed).
Netlists:  simulation/circuits/*.cir     Results: simulation/results/*.csv, *.svg, summary.md

What is modelled and what is not:
  * LOP-300-24 module: NOT simulated internally (no vendor model). Represented by its datasheet
    behaviour: 24 V source, 100 kHz switching ripple at the datasheet maximum (200 mVp-p),
    and a Thevenin output impedance (ASSUMPTION, see summary).
  * TPS26631 eFuse: behavioural model from datasheet parameters (RON, I(OL), dV/dt gain, 2x pulse
    not modelled). TI's own transient model was not used (download not available offline).
  * Passive parts: datasheet values (inductor DCR, capacitor ESR assumption stated).
"""
import ctypes as C, os, math, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIR = os.path.join(ROOT, 'simulation', 'circuits'); RES = os.path.join(ROOT, 'simulation', 'results')
LIB = '/snap/kicad/current/usr/lib/x86_64-linux-gnu/libngspice.so.0'
DV = json.load(open(os.path.join(ROOT, 'calculations', 'design_values.json')))

lib = C.CDLL(LIB); _out = []
P = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
_cb = P(lambda s, i, u: (_out.append(s.decode(errors='replace')), 0)[1])
_ex = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)(lambda *a: 0)
lib.ngSpice_Init(_cb, None, _ex, None, None, None, None)

def run(name, net, analysis, vecs):
    path = os.path.join(CIR, name + '.cir')
    open(path, 'w').write(f'* {name}\n' + net.strip() + '\n' + analysis + '\n.end\n')
    _out.clear()
    lib.ngSpice_Command(b'reset'); lib.ngSpice_Command(b'destroy all')
    lines = (f'* {name}\n' + net.strip() + '\n' + analysis + '\n.end').split('\n')
    arr = (C.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    lib.ngSpice_Circ(arr); lib.ngSpice_Command(b'run')
    tmp = os.path.join(RES, name + '.dat')
    lib.ngSpice_Command(('wrdata %s %s' % (tmp, ' '.join(vecs))).encode())
    rows = []
    for l in open(tmp):
        v = [float(x) for x in l.split()]
        if v: rows.append([v[0]] + v[1::2])
    os.remove(tmp)
    errs = [l for l in _out if 'rror' in l]
    if errs: print('\n'.join(errs[:5]))
    with open(os.path.join(RES, name + '.csv'), 'w') as f:
        f.write('x,' + ','.join(vecs) + '\n')
        for r in rows: f.write(','.join('%.9g' % x for x in r) + '\n')
    return rows

def svg(name, rows, cols, labels, xl, yl, logx=False, xscale=1.0, yscale=1.0, title=''):
    W, H, L, R, T, B = 760, 420, 70, 20, 40, 50
    xs = [r[0] * xscale for r in rows]
    if logx: xs = [math.log10(x) for x in xs]
    ys = [[r[c] * yscale for r in rows] for c in cols]
    x0, x1 = min(xs), max(xs); y0 = min(min(y) for y in ys); y1 = max(max(y) for y in ys)
    pad = (y1 - y0) * 0.08 or 1; y0 -= pad; y1 += pad
    X = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R); Y = lambda y: H - B - (y - y0) / (y1 - y0) * (H - T - B)
    col = ['#1f5f9e', '#c0392b', '#2c6e3f', '#8a5a00']
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="12">'
    s += f'<rect width="{W}" height="{H}" fill="white"/><text x="{W/2}" y="20" text-anchor="middle" font-size="14">{title}</text>'
    for k in range(6):
        yv = y0 + (y1 - y0) * k / 5; s += f'<line x1="{L}" x2="{W-R}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="#ddd"/><text x="{L-6}" y="{Y(yv)+4:.1f}" text-anchor="end">{yv:.4g}</text>'
    if logx:
        for d in range(math.ceil(x0), math.floor(x1) + 1):
            s += f'<line y1="{T}" y2="{H-B}" x1="{X(d):.1f}" x2="{X(d):.1f}" stroke="#ddd"/><text x="{X(d):.1f}" y="{H-B+16}" text-anchor="middle">1e{d}</text>'
    else:
        for k in range(6):
            xv = x0 + (x1 - x0) * k / 5; s += f'<line y1="{T}" y2="{H-B}" x1="{X(xv):.1f}" x2="{X(xv):.1f}" stroke="#ddd"/><text x="{X(xv):.1f}" y="{H-B+16}" text-anchor="middle">{xv:.4g}</text>'
    for i, y in enumerate(ys):
        pts = ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in zip(xs, y))
        s += f'<polyline fill="none" stroke="{col[i]}" stroke-width="1.5" points="{pts}"/>'
        s += f'<text x="{L+10+i*190}" y="{T+14}" fill="{col[i]}">{labels[i]}</text>'
    s += f'<text x="{(L+W-R)/2}" y="{H-12}" text-anchor="middle">{xl}</text><text x="16" y="{(T+H-B)/2}" transform="rotate(-90 16 {(T+H-B)/2})" text-anchor="middle">{yl}</text></svg>'
    open(os.path.join(RES, name + '.svg'), 'w').write(s)

# ---------------------------------------------------------------- common channel model
RON = 45e-3; RQ1 = 14.5e-3 * 1.4
ESR_C4 = 0.040        # ASSUMPTION: EEU-FR1H471 ESR at 100 kHz ~40 mOhm (FR series low-ESR class); verify with datasheet
RMOD, LMOD = 0.020, 0.5e-6   # ASSUMPTION: module output impedance (static: load regulation 1 %/7.5 A = 32 mOhm)
CHAN = f'''
* module output node "mod" -> J4 -> Q1 -> eFuse -> "efo" -> L1 -> "vcc" (output terminal)
Rpath mod efo {RON + RQ1 + 0.004}
C6 efo 0 1u
L1 efo l1a 2.2u
RL1 l1a vcc 3.6m
C4 vcc c4a 470u
RC4 c4a 0 {ESR_C4}
C5 vcc c5a 1u
RC5 c5a 0 5m
'''
summary = {}

# 1) AC transfer module node -> output (filter attenuation)
rows = run('ac_filter', f'Vm mod 0 dc 24 ac 1\n{CHAN}\nRload vcc 0 4.8', '.ac dec 100 100 10meg', ['vdb(vcc)'])
att100k = min(rows, key=lambda r: abs(r[0] - 100e3))[1]
peak = max(rows, key=lambda r: r[1])
summary['ac'] = dict(att_100k_dB=att100k, peak_dB=peak[1], peak_f=peak[0])
svg('ac_filter', rows, [1], ['|Vout/Vmodule| (dB)'], 'frequency (Hz)', 'dB', logx=True, title='Output filter transfer function (5 A load)')

# 2) Ripple: module worst-case ripple 200 mVp-p triangle at 100 kHz -> output
rows = run('ripple', f'''Vdc m0 0 dc 24
Vrip mod m0 pulse(-0.1 0.1 0 4.99u 4.99u 0.01u 10u)
{CHAN}
Rload vcc 0 4.8''', '.tran 20n 3m 2.9m', ['v(mod)', 'v(vcc)'])
vin = [r[1] for r in rows]; vo = [r[2] for r in rows]
summary['ripple'] = dict(in_mVpp=(max(vin) - min(vin)) * 1e3, out_mVpp=(max(vo) - min(vo)) * 1e3)
svg('ripple', rows, [1, 2], ['module output (V)', 'channel output VCC (V)'], 'time (ms)', 'V', xscale=1e3, title='Ripple: 200 mVp-p, 100 kHz at module -> output')

# 3) Load step 0.5 A -> 5 A -> 0.5 A (1 µs edges), module as Thevenin source
rows = run('load_step', f'''Vm m1 0 dc 24
Rm m1 m2 {RMOD}
Lm m2 mod {LMOD}
{CHAN}
Iload vcc 0 pwl(0 0.5 1m 0.5 1.001m 5 3m 5 3.001m 0.5 6m 0.5)''', '.tran 0.5u 6m', ['v(vcc)', 'i(L1)'])
v = [r[1] for r in rows]
at = lambda t: min(rows, key=lambda r: abs(r[0] - t))[1]
pre, hi_final, lo_final = at(0.99e-3), at(2.99e-3), at(5.99e-3)
dip = hi_final - min(r[1] for r in rows if 1e-3 < r[0] < 3e-3)
over = max(r[1] for r in rows if 3e-3 < r[0] < 6e-3) - lo_final
summary['step'] = dict(v_pre=pre, v_loaded=hi_final, static_drop_mV=(pre - hi_final) * 1e3, dip_mV=dip * 1e3, over_mV=over * 1e3)
svg('load_step', rows, [1], ['VCC (V)'], 'time (ms)', 'V', xscale=1e3, title='Load step 0.5 A -> 5 A -> 0.5 A (filter + path only; module loop not modelled)')

# 4) Start-up into capacitive load: behavioural eFuse (dV/dt ramp, current limit 6 A)
ILIM = DV['efuse']['I_OL']; TR = DV['efuse']['t_ramp']
EF = f'''* behavioural eFuse: output target ramps at 24 V / t_ramp; current clamped to I(OL)
Vm mod 0 dc 24
Vramp ref 0 pwl(0 0 {TR} 24 1 24)
Bef mod efo i = max(0, min({ILIM}, (min(v(ref), v(mod)) - v(efo)) * 50 + 0*v(mod)))
Rleak efo 0 1meg
C6 efo 0 1u
L1 efo l1a 2.2u
RL1 l1a vcc 3.6m
C4 vcc c4a 470u
RC4 c4a 0 {ESR_C4}
'''
rows = run('startup', EF + 'Cl vcc 0 2200u\nRload vcc 0 4.8', f'.tran 10u {TR*2.5}', ['v(vcc)', 'i(L1)'])
summary['startup'] = dict(t_ramp_ms=TR * 1e3, i_peak=max(r[2] for r in rows), v_final=rows[-1][1])
svg('startup', rows, [1, 2], ['VCC (V)', 'I(L1) (A)'], 'time (ms)', 'V / A', xscale=1e3, title='Start-up into 2.2 mF + 5 A load (behavioural eFuse)')

# 5) Short circuit at output terminal at t = 1 ms (current-limit clamp; auto-retry timing not modelled)
rows = run('short', EF + 'Rload vcc 0 4.8\nSsc vcc 0 ctl 0 swm\nVctl ctl 0 pwl(0 0 {t1} 0 {t2} 1)\n.model swm sw(vt=0.5 ron=0.01 roff=1meg)'.format(t1=TR*1.5, t2=TR*1.5 + 1e-7),
           f'.tran 0.2u {TR*1.5 + 2e-3}', ['v(vcc)', 'i(L1)'])
summary['short'] = dict(i_peak=max(r[2] for r in rows), i_end=rows[-1][2])
svg('short', rows, [1, 2], ['VCC (V)', 'I(L1) (A)'], 'time (ms)', 'V / A', xscale=1e3, title='Output short at the terminal (current-limit clamp)')

# ---------------------------------------------------------------- report
S = summary
md = f'''# Simulation results (one channel)

Generated by `scripts/run_simulations.py` (ngspice shared library from KiCad 9.0.7). Netlists: `simulation/circuits/`,
raw data: `*.csv`, plots: `*.svg` in this folder.

## Scope and honesty statement

* The LOP-300-24 module is a certified encapsulated product without a published SPICE model. It is represented by
  datasheet behaviour only (24 V, 200 mVp-p ripple at 100 kHz, assumed output impedance {RMOD*1e3:.0f} mΩ + {LMOD*1e6:.1f} µH).
  The module's own control-loop response to load steps is **not** simulated; the load-step result shows only what the
  carrier's filter and protection path add.
* The TPS26631 eFuse is a behavioural model (ramp + current clamp). The 2× pulse current mode, thermal regulation and
  auto-retry timing are not modelled; they are taken from the datasheet in `calculations/protection_analysis.md`.
* Capacitor ESR (C4 {ESR_C4*1e3:.0f} mΩ) is an assumption pending the Panasonic FR datasheet value.

## Results

| Simulation | Result | Target | Verdict |
|---|---|---|---|
| Filter attenuation at 100 kHz (module PWM frequency) | {S["ac"]["att_100k_dB"]:.1f} dB | — | — |
| Filter resonance peak | {S["ac"]["peak_dB"]:+.1f} dB at {S["ac"]["peak_f"]/1e3:.1f} kHz | < +6 dB | {"OK" if S["ac"]["peak_dB"] < 6 else "CHECK"} |
| Output ripple with 200 mVp-p at module | {S["ripple"]["out_mVpp"]:.1f} mVp-p | ≤ 100 mVp-p | {"OK" if S["ripple"]["out_mVpp"] <= 100 else "FAIL"} |
| Load step 0.5→5 A: static drop (module Thevenin + carrier path) | {S["step"]["static_drop_mV"]:.0f} mV | see regulation budget | see note |
| Load step 0.5→5 A: transient undershoot beyond settled value | {S["step"]["dip_mV"]:.1f} mV | < 240 mV (1 %) | {"OK" if S["step"]["dip_mV"] < 240 else "CHECK"} |
| Load release 5→0.5 A: transient overshoot beyond settled value | {S["step"]["over_mV"]:.1f} mV | < 240 mV | {"OK" if S["step"]["over_mV"] < 240 else "CHECK"} |
| Start-up into 2.2 mF + 5 A: ramp / peak current | {S["startup"]["t_ramp_ms"]:.1f} ms / {S["startup"]["i_peak"]:.2f} A | ≤ I(OL) {ILIM:.1f} A | {"OK" if S["startup"]["i_peak"] <= ILIM*1.02 else "CHECK"} |
| Short circuit at terminal: peak / clamped current | {S["short"]["i_peak"]:.2f} A / {S["short"]["i_end"]:.2f} A | clamp at I(OL) | {"OK" if S["short"]["i_end"] <= ILIM*1.02 else "CHECK"} |

Notes:
* Ripple: the switching component is reduced to a few mV. Real ripple will be set by HF switching spikes
  (tens of MHz) coupling around the inductor; C5 (1 µF ceramic) at the terminal and short return paths address this.
  The 100 mVp-p target is expected to be met but is **not guaranteed** until measured (test plan P-1).
* Load step: the module's own regulation loop will add its transient (not specified by Mean Well); measure per test plan P-3.
* Static drop: about 73 mΩ hot (eFuse RON 45 mΩ max + Q1 + L1 + copper) sits after the module's regulation point, plus the
  assumed module output impedance. At 25 °C, typical parts give ≈ 55 mΩ, i.e. ≈ 0.27 V at 5 A. See the regulation budget in
  `calculations/power_budget.md` and design decision D-9.
* Short circuit: the peak value is C6 (1 µF at the eFuse output) discharging through L1 into the short, not eFuse current. The real TPS26631 trips within µs (fast-trip comparator) and then auto-retries; the behavioural model only
  shows that the steady current is limited to I(OL) and that the inductor limits di/dt.
'''
open(os.path.join(RES, 'summary.md'), 'w').write(md)
json.dump(summary, open(os.path.join(RES, 'summary.json'), 'w'), indent=1)
print(json.dumps(summary, indent=1))
