# EPS-24DC v1 – compact dual-channel isolated 24 V DC power supply (carrier board)

> **Status: engineering prototype, rev 0.1 (2026-12-04). Not built, not tested, not certified, not production-ready.**
> Mains voltage is lethal; building and testing it is for qualified people only (`testing/validation_plan.md`).

Two galvanically isolated **24 V / 5 A (120 W)** outputs, 240 W total, from **100–220 VAC** (rated marking
100–240 V, 50/60 Hz), on one embeddable PCB for an industrial enclosure. COM1 and COM2 are floating: not connected
to PE, N or each other.

![top render](hardware/pcb/renders/eps24dc_iso.png)

## How it works

Two certified **Mean Well LOP-300-24** open-frame modules (one per channel) sit on standoffs on a 2-layer, 2 oz
carrier board (205 × 126 mm). The carrier provides the AC input (L/N/PE terminal, T6.3 A fuse in a shock-safe holder,
thermally protected MOV, X2 capacitor), the PE bonding, and per channel: reverse-blocking MOSFET → **TI TPS26631
eFuse** (6 A limit with 2× pulse, OVP cut-off 27.65 V, UVLO 19.2 V, thermal shutdown, auto-retry) → LC filter →
30 V TVS → screw terminal, with "on" and "fault" LEDs. Why this architecture: `architecture.md` (two AC/DC modules
cost about $85 against more than $475 for one AC/DC plus two 120 W isolated DC/DC bricks).

## Key figures (calculated or simulated – not measured)

| | |
|---|---|
| Output | 2 × 24 V / 5 A continuous, independent and isolated |
| Convection envelope for 2 × 120 W | ≤ 51 °C (90 VAC), ≤ 54.5 °C (100 VAC), ≤ 59 °C (115 VAC), ≤ 61.5 °C (230 VAC); fan option above |
| Efficiency / heat | ≈ 89 % at 100 VAC, ≈ 29 W in the enclosure |
| Regulation at terminal | guaranteed −3.9 / +2.0 % (≈ ±1 % with SVR trim); target ±2 % |
| Ripple | simulated 4.5 mVp-p switching component; guaranteed ≤ 200 mVp-p (module); target ≤ 100 mVp-p |
| Current limit | 6.0 A (5.58–6.42 A) per channel, auto-retry |
| Isolation (carrier, DRC-verified as routed) | mains–SELV ≥ 119 mm, mains–PE ≥ 4.5 mm, SELV–PE ≥ 3.58 mm, CH1–CH2 ≥ 6.0 mm + 2 mm slot |
| BOM cost (estimates, see note) | $145 (1 pc), $109 (100 pcs), $91 (1000 pcs) per board |
| Verification | ERC 0 errors / 0 warnings; DRC 0 violations, 0 unconnected, schematic parity checked |

## Documents

| Topic | File |
|---|---|
| Requirements, missing specs, targets vs. guarantees | `requirements.md` |
| Architecture comparison (A / B / C) | `architecture.md` |
| Design decisions D-1 … D-21 | `design_decisions.md` |
| Power budget, conductor sizing | `calculations/power_budget.md` |
| Thermal analysis (25 / 40 / 50 °C) | `calculations/thermal_analysis.md` |
| Protection analysis | `calculations/protection_analysis.md` |
| Isolation analysis (insulation coordination, measured spacing) | `calculations/isolation_analysis.md` |
| SPICE simulations | `simulation/results/summary.md`, netlists in `simulation/circuits/` |
| BOM (ratings, prices, alternates) / KiCad BOM export | `bom/bom.csv`, `bom/bom_kicad_export.csv` |
| Cost analysis (1 / 100 / 1000) | `bom/cost_analysis.md` |
| Datasheets | `datasheets/` and `datasheets/README.md` |
| Schematic PDF / PCB PDFs / 3D renders | `hardware/schematic/eps24dc_schematic.pdf`, `hardware/pcb/*.pdf`, `hardware/pcb/renders/` |
| ERC / DRC reports | `hardware/schematic/erc_report.txt`, `hardware/pcb/drc_report.txt` |
| Gerbers, drill, assembly, fab package | `manufacturing/` (`eps24dc_fab_package.zip`) |
| Fabrication and assembly notes | `manufacturing/fabrication_notes.md` |
| Test and validation plan / results template | `testing/validation_plan.md`, `testing/test_results_template.md` |
| Safety review and FMEA | `safety/safety_review.md` |
| Limitations and open risks | `safety/design_risks.md` |

## Rebuilding

Everything is generated from the scripts; edit a script, not the generated file.

```bash
scripts/build.sh                      # calculations, cost, footprints, schematic, ERC, PCB, zone fill, DRC, isolation measurement
python3 scripts/run_simulations.py    # ngspice simulations (KiCad's ngspice library)
scripts/export.sh                     # Gerbers, drill, positions, PDFs, renders, BOM export, fab zip
```

Requires KiCad 9 (snap, `kicad.kicad-cli`) and Python 3. `scripts/kipy.sh` runs Python with KiCad's `pcbnew` module.
The KiCad project is `hardware/eps24dc.kicad_pro` and can be opened in KiCad normally.

## Before anyone builds this

1. Read `safety/design_risks.md`. In particular: obtain the missing datasheets (R-01), verify the mains terminal
   rating (R-02), and replace estimated prices with quotes (R-10).
2. Build one prototype and follow `testing/validation_plan.md` from the pre-power checks onwards.
3. Have the design and test results reviewed by an independent safety engineer (gate G2) before any use outside the lab.

Prices: only the module prices and the TPS26631 1000-piece range come from distributor listings (2026-12-04);
the rest are designer estimates and are labelled so in `bom/bom.csv`.
