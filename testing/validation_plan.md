# Validation and test plan – EPS-24DC rev 0.1

> **Mains voltage is lethal. These tests must be carried out only by qualified personnel**, on a bench with an
> isolation transformer or isolated AC source, an RCD, a ground-fault-safe setup, a clear "live work" area, and a
> second person present for mains and dielectric (hipot) tests. The unit under test (UUT) is an uncertified
> prototype. Treat the carrier, modules and harnesses as live whenever AC is connected, and for 1 minute after
> removal (module bulk capacitors). Wear eye protection for fault tests (TVS, MOV and fuse failures can eject material).

Record every result in `test_results_template.md` (copy it per unit). A result is valid only with the equipment
serial numbers, calibration dates, ambient temperature and the UUT serial number.

## 1. Equipment

| ID | Equipment | Minimum requirement |
|---|---|---|
| EQ-1 | Programmable AC source, isolated | 0–270 VAC, 47–63 Hz, ≥ 500 VA, voltage-step and dip capability (or variac + isolation transformer for basic tests) |
| EQ-2 | Power analyser | V, A, W, PF, THD; 0.2 % basic accuracy (e.g. Yokogawa WT300 class) |
| EQ-3 | 2 × electronic DC loads | ≥ 60 V, ≥ 15 A, ≥ 300 W, CC/CR modes, dynamic mode with ≥ 0.1 A/µs slew; or one dual-channel load with **isolated** channels |
| EQ-4 | Oscilloscope | ≥ 200 MHz, 4 channels, at least two isolated channels or differential probes for mains; 20 MHz bandwidth limit |
| EQ-5 | Probes | 10:1 passive probe with spring-tip ground (ripple), high-voltage differential probe (≥ 1000 V CAT II), current probe ≥ 50 A peak, DC to ≥ 1 MHz |
| EQ-6 | DMM | 4½ digits (6½ preferred for regulation), CAT III 600 V |
| EQ-7 | Thermocouples + logger | Type K, ≥ 8 channels, ±1 °C; and/or calibrated thermal camera |
| EQ-8 | Temperature chamber or enclosure + heater | 25–55 °C controlled, no forced airflow over the UUT |
| EQ-9 | Insulation resistance tester | 500 VDC |
| EQ-10 | Hipot (dielectric strength) tester | AC 0–5 kV or DC 0–6 kV, adjustable trip current, ramp control |
| EQ-11 | Earth bond tester | 25 A or 2 × rated current, 4-wire |
| EQ-12 | Surge / EFT generator (pre-compliance or accredited lab) | IEC 61000-4-5 combination wave 1.2/50 – 8/20 µs, IEC 61000-4-4 burst |
| EQ-13 | ESD gun | IEC 61000-4-2, 8 kV contact / 15 kV air |
| EQ-14 | LISN + spectrum analyser/EMI receiver | CISPR 16-1-2 LISN, 150 kHz–30 MHz, quasi-peak/average detectors |
| EQ-15 | Short-circuit fixture | MOSFET or relay switch rated ≥ 30 A, ≤ 20 mΩ total with leads |

## 2. Pre-power checks (no mains)

| ID | Test | Method | Acceptance |
|---|---|---|---|
| S-0 | Visual and build check | `manufacturing/fabrication_notes.md` inspection list; harness pinout against LOP-300 CN1/CN2 | no defect |
| S-1 | Insulation resistance | 500 VDC, 60 s: (L+N) → PE; (L+N) → COM1; (L+N) → COM2; COM1 → PE; COM2 → PE; COM1 → COM2 | ≥ 100 MΩ each (expect less where the modules' Y capacitors and bleeders are fitted: record, and confirm ≥ 10 MΩ) |
| S-3 | PE continuity | Earth bond tester, 25 A, 60 s: J1 PE → each FG standoff and H1 | ≤ 0.1 Ω |
| S-4 | Output isolation check | DMM ohms: COM1 ↔ COM2, COM1 ↔ PE, COM2 ↔ PE, COM ↔ N | open (> 20 MΩ) |
| S-5 | DC low-voltage bring-up (optional, modules disconnected) | 24 V lab supply, 1 A limit, into J4/J6; check eFuse turn-on, LEDs, UV/OV thresholds by ramping the supply | UVLO 18.4–20.0 V (19.16 V nominal, ≈ ±4 % incl. resistors); OVP 26.5–28.8 V; green LED on, red LED off in normal state |

## 3. Input tests

| ID | Test | Conditions | Measure | Acceptance |
|---|---|---|---|---|
| I-1 | Operation at low line | 100 VAC 60 Hz (also 90 VAC for margin), both channels 5 A | V(OUT1), V(OUT2), P(IN), PF, I(IN) | outputs within the regulation limit (P-2); I(IN) ≤ 3.1 A rms |
| I-2 | Intermediate line | 120 VAC and 160 VAC, 60 Hz | as I-1 | as I-1 |
| I-3 | High line | 220 VAC and 240 VAC (264 VAC for margin), 60 Hz and 50 Hz | as I-1 | as I-1 |
| I-4 | Start-up | 100 and 220 VAC; no load, 2 × 5 A CC, 2 × 5 A CR, and 2 × 5 A with 2.2 mF load capacitance; switch on at 0° and 90° phase | V(OUT) rise, overshoot, start-up delay, inrush peak (current probe on L) | monotonic rise, overshoot ≤ 1 V (4 %), delay ≤ 2 s (module spec 1000 ms at 230 VAC, 1500 ms at 115 VAC, full load; record), inrush ≤ 2 × 80 A, F1 intact after 10 cold starts |
| I-5 | Hot restart | after 30 min at full load, AC off 1 s, on again (warm NTC) × 5 | inrush peak | F1 intact; record peak |
| I-6 | Shut-down | AC removed at full load and at no load | V(OUT) decay, overshoot, hold-up time | monotonic decay, no restart oscillation; hold-up recorded |
| I-7 | Brown-out | ramp 100 → 60 → 100 VAC at 1 V/s, full load | output behaviour | no damage, clean recovery; record drop-out and recovery voltages |
| I-8 | Dips / interruptions (pre-compliance, IEC 61000-4-11) | 0 % for 0.5 cycle, 70 % for 25 cycles, 0 % for 250 cycles at 100 and 220 VAC | outputs | criterion A for 0.5 cycle (hold-up), B or C otherwise, no damage |
| I-9 | Surge (pre-compliance, IEC 61000-4-5) | 1 kV and 2 kV L–N; 2 kV and 4 kV L/N–PE; 5 + / 5 − at 0/90/180/270°; at 220 VAC, full load | outputs, RV1, F1 | criterion B (temporary deviation, self-recovery), no damage, F1 intact |
| I-10 | Abnormal input | 300 VAC for 1 min (above rating, behind a sacrificial fuse and isolation transformer) | RV1, F1 | no fire, no ejected material, safe failure (RV1 thermal disconnect or F1 open) |

## 4. Output tests (each at 100 VAC and 220 VAC; record ambient)

| ID | Test | Conditions | Acceptance |
|---|---|---|---|
| O-1 | No load | both channels 0 A | V(OUT) 23.5–24.5 V, stable, no burst > 200 mVp-p |
| O-2 | Load steps static | each channel 25 %, 50 %, 75 %, 100 % (1.25 / 2.5 / 3.75 / 5 A), other channel at the same load | V(OUT) at every point within the regulation limit (P-2) |
| O-3 | Channel 1 alone | CH1 0–5 A, CH2 0 A | CH1 in limit; CH2 unchanged within 50 mV |
| O-4 | Channel 2 alone | CH2 0–5 A, CH1 0 A | as O-3 |
| O-5 | Both at maximum | 2 × 5 A continuous, 4 h at 25 °C, then thermal tests (P-5) | no shutdown, in regulation |
| O-6 | Cross-regulation | CH1 0 ↔ 5 A while CH2 at 2.5 A and the reverse | other channel deviates ≤ 50 mV |

## 5. Fault tests

| ID | Test | Conditions | Acceptance |
|---|---|---|---|
| F-1 | Short circuit CH1 | EQ-15 at J5, 10 s and 1 h, other channel at 5 A; at 100 and 220 VAC | CH1 current limited (peak and steady recorded); CH2 stays in regulation (≤ 100 mV dip); no component exceeds its rating (U1 in thermal regulation/auto-retry is expected); no smoke |
| F-2 | Short circuit CH2 | as F-1 | as F-1 |
| F-3 | Overload CH1 | 5.5 → 7 A in 0.1 A steps, 10 s each | trip at I(OL) 5.58–6.42 A; 2× pulse behaviour recorded |
| F-4 | Overload CH2 | as F-3 | as F-3 |
| F-5 | Recovery | remove short / overload | output returns automatically (auto-retry) within ≤ 1 s, no overshoot > 1 V |
| F-6 | Both shorted | J5 and J7 shorted together for 1 h | both protected; no PE or COM-to-COM current; modules undamaged |
| F-7 | Output overvoltage | apply 30 V from an external supply through 10 Ω to J5 (UUT running) | eFuse disconnects (OVP), red LED on, back-feed current to the module ≤ 1 mA; recovers when removed |
| F-8 | Reverse back-feed | external 24.5 V source on J5 with the module off | Q1 blocks; current into the board ≤ 1 mA (eFuse output leakage) |
| F-9 | Module OVP (simulated) | turn SVR to maximum at no load | eFuse cuts off at 26.5–28.8 V before the module OVP; record |
| F-10 | Fault LED / indication | all faults above | red LED on during fault, green off when the output is off |
| F-11 | Simultaneous maximum load at hot ambient | 2 × 5 A at the top of the thermal envelope (P-5) for 4 h | no thermal shutdown; temperatures within P-5 limits |

## 6. Performance tests

| ID | Test | Method | Acceptance |
|---|---|---|---|
| P-1 | Ripple and noise | 20 MHz bandwidth limit, 10:1 probe with spring ground directly across J5 with 0.1 µF + 47 µF at the terminal (Mean Well/JEITA method); full load, 100 and 220 VAC | target ≤ 100 mVp-p; must be ≤ 200 mVp-p |
| P-2 | Line and load regulation | DMM at the terminal, O-2 and I-1–I-3 points | target ±2 % (23.52–24.48 V) after SVR trim; record worst case |
| P-3 | Dynamic response | load 0.5 ↔ 5 A, 50 % duty, 100 Hz, 0.1 A/µs and 1 A/µs | deviation ≤ 1.2 V (5 %), recovery ≤ 1 ms, no oscillation; record |
| P-4 | Start-up overshoot | from I-4 | ≤ 1 V |
| P-5 | Thermal | UUT in its enclosure or chamber with no forced air, thermocouples on: U1, U2 (top), Q1, Q3, L1, L2, C4, C9, J5, J7, F1, module transformer and heatsinks, enclosure air 25 mm above modules. 2 × 5 A at 25, 40 and 50 °C enclosure air, 100 VAC (worst case); stabilise (< 1 °C / 15 min) | U1/U2 TJ estimate ≤ 110 °C; C4/C9 ≤ 85 °C; terminals ≤ terminal rating; module key points within Mean Well's limits; compare with `calculations/thermal_analysis.md` |
| P-6 | Efficiency | EQ-2 at input, DMM at outputs; 25/50/75/100 % on both channels | record; full load ≥ 87 % at 100 VAC (calculated ≈ 89 %) |
| P-7 | Isolation resistance | after P-5, repeat S-1 | as S-1 |
| P-8 | Dielectric withstand – **type test only** | see §7 | no breakdown |
| P-9 | Touch current | IEC 62368-1 / IEC 60990 network, at 264 VAC, PE open | ≤ 3.5 mA (module earth leakage < 500 µA each at 264 VAC, so ≈ 1 mA expected); record |

## 6a. v2 network / Modbus functional tests

The firmware test cases FW-1 … FW-11 and the bring-up sequence are in `firmware/firmware_plan.html`. The hardware-level checks are:

| ID | Test | Method | Pass |
|---|---|---|---|
| N-1 | Logic supply from either channel | Power CH1 only, CH2 only, both; measure LG_5V, LG_3V3, LG_3V3A | 3.3 V ± 3 % in all three cases; logic keeps running when one module is switched off |
| N-2 | Fail-safe output state | Output loaded; hold MCU in reset; remove F101/F201 (logic unpowered) | Both outputs stay ON in every case |
| N-3 | Remote OFF | Modbus coil write per channel, scope on the output | Output off within 50 ms; other channel unaffected |
| N-4 | Monitoring accuracy | DMM / shunt reference at 0, 2.5, 5 A and 24 V; NTC against a thermocouple | Within the firmware-plan limits after calibration |
| N-5 | Ethernet link | 10/100 Mbit/s auto-negotiation with 2 switch brands, 100 m cable, 24 h ping + Modbus polling | No link drops |
| N-6 | Short circuit with monitoring | Repeat F-1/F-2 while polling | FAULT reported, counter increments, Modbus keeps answering |

## 7. Dielectric withstand (hipot)

* Remove (or note) the module Y capacitors' effect: AC hipot will show capacitive current. Use DC hipot where allowed.
* **Do not hipot the outputs to PE above the module's O/P–FG rating (1.5 kVac).**
* Ramp over ≥ 5 s, hold 60 s, ramp down.

| Barrier | Test voltage (type test, prototype) | Basis | Acceptance |
|---|---|---|---|
| (L+N) → PE | 1.5 kVac (2.1 kVdc) | IEC 62368-1 basic insulation, mains ≤ 250 V; below the module's 2 kVac I/P-FG | no breakdown, trip set to 10 mA (record leakage) |
| (L+N) → (COM1+COM2+outputs), PE floating | 3.0 kVac (4.2 kVdc) | reinforced insulation; module I/P-O/P rated 4 kVac | no breakdown |
| COM1 → COM2 | 500 Vac or 707 Vdc | functional insulation between SELV circuits (not a standard requirement; checks the carrier spacing and the modules' O/P–FG Y-capacitor path) | no breakdown |
| (COM1+COM2) → PE | 500 Vac | functional / SELV–PE; ≤ module 1.5 kVac rating | no breakdown |
| v2: COM1 → logic (LG_GND), COM2 → logic | 500 Vac or 707 Vdc | functional insulation between SELV circuits through PS101/PS201 (3 kVDC) and U103/U203 (5 kVrms) | no breakdown |
| v2: Ethernet cable (all 8 RJ45 pins shorted) → logic + COM1 + COM2 | 1500 Vrms, 60 s | IEEE 802.3 MDI isolation through the J303 magnetics | no breakdown |

The final test voltages must be set by the safety reviewer according to the end-product standard. Production units
receive a routine test (normally a shorter test of the reinforced barrier) defined by that standard.

## 8. EMC pre-compliance

| ID | Test | Standard | Level / limit | Acceptance |
|---|---|---|---|---|
| E-1 | Conducted emission | CISPR 32 / EN 55032 (or CISPR 11 per end product), 150 kHz–30 MHz, LISN | Class A (industrial); Class B as a goal | below limit with ≥ 6 dB margin at 100 and 230 VAC, 2 × 5 A resistive load, outputs floating and with COM bonded to PE (both recorded) |
| E-2 | Radiated emission (pre-scan) | CISPR 32, 30 MHz–1 GHz, near-field probe + 3 m if available | Class A | find hot spots (harness routing) |
| E-3 | ESD | IEC 61000-4-2 | ±4 kV contact, ±8 kV air on output terminals and accessible metal | criterion B |
| E-4 | EFT / burst | IEC 61000-4-4 | ±2 kV on AC, ±1 kV on output cables (capacitive clamp) | criterion B |
| E-5 | Surge | IEC 61000-4-5 | see I-9; ±1 kV line–earth on output cables > 30 m (if applicable) | criterion B |
| E-6 | Conducted RF immunity | IEC 61000-4-6 | 10 V, 150 kHz–80 MHz | criterion A |
| E-7 | Radiated immunity | IEC 61000-4-3 | 10 V/m, 80 MHz–1 GHz (IEC 61000-6-2 level) | criterion A |
| E-8 | Harmonics | IEC 61000-3-2 | Class A | within limits (modules have PFC) |

Industrial environment levels from IEC 61000-6-2 (immunity) and IEC 61000-6-4 (emission). Pre-compliance results do
not replace accredited testing.

## 9. Pass / fail and sign-off

The prototype passes the validation stage only if every test in sections 2–6 passes, or a deviation is accepted
in writing with its reason. The results then go to the safety review (`safety/safety_review.md`, gate G2).
