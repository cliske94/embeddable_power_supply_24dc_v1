#!/bin/bash
# Full regeneration: footprints -> schematic -> ERC -> netlist -> PCB -> v2 routing -> pours -> DRC.  Usage: scripts/build.sh
set -e
export PYTHONHASHSEED=2      # fixed: reproducible board; seed 2 gives a complete routing with all ground pours joined
cd "$(dirname "$0")/.."
CLI=kicad.kicad-cli
python3 scripts/design_calcs.py >/dev/null
python3 scripts/isolation_calcs.py
python3 scripts/cost_calcs.py
python3 scripts/gen_footprints.py
python3 scripts/gen_schematic.py
R=$(python3 -c "import json;print(json.load(open('hardware/.gen_state.json'))['root_uuid'])")
echo "{\"meta\":{\"filename\":\"eps24dc.kicad_pro\",\"version\":3},\"sheets\":[[\"$R\",\"Root\"]]}" > hardware/eps24dc.kicad_pro
cd hardware
$CLI sch erc --severity-all -o schematic/erc_report.txt eps24dc.kicad_sch | tail -1
grep "ERC messages" schematic/erc_report.txt
$CLI sch export netlist -o schematic/eps24dc.net eps24dc.kicad_sch >/dev/null
cd ..
scripts/kipy.sh scripts/gen_pcb.py build
scripts/kipy.sh scripts/route_v2.py 2>&1 | grep -v -i 'warning' | grep -E -v '^iteration' || true   # v2 logic/monitor routing (see script)
scripts/kipy.sh scripts/gen_pcb.py fill
cd hardware
$CLI pcb drc --schematic-parity --severity-all -o pcb/drc_report.txt eps24dc.kicad_pcb | tail -1
grep -E "violations|unconnected|parity" pcb/drc_report.txt | grep Found
cd ..
python3 scripts/measure_isolation.py
python3 scripts/isolation_calcs.py >/dev/null
