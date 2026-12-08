# Fabrication and assembly notes – EPS-24DC carrier rev 0.2 / v2 (engineering prototype)

> Prototype build only. Do not build for sale or field use before the gates in `safety/safety_review.md` are passed.

## Bare board

| Item | Requirement |
|---|---|
| Size | 205.0 × 180.0 mm, outline in `Edge_Cuts` |
| Layers | 2 |
| Material | FR-4, Tg ≥ 150 °C, 1.6 mm. Insulation analysis assumes material group IIIb (CTI ≥ 100); a better CTI is welcome but is not relied on |
| Copper | **2 oz (70 µm) finished, both layers** |
| Minimum track / gap | 0.25 mm / 0.20 mm (fine-pitch pads 0.65 mm pitch: 0.20 mm gaps) – confirm with fab for 2 oz |
| Minimum drill | 0.3 mm (thermal and stitching vias) |
| Thermal vias | 15 vias under each eFuse exposed pad (via-in-pad, **not** filled). Tented on B.Cu is acceptable; solder wicking is limited by the via size. If the fab offers it, plugged-and-capped vias are preferred |
| Routed slots | Two, 2.0 mm wide, x = 150–201 mm, at y = 67 mm (channel 1 / network logic) and y = 117 mm (network logic / channel 2). They are in `Edge_Cuts`: route them, do not drill them |
| NPTH | carrier mounting holes H2–H4 and one hole per module (nylon standoff): see `drill/eps24dc-NPTH.drl` |
| Solder mask | both sides, any colour; mask on the mains strip must be intact (no openings except pads) |
| Silkscreen | top; warning text near the mains strip must be legible |
| Finish | HASL lead-free |
| Electrical test | 100 % netlist test required |
| Stack-up | 2 oz Cu / 1.5 mm FR-4 core / 2 oz Cu (≈ 1.6 mm finished) |

Files: `gerbers/` (RS-274X with job file), `drill/` (Excellon, PTH and NPTH separate, with PDF maps),
`eps24dc_fab_package.zip` (everything above plus this note).

## Assembly

1. **SMT, top side only.** v2 adds two LQFP-48 (0.5 mm pitch) and a TSSOP-10 (0.5 mm): use the same stencil, check for bridges.
    Stencil 0.12 mm. Exposed pads of U1/U2 (HTSSOP-20) and Q1/Q3 (VSON-8) need paste;
   use windowed paste (≈ 60 % coverage) on the eFuse pad because of the open vias.
2. Reflow lead-free profile per the most sensitive part (XAL1010 and the electrolytics are THT/large; the electrolytic
   capacitors C4/C9 are THT and are hand- or wave-soldered after reflow).
3. **THT**: J1, F1 holder, RV1, C1, J2–J4, J6, J5, J7, C4, C9. Check orientation:
   * J1 WAGO: wire entry towards the left board edge; pin 1 = L, 2 = N, 3 = PE, matching the silkscreen L / N / PE.
   * J5/J7: wire entry towards the right board edge (check the footprint courtyard against the part before soldering).
   * C4/C9: polarity (+ marked on silkscreen).
   * D2/D5 TVS: cathode band toward +24 V (pin 1).
4. **Mains side**: trim THT leads on the bottom to ≤ 1.5 mm. Lead stubs on the mains strip reduce clearance to the
   PE track and to the mounting standoffs.
5. **Wash** if a no-clean flux residue is visible on the mains strip (residue counts as pollution).
6. **Modules**: mount PS1/PS2 on M3 × 10 mm **metal** standoffs at the three earth-marked holes (FG) and a **nylon**
   standoff at the fourth hole (the plain NPTH in each module footprint, which has no FG pad; it sits next to the module's primary fuse). Use serrated washers on FG holes.
   Tighten to the module datasheet torque.
7. **Harnesses** (JST VH, SVH-21T-P1.1 contacts, 18 AWG):
   * AC: 2 harnesses VHR-3N ↔ VHR-3N, UL 1015 600 V wire, position 1 = L, position 3 = N (middle position empty,
     as on module CN1 and carrier J2/J3). Twist the pair.
   * DC: 2 harnesses VHR-6N ↔ VHR-6N, wired 1:1. Module CN2 and carrier J4/J6: pins 1–3 = +V, pins 4–6 = −V
     (LOP-300-SPEC). A crossed harness is blocked by Q1/Q3 (TPS2663 reverse-input protection with the external FET,
     down to −60 V, datasheet §8.3.5) and the output stays off, but check polarity with a meter anyway.
   * Keep mains harnesses away from J5/J7 and from the channel strip.
8. Set each module's SVR to 24.2 V ± 0.05 V at no load before connecting the DC harness (D-9).

## Inspection

* Visual: no solder bridges on U1/U2/Q1/Q3 and the 0.5 mm-pitch U302/U304 (LQFP-48), no flux or solder balls on the mains strip, slot clean.
* Before first mains power: insulation resistance check (test S-1 in `testing/validation_plan.md`) and continuity
  of PE to every FG standoff (≤ 0.1 Ω, test S-3).
