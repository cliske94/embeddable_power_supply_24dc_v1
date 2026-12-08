# EPS-24DC v2 – compact dual-channel isolated 24 V DC power supply with Modbus TCP (carrier board)

> **Status: v2 engineering prototype, rev 0.2 (2026-12-07, branch `development`). Not built, not tested, not certified, not production-ready.**
> v1 (rev 0.1) is on branch `main`; v2 keeps the whole v1 power path unchanged and adds an isolated Ethernet/Modbus TCP monitoring and remote-OFF domain.
> Mains voltage is lethal; building and testing it is for qualified people only (`testing/validation_plan.md`).

Two galvanically isolated **24 V / 5 A (120 W)** outputs, 240 W total, from **100–220 VAC** (rated marking
100–240 V, 50/60 Hz), on one embeddable PCB for an industrial enclosure. COM1 and COM2 are floating: not connected
to PE, N or each other.

![top render](hardware/pcb/renders/eps24dc_iso.png)

## How it works

Two certified **Mean Well LOP-300-24** open-frame modules (one per channel) sit on standoffs on a 2-layer, 2 oz
carrier board (v1: 205 × 126 mm; v2: 205 × 180 mm). The carrier provides the AC input (L/N/PE terminal, T6.3 A fuse in a shock-safe holder,
thermally protected MOV, X2 capacitor), the PE bonding, and per channel: reverse-blocking MOSFET → **TI TPS26631
eFuse** (6 A limit with 2× pulse, OVP cut-off 27.65 V, UVLO 19.2 V, thermal shutdown, auto-retry) → LC filter →
30 V TVS → screw terminal, with "on" and "fault" LEDs. Why this architecture: `architecture.md` (two AC/DC modules
cost about $85 against more than $475 for one AC/DC plus two 120 W isolated DC/DC bricks).

## v2: isolated Ethernet / Modbus TCP

A third isolated SELV domain (netclass `LOG`) sits in a 44 mm band between channel 1 and channel 2. The board grows from 205 × 126 to **205 × 180 mm**,
and routed slots at y = 67 and 117 mm separate the band from each channel.

* **Power**: an isolated 3 kVDC DC/DC (XP ITQ2405SA-H) per channel. Each one is fed from its module output before the eFuse, through a 0.5 A fuse, and the two are diode-ORed into a 5 V rail. The logic runs while either module is up, also after an eFuse trip.
* **Per-channel monitor (channel side)**: LM2936 3.3 V LDO and an ADS1115 16-bit ADC. It measures eFuse IMON current, terminal voltage, module voltage and an NTC beside the eFuse. A TI ISO1644 (5 kVrms) carries the I²C bus plus three GPIOs: fault, monitor-alive, and OFF request. OFF drives the eFuse SHDN through a BSS138.
  ISO1644 outputs default low, so **a dead or resetting logic domain leaves both outputs ON** (D-24).
* **Logic**: STM32G0B1CBT6 + WIZnet W5500 (hardwired TCP/IP, 25 MHz crystal), HR911105A RJ45 with magnetics. The shield goes to logic ground through 1 nF 2 kV ∥ 1 MΩ, never to PE.
  A 24AA02E48 holds the MAC address. SWD and a 3.3 V UART are on headers. There are RUN/MODBUS LEDs and a factory-reset button.
* **Firmware**: not written yet. The implementation plan for review is **`firmware/firmware_plan.html`**. It covers architecture, drivers, the Modbus register map, network configuration, fail-safe rules, bring-up, tests and milestones.
* **Routing**: the v2 traces were placed by `scripts/route_v2.py`, a grid A* router with negotiated congestion, run inside `scripts/build.sh`. The v1 copper is untouched. The result is DRC-clean but not hand-optimised; review it before ordering (`safety/design_risks.md` R-26).

## Key figures (calculated or simulated – not measured)

| | |
|---|---|
| Output | 2 × 24 V / 5 A continuous, independent and isolated |
| Convection envelope for 2 × 120 W | ≤ 51 °C (90 VAC), ≤ 54.5 °C (100 VAC), ≤ 59 °C (115 VAC), ≤ 61.5 °C (230 VAC); fan option above |
| Efficiency / heat | ≈ 89 % at 100 VAC, ≈ 29 W in the enclosure |
| Regulation at terminal | guaranteed −3.9 / +2.0 % (≈ ±1 % with SVR trim); target ±2 % |
| Ripple | simulated 4.5 mVp-p switching component; guaranteed ≤ 200 mVp-p (module); target ≤ 100 mVp-p |
| Current limit | 6.0 A (5.58–6.42 A) per channel, auto-retry |
| Isolation (carrier, DRC-verified as routed) | mains–SELV ≥ 119 mm, mains–PE ≥ 4.5 mm, SELV–PE ≥ 3.58 mm, CH1–CH2 ≥ 56 mm, CH1/CH2–network ≥ 6.0 mm + 2 mm slots |
| BOM cost (estimates, see note) | v2: $216 (1 pc), $155 (100 pcs), $126 (1000 pcs) per board, of which the network option is $67 / $43 / $33 |
| Verification | ERC 0 errors / 0 warnings; DRC 0 violations, 0 unconnected, schematic parity checked |

## Documents

| Topic | File |
|---|---|
| Requirements, missing specs, targets vs. guarantees | `requirements.md` |
| Architecture comparison (A / B / C) | `architecture.md` |
| Design decisions D-1 … D-28 (v2: D-22 … D-28) | `design_decisions.md` |
| **v2 firmware implementation plan (for review)** | `firmware/firmware_plan.html` |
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
scripts/build.sh                      # calculations, cost, footprints, schematic, ERC, PCB, v2 routing (~8-10 min), zone fill, DRC, isolation measurement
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
