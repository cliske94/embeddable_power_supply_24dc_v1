# Requirements

Source: the project brief "Compact Industrial Dual-Channel Isolated 24V DC Power Supply" (2026-12-04).
This file restates the brief, lists the specifications the brief does not give (and the assumption used for each),
and separates **engineering targets** from what the design can actually **guarantee** today.

## 1. Specified requirements

| ID | Requirement | Source |
|---|---|---|
| R-IN-1 | Input 100–220 VAC nominal, 60 Hz, universal (no selector) | brief §2 |
| R-IN-2 | Terminals L, N, PE; PE connected per safety rules; PE never used as a DC return | brief §2 |
| R-IN-3 | Input fuse, surge protection, EMI filtering, inrush management, safe abnormal operation | brief §2 |
| R-OUT-1 | Two outputs, each +24 VDC / 5 A / 120 W continuous, both at once (240 W, 10 A total) | brief §2 |
| R-OUT-2 | COM1, COM2 isolated from each other, from PE and from N, including protection, monitoring and auxiliary circuits | brief §2 |
| R-OUT-3 | A fault on one channel must not disable the other or connect to it | brief §2, §5 |
| R-OUT-4 | Targets: regulation ±2 %, ripple ≤ 100 mVp-p, automatic recovery where safe | brief §4 |
| R-OUT-5 | Per channel: overcurrent, short-circuit, overvoltage, thermal protection, output filtering, reverse-current protection where needed | brief §4, §5 |
| R-OUT-6 | Handle dynamic industrial loads (PLC start, relay coils, solenoids, sensors, comms) | brief §4 |
| R-PCB-1 | Compact embeddable PCB (not DIN rail), low part count and cost, industrial connectors, mounting holes | brief §7 |
| R-PCB-2 | Clear separation of AC input, protection, conversion, channel 1 and channel 2; no copper across isolation boundaries; slots where appropriate | brief §7 |
| R-PCB-3 | Two layers first; 2 oz copper where useful | brief §7 |
| R-TH-1 | Thermal analysis at 25 / 40 / 50 °C, restricted airflow, in an enclosure; no 240 W claim without support | brief §8 |
| R-EMC-1 | Suitable next to PLCs, relays, contactors; consider IEC 61000 series | brief §9 |
| R-SAF-1 | Insulation coordination from IEC 60664-1 / 62368-1 / 61010-1, not arbitrary distances; distinguish prototype / reviewed / certified | brief §13 |
| R-DOC-1 | KiCad project, ERC, DRC, Gerbers, drill, BOM, cost, calculations, FMEA, test plan, safety review | brief §10–§17 |

## 2. Missing specifications and the assumptions used

| ID | Not specified in the brief | Assumption used | Where it matters |
|---|---|---|---|
| M-1 | Maximum ambient / enclosure air temperature | Evaluated at 25, 40, 50 °C enclosure air; carrier local air = enclosure + 10 °C (A4) | `thermal_analysis.md` |
| M-2 | Cooling and orientation | Natural convection, board horizontal, ≥ 25 mm free air above the modules (A5) | derating |
| M-3 | Mains tolerance and frequency | Operation 85–264 VAC, 47–63 Hz (module range); rated marking 100–240 V, 50/60 Hz | isolation, fuse |
| M-4 | Overvoltage category, pollution degree, altitude | OVC II, PD2, ≤ 2000 m | `isolation_analysis.md` |
| M-5 | End-product safety standard | Carrier designed to IEC 62368-1 (same as modules); end product to be assessed (IEC 61010-2-201 / UL 61010-2-201 / UL 508A panel) | `safety/safety_review.md` |
| M-6 | Maximum load capacitance | ≤ 3.5 mF charges within the 16.5 ms ramp; larger loads start in thermal regulation | protection |
| M-7 | Hold-up time | Not required; module gives 16 ms at 180 W (more at 120 W) | — |
| M-8 | Remote sense, status outputs, enable inputs | v1: not required, LEDs only (D-20). **v2**: per-channel voltage/current/temperature/fault monitoring and remote OFF over Modbus TCP on an isolated Ethernet port (D-22 – D-24); firmware plan `firmware/firmware_plan.html` | schematic, firmware |
| M-9 | Parallel / redundant operation | Not required; reverse-current blocking included so DC-UPS or paralleled sources cannot back-feed | D-8 |
| M-10 | Board size limit | None given; minimised subject to isolation | v1 205 × 126 mm; v2 205 × 180 mm (D-25) |
| M-11 | Output connector type | Screw terminals 5.08 mm (field wiring up to the terminal's rating) | BOM |
| M-12 | Production volume | Cost at 1, 100, 1000 pcs | `bom/cost_analysis.md` |
| M-13 | Lifetime target | Not given; electrolytic life estimated | `thermal_analysis.md` |
| M-14 | Project directory name | The user asked for "embeddable power supply 24dc v1"; the brief's `industrial_dual_24v_supply/` was not used | D-1 |

## 3. Guaranteed specifications vs. targets

"Guaranteed" here means: follows from manufacturer datasheet limits and the design analysis. **Nothing below has been
measured on hardware yet.** After the validation tests, this table must be updated with measured values.

| Parameter | Engineering target | Guaranteed by design (worst case, datasheet + analysis) | Status / how to close the gap |
|---|---|---|---|
| Input voltage | 100–220 VAC, 60 Hz | 85–264 VAC, 47–63 Hz operation; full 2 × 120 W from 90 VAC within the thermal envelope | LOP-300 input derating (70 % at 80 VAC) included in `thermal_analysis.md` |
| Output voltage at the terminal | 24.0 V ± 2 % | **23.06–24.48 V** (−3.9 % / +2.0 %) with the module at its factory 24.0 V: module ±2 % tolerance plus carrier drop 0–0.46 V at 5 A hot | Trim each module's SVR to about +0.2 V at production test (D-9); measured typical then ≈ ±1 % (test P-2) |
| Output current | 5 A continuous per channel, both together | 5 A per channel continuous within the convection envelope below | — |
| Thermal envelope (2 × 120 W, convection) | 50 °C enclosure | ≤ 51 °C at 90 VAC, ≤ 54.5 °C at 100 VAC, ≤ 59 °C at 115 VAC, ≤ 61.5 °C at 230 VAC (air around the modules) | Above: derate, or add a 10.98 CFM fan (module CN101) |
| Current limit | > 5 A | 5.58–6.42 A (eFuse ±7 %), 2× for ≤ fault-timer duration | — |
| Short circuit | protected | limited to I(OL), auto-retry; other channel unaffected | test F-1/F-2 |
| Overvoltage | protected | eFuse cut-off 26.5–28.8 V; module OVP 26.4–31.2 V (latch, re-power) | — |
| Ripple and noise | ≤ 100 mVp-p | ≤ 200 mVp-p (module limit; the filter only reduces it). Simulation: 4.5 mVp-p switching component | Measure (P-1); target expected but not guaranteed |
| Load-step response | stable, < 1 % deviation | carrier filter adds < 5 mV (simulation); module loop response not specified by Mean Well | Measure (P-3) |
| Efficiency at 2 × 120 W | — | ≈ 89 % at 100 VAC (calculated) | Measure (P-6) |
| Isolation | COM1, COM2 floating; reinforced from mains | Module: I/P–O/P 4 kVac (2xMOPP), O/P–FG 1.5 kVac. Carrier: ≥ 8 mm mains–SELV, ≥ 3 mm SELV–PE, ≥ 6 mm + slot S1–S2 (DRC-checked) | Hipot (S-2) |
| Certification | — | **None.** Modules are certified; the assembly is an uncertified engineering prototype | `safety/safety_review.md` |
