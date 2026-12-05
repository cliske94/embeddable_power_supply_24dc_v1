# Design limitations and outstanding risks – rev 0.1

| ID | Risk / limitation | Consequence | Action to close | Owner / gate |
|---|---|---|---|---|
| R-01 | Datasheets not obtained for TMOV14RP275E, 021506.3MXP, SMCJ30A, XAL1010, EEU-FR1H471, R463F310040M1M, WAGO 236-203, Phoenix 1715721, JST VH | Ratings marked "verify" in the BOM are unconfirmed | Download from manufacturer sites (`datasheets/README.md`) and check every value used | G1 |
| R-02 | WAGO 236-203 voltage rating and approvals not verified | The mains terminal may be under-rated for the installation | Verify IEC/UL rating ≥ 300 V; else change to a verified part | G1 |
| R-03 | IEC 62368-1 / 60664-1 tables transcribed by hand; IEC 61010-1 values not transcribed | Wrong creepage or clearance would not be caught by DRC | Independent reviewer checks `isolation_analysis.md` against the standards | G2 |
| R-04 | No hardware built; every performance figure is calculated or simulated | Real ripple, regulation, thermal and EMC may differ | Validation plan | G1–G2 |
| R-05 | Guaranteed regulation is −3.9 / +2.0 %, not ±2 % | Target missed at worst case without trim | Production SVR trim (D-9); or change the protection path | G2 |
| R-06 | Ripple ≤ 100 mVp-p is a target; only the module's 200 mVp-p is guaranteed | HF spikes may exceed target | Measure P-1; add ferrite/ceramic if needed | G1 |
| R-07 | Thermal envelope depends on assumptions A1–A5 (efficiency, +10 °C local air, multiplying deratings) | Envelope may be smaller | Measure P-5 in the target enclosure | G2 |
| R-08 | PCB material flammability (V-0) and CTI not specified to the fab yet | Fire enclosure or creepage assumptions may not hold | Specify FR-4 UL 94 V-0, CTI ≥ 175 preferred (group IIIb assumed) | G1 |
| R-09 | Mean Well module EMC was tested on single modules; two modules and harnesses together are untested | Conducted emissions may exceed limits | Pre-compliance E-1/E-2; space for a CM choke in rev 0.2 if needed | G2 |
| R-10 | Most BOM prices are designer estimates (status E) | Cost analysis may be wrong by ± 30 % on the carrier parts | Get quotes; module price (the largest item) was seen in listings | before build |
| R-11 | Some component values (TVS clamp, inductor DCR/Isat, capacitor ESR) come from search results, not datasheets in the folder | Simulation and protection margins may shift | Re-check with real datasheets; re-run `scripts/design_calcs.py` and `scripts/run_simulations.py` | G1 |
| R-12 | TMOV14R footprint body outline is assumed (14 mm disc, 7.5 mm pitch); lead pitch must be confirmed | Part may not fit, or its body may sit closer to other parts than modelled | Check against the TMOV datasheet | G1 |
| R-13 | Simulations use behavioural models: no module SPICE model; the eFuse model omits fast-trip, thermal regulation and auto-retry timing | Fault transients are approximate | Measure F-1 to F-5 | G1 |
| R-14 | Single shared input fuse: a primary short in one module turns off both channels | Channels not fully independent for that fault | Accepted (D-11); a fuse per module is possible in rev 0.2 | — |
| R-15 | eFuse shorted (single fault): channel current limited only by the module OLP (≈ 13–22.5 A, hiccup after 3 s) | Output wiring must be rated for that current | State in installation notes; recommend a 6.3 A fuse or breaker in each output circuit where wiring is < 23 A rated | G2 |
| R-16 | No MOV-degraded or fuse-blown indicator | Degraded surge protection is not visible | Consider an indicator in rev 0.2 | — |
| R-17 | Open-frame modules: primary circuits exposed on the module | Shock and fire hazard without an enclosure | End product must enclose the board; no operator access | G2 |
| R-18 | Module single source (Mean Well) and three single-source carrier parts (TPS26631, CSD19537Q3, XAL1010) | Supply disruption | Alternates in `bom/bom.csv`; second-source layout check | before production |
| R-19 | DRC minimum gaps of 0.20 mm on 2 oz copper on the fine-pitch footprints | Fab yield risk | Confirm the fab's 2 oz capability; 1 oz + wider pours is a fallback | before fab order |
| R-20 | The output connector (Phoenix MKDS 1,5) rating for 5 A continuous at 60 °C is unverified | Terminal heating | Verify derating; MKDS 3 type as alternate | G1 |
| R-21 | Altitude above 2000 m not covered | Clearances too small above 2000 m | Apply IEC 60664-1 altitude factor if required | — |

## Design limitations (by design, not defects)

* Natural convection only: 2 × 120 W continuous within the envelope in `requirements.md`; above it, derate or use a fan.
* No remote sense, no enable input, no power-good output (LEDs only).
* Outputs are not intended to be paralleled for more current (each eFuse blocks reverse current, so a diode-OR of the
  two outputs works for redundancy, but the shared AC input and fuse remain common).
* Installation category OVC II, pollution degree 2, ≤ 2000 m.
* Board must be mounted inside an enclosure; it is not touch-safe.
