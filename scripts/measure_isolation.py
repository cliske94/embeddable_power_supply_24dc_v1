#!/usr/bin/env python3
"""Measure the as-routed minimum spacing for every isolation rule.

Copies the board to hardware/_measure/, inflates every rule in eps24dc.kicad_dru to 150 mm, runs KiCad DRC and keeps
the smallest 'actual' distance reported per rule. Also proves the rule file is parsed (a rule that is not evaluated
reports nothing). Output: calculations/isolation_measured.json. Run after scripts/build.sh.
"""
import os, re, json, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.join(ROOT, 'hardware'); T = os.path.join(HW, '_measure')
shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
for f in ('eps24dc.kicad_pcb', 'eps24dc.kicad_pro', 'fp-lib-table', 'sym-lib-table'): shutil.copy(os.path.join(HW, f), T)
shutil.copytree(os.path.join(HW, 'footprints'), os.path.join(T, 'footprints'))
dru = open(os.path.join(HW, 'eps24dc.kicad_dru')).read()
open(os.path.join(T, 'eps24dc.kicad_dru'), 'w').write(re.sub(r'\(min [\d.]+mm\)', '(min 150mm)', dru))
subprocess.run(['kicad.kicad-cli', 'pcb', 'drc', '--severity-all', '-o', 'r.txt', 'eps24dc.kicad_pcb'], cwd=T, capture_output=True)
rep = open(os.path.join(T, 'r.txt')).read()
KEY = {'L-N': 'LN', 'Mains to PE': 'MAINS_PE', 'Mains to SELV': 'MAINS_SELV', 'SELV to PE': 'SELV_PE', 'S1 to S2': 'S1_S2', 'S1, S2 to network': 'S_LOG',
       'Mains to board edge': 'MAINS_EDGE', 'Mains to mounting hole': 'MAINS_HOLE', 'SELV to mounting hole': 'SELV_HOLE'}
res = {}
for b in re.split(r'\n(?=\[)', rep):
    m = re.search(r'actual ([\d.]+) mm', b); r = re.search(r'Rule: ([^;]+);', b); k = re.match(r'\[(\w+)\]', b)
    if not (m and r and k): continue
    key = next((v for n, v in KEY.items() if r.group(1).startswith(n)), None)
    if key:
        d = res.setdefault(key, {}); d[k.group(1)] = min(d.get(k.group(1), 1e9), float(m.group(1)))
shutil.rmtree(T)
# exact geometry for the edge and hole rules (the DRC run does not report a true minimum for them)
out = subprocess.run([os.path.join(ROOT, 'scripts', 'kipy.sh'), os.path.join(ROOT, 'scripts', '_edge_hole_check.py'),
                      os.path.join(HW, 'eps24dc.kicad_pcb')], capture_output=True, text=True).stdout
geo = json.loads([l for l in out.splitlines() if l.startswith('{')][-1])
for k, v in geo.items():
    res[k] = {'geometry': v}      # replaces the DRC figure for these rules
json.dump(res, open(os.path.join(ROOT, 'calculations', 'isolation_measured.json'), 'w'), indent=1)
missing = set(KEY.values()) - set(res)
print('measured:', {k: min(v.values()) for k, v in res.items()}); print('rules with no report (check!):', missing or 'none')
