# Safety review – EPS-24DC rev 0.1

> **Status: ENGINEERING PROTOTYPE. NOT CERTIFIED. NOT PRODUCTION-READY.**
> This is a design-stage self-review written with the design. It is not a review by an independent safety engineer,
> and no part of the assembly has been tested. The Mean Well modules carry their own certifications; those cover the
> modules only, not this carrier, its harnesses or the end product.

## 1. Maturity stages

| Stage | What it means | What it requires | This design |
|---|---|---|---|
| **Prototype** (gate G0 → G1) | Built for bench evaluation by qualified people. May be used only in a lab, behind protective measures | Design calculations, ERC/DRC, isolation analysis, this self-review | **Current stage.** Documents complete; nothing built or measured |
| **Safety-reviewed design** (gate G2) | An independent, competent safety engineer has reviewed the design and test evidence against the chosen end-product standard, and the open items in §6 are closed | Validation tests passed (`testing/validation_plan.md`), isolation checked on hardware (hipot, creepage measured on the real board), datasheets for all safety-critical parts, risk register closed or accepted | Not started |
| **Certified product** (gate G3) | A certification body (NRTL such as UL, CSA, TÜV, Intertek) has tested and listed or certified the product, with factory follow-up inspections | Formal test by the body, construction review, marking, manuals, production routine tests, factory surveillance | Not started. **No certification may be claimed.** |

## 2. Standards considered

| Standard | Scope and how it was used |
|---|---|
| IEC 62368-1 (ed. 3) | Audio/video, ICT equipment. The modules are certified to it; the carrier's clearances and creepages were derived from its Tables 10 and 17 (transcribed, see `calculations/isolation_analysis.md`). Main design basis |
| IEC 61010-1 (ed. 3) / IEC 61010-2-201 | Measurement, control and laboratory equipment; 61010-2-201 covers control equipment such as PLCs and their power supplies. Likely end-product standard for an industrial control cabinet. **Its tables were not transcribed**: the reviewer must compare §3 of the isolation analysis with IEC 61010-1 Annex K / Tables K.x |
| IEC 60664-1 | Insulation coordination for low-voltage equipment: overvoltage categories, pollution degree, material groups and the creepage and clearance tables behind both product standards. Used for OVC II / PD2 / group IIIb and the 2500 V rated impulse |
| IEC 61000-x | EMC: module data per IEC 61000-4-2/-3/-4/-5/-6/-8/-11 and 61000-3-2; end product to IEC 61000-6-2 (immunity) and 61000-6-4 (emission). Pre-compliance in the test plan |
| UL 62368-1 / UL 61010-1 / UL 61010-2-201 | North-American versions; same technical content with national differences (e.g. wire, fuse holder and terminal ratings must be UL recognised) |
| UL 508A | Industrial control panels in North America; the panel builder will look for UL-recognised components. The modules are UL 62368-1 recognised; the carrier is not |
| IEC 61131-2 | PLC equipment: 24 V DC supply range 19.2–30 V; used to place the eFuse OVP below 30 V |
| IEC 60950-1 | Withdrawn; replaced by IEC 62368-1. Not used |

## 3. Safety concept

1. **Mains ↔ outputs (reinforced, 2xMOPP):** provided by the certified modules (4 kVac I/P–O/P). On the carrier, the
   mains strip and the SELV strip are ≥ 119 mm apart (design floor 8 mm, reinforced), and no copper crosses.
2. **Mains ↔ PE (basic):** carrier mains copper is ≥ 4.5 mm from PE copper (required 2.5 mm creepage); the modules
   provide their own I/P–FG insulation.
3. **Protective earth:** J1 PE → 3.5 mm PE track → plated mounting hole H1 (chassis bond) and the three FG holes of
   each module on metal standoffs. The PE track is sized for the IEC 62368-1 protective-bonding test current
   (see `calculations/power_budget.md`).
4. **Outputs (SELV, floating):** COM1 and COM2 have no connection to PE, N or each other on the carrier. Only the
   modules' internal O/P–FG Y capacitors couple them (leakage path; checked in S-1/P-9).
5. **Overcurrent:** F1 for the mains side (both modules); eFuse 6 A per output; module OLP behind it.
6. **Fire:** all power parts are run well below their ratings (`thermal_analysis.md`); F1 has a 1500 A breaking
   capacity; RV1 is thermally protected so a degraded MOV disconnects instead of burning. PCB material should be
   V-0 (to be specified to the fab, see design_risks R-08).
7. **Marking (silkscreen):** "DANGER – MAINS VOLTAGE", input rating, fuse rating, L/N/PE, "ENGINEERING PROTOTYPE –
   NOT CERTIFIED".

## 4. Findings of this self-review

| # | Finding | Severity | Action |
|---|---|---|---|
| SR-1 | Creepage and clearance values come from hand-transcribed tables; IEC 61010-1 values not checked | High | Reviewer to check against the standards (R-03) |
| SR-2 | Several safety-critical datasheets were not obtained (TMOV, fuse, X2 capacitor, WAGO terminal, output terminal) | High | Obtain and check ratings and approvals (R-01, R-02, R-11) |
| SR-3 | WAGO 236-203 voltage rating (IEC/UL) not verified; the brief's mains category may need ≥ 300 V | High | Verify; Phoenix MKDS alternate (R-02) |
| SR-4 | TMOV footprint outline assumed (14 mm disc); clearance from its body to other parts not proven | Medium | Check body size against the datasheet (R-12) |
| SR-5 | Shock-safe fuse holder is rated OVC III / PD3 — better than needed | — | none |
| SR-6 | Open-frame modules expose primary circuits: the end product must provide an enclosure (fire and electrical) and prevent access | High | State in the installation notes; no operator access to the board |
| SR-7 | Hot surfaces: module heatsinks may exceed touch limits | Medium | Enclosure; measure in P-5 |
| SR-8 | Mounting: metal standoffs and screws reduce distances from mains copper on the modules to the carrier | Medium | Keep-outs under modules; NPTH with nylon standoff at the non-FG hole per Mean Well; verify standoff diameter ≤ 6 mm |
| SR-9 | Hipot of outputs to PE must not exceed the module O/P–FG rating (1.5 kVac) | Medium | Stated in the test plan §7 |
| SR-10 | Production routine tests (hipot, earth continuity) not defined for production | Medium | Define in the end-product standard at G2 |

## 5. FMEA

Severity S, occurrence O and detection D on a 1–10 scale (10 = worst); RPN = S × O × D. These are design-stage
estimates, not field data. **Residual risk** is what remains with the protection in place.

| # | Failure mode | Cause | Effect | Detection | Protection / mitigation | S | O | D | RPN | Residual risk |
|---|---|---|---|---|---|---|---|---|---|---|
| FM-1 | AC input loss | upstream breaker, wiring, mains outage | both outputs drop after hold-up (≥ 16 ms) | outputs off, green LEDs off | none needed; clean shutdown, automatic restart | 4 | 5 | 2 | 40 | Load loses power: system-level UPS if needed |
| FM-2 | AC brown-out / dips | weak supply, motor starts | outputs droop or restart | green LED, UVLO 19.2 V keeps output off below threshold | module UVP and PFC; eFuse UVLO prevents low-voltage operation of loads | 4 | 5 | 3 | 60 | Load resets during long dips |
| FM-3 | Mains surge / burst | lightning, switching of inductive loads | stress on modules and carrier | test I-9/E-4; MOV degradation not visible | RV1 TMOV (thermal disconnect); modules rated IEC 61000-4-5 level 4; F1 | 7 | 4 | 5 | 140 | Repeated surges age RV1; in OVC III locations an upstream SPD is needed |
| FM-4 | Sustained overvoltage (e.g. 400 V L–L miswiring) | installation error | RV1 conducts heavily, modules out of spec | F1 opens / RV1 disconnects | RV1 + F1 + TMOV thermal link | 8 | 2 | 3 | 48 | Modules may be damaged; no fire expected (verify I-10) |
| FM-5 | Module failure (no output) | component ageing, overheating | one channel off; other channel unaffected | green LED off on that channel | independent module per channel | 5 | 3 | 2 | 30 | Loss of one channel |
| FM-6 | Module failure – primary short | primary MOSFET/capacitor failure | F1 opens, **both** channels off | both outputs off | F1 (and module internal fuse) | 6 | 2 | 2 | 24 | Shared fuse: one module failure disables both (accepted, D-11) |
| FM-7 | Module failure – output overvoltage | regulation loop failure | up to module OVP 31.2 V on its output | red LED (eFuse OVP) | eFuse OVP cut-off 26.5–28.8 V; module OVP latches; TVS above 33 V | 8 | 2 | 2 | 32 | Very low: two independent OV layers |
| FM-8 | Output short circuit | field wiring fault, failed load | channel output collapses | red LED, output off | eFuse current limit 6 A + fast trip, auto-retry; other channel isolated | 5 | 6 | 2 | 60 | Load wiring must be rated ≥ 6.42 A or have its own protection |
| FM-9 | Output overload (5–6.4 A) | too many loads | eFuse in current limit, heating | red LED during limit | eFuse thermal regulation and shutdown; module OLP | 5 | 5 | 3 | 75 | Continuous operation near 6.4 A heats U1: verify in F-3 |
| FM-10 | Output undervoltage | module derating, high carrier drop, brown-out | loads see < 23 V | measure; UVLO cut-off below 19.2 V | SVR trim (D-9); thermal envelope | 4 | 4 | 5 | 80 | Between 19.2 V and the regulation limit the output stays on (by design, IEC 61131-2 allows 19.2 V) |
| FM-11 | Overtemperature (enclosure too hot) | ambient above envelope, blocked airflow | module derating, OTP shutdown; ageing | module OTP, output off | thermal envelope stated; fan option; eFuse TSD | 6 | 4 | 4 | 96 | Installer must respect the envelope or fit a fan |
| FM-12 | Connector failure – mains terminal loose | poor tightening, vibration | arcing, heating at J1 | not detectable electrically before failure | WAGO spring clamp (vibration-resistant); torque/inspection | 8 | 3 | 6 | 144 | Installation quality; terminal rating still to verify (SR-3) |
| FM-13 | Connector failure – harness contact | bad crimp, vibration | heating at VH contacts, intermittent output | thermal test P-5; inspection | 3 contacts per pole share 5 A; crimp to JST spec; strain relief | 6 | 3 | 5 | 90 | Crimp quality control needed in production |
| FM-14 | Connector failure – output terminal | loose screw, undersized wire | heating, intermittent | P-5 | 5.08 mm terminal rated > 10 A (verify) | 5 | 3 | 5 | 75 | Field wiring practice |
| FM-15 | PE disconnected | wiring error, broken PE conductor | modules' Y-capacitor leakage appears on chassis (< 0.5 mA each); loss of fault protection | earth continuity test S-3 (production) | PE terminal clearly marked; 3.5 mm track; standoffs bonded | 9 | 2 | 6 | 108 | End product must test PE continuity in production |
| FM-16 | Isolation failure mains → output (module) | module insulation breakdown | hazardous voltage on SELV output | hipot test (production), RCD upstream | 2xMOPP in module; carrier spacing ≥ 8 mm (actual ≥ 119 mm) | 10 | 1 | 5 | 50 | Very low; relies on certified modules |
| FM-17 | Isolation failure on carrier (contamination, carbon tracking, solder ball) | pollution, conductive dust, assembly defect | arcing L–N or mains–PE; PE fault | IR test S-1, visual inspection | creepage designed for PD2 with margin; conformal coat if PD3 expected | 8 | 2 | 5 | 80 | PD3 environments need coating or an IP54 enclosure |
| FM-18 | Isolation COM1 ↔ COM2 | contamination across the slot, wiring error in the field | channels no longer independent | S-4 | 6 mm + 2 mm routed slot; separate output terminals | 5 | 2 | 5 | 50 | Field wiring can still join them (end-user decision) |
| FM-19 | Ageing – electrolytic capacitors | high temperature | rising ripple, eventual module failure | ripple measurement at service | low ripple current; ≥ 26 years at 60 °C (C4/C9); module MTBF 2.8 Mh | 4 | 3 | 6 | 72 | Module electrolytics set life; Mean Well gives no life figure in the datasheet |
| FM-20 | Ageing – MOV | repeated surges | leakage, heating, disconnect | F1 or thermal link opens; no indicator | TMOV thermal protection | 5 | 3 | 7 | 105 | No indication of degraded RV1 (an indicator could be added in rev 0.2) |
| FM-21 | Simultaneous maximum load (2 × 5 A) at hot ambient | normal use at limit | module near its derating limit, eFuse TJ ≈ 96 °C at 50 °C | P-5, F-11 | 67 % module loading; 2 oz copper; thermal envelope | 6 | 5 | 3 | 90 | Above the envelope: derate or fan |
| FM-22 | Reverse back-feed from external source | DC-UPS, paralleled supply, regenerating motor | current into module output | F-8 | Q1 blocking FET; eFuse OVP; TVS | 5 | 3 | 3 | 45 | Low |
| FM-23 | Crossed DC harness | assembly error | eFuse sees negative input | output stays off | Q1 + TPS2663 reverse-input protection (−60 V) | 4 | 3 | 2 | 24 | Low |
| FM-24 | eFuse failure short (FET shorted) | overstress, ESD | channel loses current limit and OVP; module OLP still active (105–180 % of 300 W ≈ 13–22.5 A, hiccup after 3 s) | not detected in normal operation | module OLP; field wiring sizing | 7 | 2 | 8 | 112 | **Single-fault: current up to module OLP**; installer should protect output wiring with a fuse or size it for ≥ 23 A |

Highest RPN items (≥ 100): FM-12, FM-3, FM-24, FM-15, FM-20. Each has an action in `design_risks.md`.

## 6. Gates

| Gate | Condition | Status |
|---|---|---|
| G0 | Design documented, ERC/DRC clean, isolation rules active | **passed** (2026-12-04) |
| G1 | Prototype built; pre-power checks S-0 to S-5 passed | open |
| G2 | Validation tests passed; independent safety review closed SR-1 to SR-10 and the risk register | open |
| G3 | Certification by a certification body for the end product | open |

The design may be called "production-ready" only after G2, and sold as certified only after G3.
