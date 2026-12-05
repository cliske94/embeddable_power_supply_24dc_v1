# Architecture comparison and selection

Date: 2026-12-04. Prices are USD. "Listing" means a price seen in a distributor listing or search result on this date;
"E" means a designer estimate (not a quote). Module data comes from the manufacturer datasheets in `datasheets/`.

## 1. Load to be supplied

Two independent, galvanically isolated 24 V / 5 A (120 W) outputs, 240 W total, continuous, from 100–220 VAC 60 Hz,
inside an industrial enclosure at up to 50 °C (see `requirements.md`). With 2.5 W of carrier losses per channel,
each output path must deliver **122.5 W continuously**.

## 2. Candidates

| | A: one AC/DC + two isolated DC/DC | **B: two AC/DC modules (selected)** | C1: two LOP-200-24 | C2: two TDK-Lambda CUS200M-24 | C3: two encapsulated AC/DC bricks (Cincon CBM150S240) | C4: two DIN-rail supplies |
|---|---|---|---|---|---|---|
| Example parts | 300 W+ AC/DC (e.g. LOP-300-24 with fan) + 2 × 120 W quarter-brick DC/DC (RECOM RP120Q-series, P-Duke QAE150-24S24W, TDK GQA) | 2 × Mean Well LOP-300-24 | 2 × Mean Well LOP-200-24 | 2 × CUS200M-24 | 2 × CBM150S240 | e.g. Mean Well DIN-rail 24 V 120–150 W |
| Rating used | AC/DC must deliver ≈ 270 W (240 W ÷ DC/DC η) | 180 W convection each (67 % loaded) | 141.6 W convection each (86 % loaded) | 200 W convection each | 150 W each, needs baseplate cooling | 120–150 W each |
| Conversion efficiency (full load) | ≈ 93 % × ≈ 91 % ≈ **85 %** (two isolated stages in series) | **≈ 89 %** incl. carrier at 100 VAC (`power_budget.md`) | ≈ 89 % (same family) | up to 94 % (datasheet) | 92 % (search result) | ≈ 90 % (typical class) |
| Heat in the enclosure at 240 W | ≈ 42 W | **≈ 29 W** | ≈ 29 W | ≈ 25 W | ≈ 25 W + heatsink | ≈ 27 W |
| Module/converter cost for 240 W | AC/DC ≈ $45–60 (E) + DC/DC **$215–$450 each** (listings: Newark RP120Q $215 at 2+, DigiKey P-Duke NZD 285, TDK GQA AUD 452) ⇒ **> $475** | **$84.80** (2 × $42.40 listing; $75 at 20+) | ≈ $70–80 (E) | not obtained (DigiKey/Octopart 403) | not obtained | not obtained; excluded anyway |
| PCB area | 4 × 2 in module + 2 bricks (58 × 37 mm) with heatsinks, plus input filters for the bricks ⇒ similar to B or larger | 2 × (101.6 × 50.8 mm) modules on one carrier, 205 × 126 mm board | same as B (identical outline) | 2 × (127 × 76.2 mm) ⇒ ≈ 1.9 × module area of B | small bricks but need a heatsink/cold plate | not a PCB solution |
| Component count | highest: two power conversion stages, DC/DC input filters, bulk capacitors, heatsinks | low: 2 modules + 55 small parts | as B | as B | as B + heatsinks | lowest, but no carrier |
| Thermal performance | worst: two loss stages; bricks need heatsinks | adequate by convection up to 51–61 °C (input-dependent, see `thermal_analysis.md`) | weaker: reaches derating sooner (≈ 15 % margin at 25 °C vs. ≈ 47 % for B at 115 VAC) | good (200 W convection) | depends on heatsink | good |
| Isolation | AC/DC reinforced + DC/DC functional/basic (typically 1.5 kV); outputs isolated from each other only by the DC/DC barriers | each output has its own certified 2xMOPP mains barrier; outputs are separate modules | as B | as B (ITE/medical certified) | as B (check datasheet) | as B |
| Channel independence | shared AC/DC: a failure of the front end drops both channels | full: separate module, protection and ground per channel | full | full | full | full |
| Reliability | more parts in series; brick lead times | MTBF 2.8 Mh (Telcordia, datasheet), low loading (67 %) | higher loading (86 %) shortens capacitor life | good | good | good |
| Availability | bricks: 20-week lead time seen on one TDK listing | Mean Well, multi-distributor stock | Mean Well | TDK-Lambda | Cincon | multi-source |
| Manufacturing complexity | highest: brick mounting, heatsinks, two filter designs | low: two modules on standoffs, two harnesses each | as B | as B, larger board | baseplate thermal interface | wiring only |
| Verdict | **Rejected**: 5–10× the converter cost of B, lower efficiency, more heat, shared single point of failure | **Selected** | **Cost-down alternate** where ambient stays ≤ 40 °C (needs its own derating check) | **Alternate source** (different outline; needs a new carrier layout) | Rejected: unpriced, needs heatsinking | **Excluded**: the brief asks for a compact embeddable PCB, not a DIN-rail supply |

Excluded without detailed study: a discrete mains flyback (the brief forbids it), single dual-isolated-output supplies
(no certified 2 × 24 V / 5 A open-frame part with independent isolated outputs was found in this search; the search
was limited and a further search may find one), and EPP-200-24 (140 W convection, shown as end-of-life at Bravo Electro).

## 3. Why the economics favour B

At 120 W per channel, an isolated DC/DC converter is a high-power brick with its own isolation barrier, magnetics
and certification. The listings found cost **$215 or more each**, before heatsinks and input filtering, while a
complete certified AC/DC module with the same power costs about **$42**. Architecture A pays for two isolation
barriers per channel (the AC/DC and the DC/DC) and loses about 4 points of efficiency. Splitting the mains into two
certified AC/DC modules gives each channel its own isolated, regulated, protected source for the lowest cost and
the fewest parts. The brief's warning not to assume A is cheapest is borne out: A is the most expensive option.

## 4. Selected architecture (B)

```
            ┌────────── carrier PCB (this design) ───────────────────────────────────────────────┐
 L ──J1─F1──┬─RV1─C1─┬── J2 ═harness═► PS1 LOP-300-24 ═harness═► J4 ─Q1─U1─L1─C4/C5/D2─ J5  OUT1 (+24V / COM1)
 N ──J1─────┴────────┴── J3 ═harness═► PS2 LOP-300-24 ═harness═► J6 ─Q3─U2─L2─C9/C10/D5─ J7 OUT2 (+24V / COM2)
 PE ─J1── H1 (chassis bond) ── FG pads of PS1, PS2 (metal standoffs)
            └──────────────────────────────────────────────────────────────────────────────────────┘
```

* **Mains section** (left strip): WAGO terminal, 6.3 A T fuse in a shock-safe holder, thermally protected MOV and an
  X2 capacitor shared by both modules; separate harnesses to each module's CN1.
* **AC/DC conversion**: two LOP-300-24 open-frame modules, each mounted on its own 10 mm standoffs over a copper-free
  area of the carrier. Three earth-marked holes per module are bonded to PE; the fourth is insulated (nylon).
* **Channel 1 / channel 2** (right strip, separated by a 2 mm routed slot and ≥ 6 mm copper spacing):
  reverse-blocking MOSFET → TI TPS26631 eFuse (6 A limit, 2× pulse, OVP cut-off at 27.65 V, UVLO 19.2 V, thermal
  shutdown, auto-retry) → 2.2 µH / 470 µF output filter → 30 V TVS → screw terminal. LEDs show "output on" and "fault".

### Module EMC data (LOP-300-SPEC 2026-09-02, as tested by Mean Well on the module alone)

| Test | Standard | Level |
|---|---|---|
| Conducted / radiated emission | EN 55032 (CISPR 32) | Class B (Class I installation) |
| Harmonic current | EN 61000-3-2 | Class A |
| ESD | IEC 61000-4-2 | Level 4: 15 kV air, 8 kV contact |
| Radiated susceptibility | IEC 61000-4-3 | Table 9, 9–28 V/m (385 MHz–5.78 GHz), as listed |
| EFT / burst | IEC 61000-4-4 | Level 3, 2 kV |
| Surge | IEC 61000-4-5 | Level 4: 4 kV line–FG, 2 kV line–line |
| Conducted susceptibility | IEC 61000-4-6 | Level 3, 10 V |
| Magnetic field | IEC 61000-4-8 | Level 4, 30 A/m |
| Dips and interruptions | IEC 61000-4-11 | > 95 % dip 0.5 periods, 30 % dip 25 periods, … |

Mean Well tests the module as a component. Two modules on one carrier, the harnesses and the end equipment must be
re-tested (pre-compliance in `testing/validation_plan.md`, E-1 to E-5). For an industrial installation the end product
is normally assessed against IEC 61000-6-2 (immunity) and IEC 61000-6-4 (emission).

### Layout techniques used for EMI and noise immunity

* Mains copper confined to one strip at the board edge, short L/N loops, X2 capacitor at the module feed point.
* Each channel's power path is a short F.Cu pour; B.Cu is a solid COM pour per channel, stitched with vias on a 4 mm grid.
* Output filter (L1/C4/C5) and TVS sit next to the output terminal so that field-wiring transients are clamped before
  they reach the eFuse, and the HF ceramic capacitor C5 is at the terminal.
* No copper crosses between channels or between mains and SELV; the S1/S2 slot also blocks surface leakage.
* Harnesses: twist the L/N pair and each +V/–V bundle; route mains harnesses away from the output terminals.
