#!/usr/bin/env python3
"""Project footprints (hardware/footprints/eps24.pretty).

MeanWell_LOP-300_Mount: carrier-board footprint for one Mean Well LOP-300 (same outline as LOP-200).
  Source: LOP-300-SPEC 2026-09-02, "Mechanical Specification": 101.6 x 50.8 mm, 4 x dia 3.3 mm holes on a
  95.25 x 44.45 mm pattern, 3.175 mm from the edges. Holes marked with the earth symbol (top-left, top-right,
  bottom-right) must be bonded to safety earth for Class I use. The bottom-left hole has no earth mark and sits
  next to the primary fuse FS1, so it is a non-plated hole here and must use an insulating (nylon) standoff.
  Recommended standoff: M3 copper pillar, dia <= 6 mm (datasheet note 3).
  Origin = module top-left corner as drawn in the datasheet (CN1 on the left, CN2 on the right).

TMOV14R_P7.5mm: Littelfuse TMOV14R radial, 2 leads on 7.5 mm pitch. Body courtyard 21 x 9 mm is a CONSERVATIVE
  ASSUMPTION: verify against the Littelfuse TMOV dimension drawing before release (design_risks R-12).
"""
import os, uuid
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'hardware', 'footprints', 'eps24.pretty'); os.makedirs(OUT, exist_ok=True)
U = lambda: str(uuid.uuid4())

def prop(k, v, x, y, layer, hide=False, size=1.0):
    return (f'\t(property "{k}" "{v}"\n\t\t(at {x} {y} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{U()}")\n'
            f'\t\t(effects (font (size {size} {size}) (thickness 0.15)){" (hide yes)" if hide else ""})\n\t)\n')
def line(x1, y1, x2, y2, layer, w=0.12):
    return f'\t(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{U()}"))\n'
def rect(x1, y1, x2, y2, layer, w=0.12):
    return f'\t(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{U()}"))\n'
def circle(x, y, r, layer, w=0.12):
    return f'\t(fp_circle (center {x} {y}) (end {x + r} {y}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{U()}"))\n'
def text(t, x, y, layer, size=1.0):
    return f'\t(fp_text user "{t}" (at {x} {y} 0) (layer "{layer}") (uuid "{U()}") (effects (font (size {size} {size}) (thickness 0.15))))\n'
def head(name, descr, tags, th=True):
    return (f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "eps24_gen")\n\t(generator_version "9.0")\n\t(layer "F.Cu")\n'
            f'\t(descr "{descr}")\n\t(tags "{tags}")\n')

# ---------------------------------------------------------------- LOP-300 mount
L, W, E = 101.6, 50.8, 3.175
s = head('MeanWell_LOP-300_Mount', 'Mean Well LOP-200/LOP-300 4x2 in open frame on M3 standoffs; FG pads bonded to PE; '
         'bottom-left hole insulated (nylon). LOP-300-SPEC 2026-09-02', 'Mean Well LOP-300 open frame mounting')
s += prop('Reference', 'REF**', L / 2, -2, 'F.SilkS') + prop('Value', 'LOP-300-24', L / 2, W / 2, 'F.Fab')
s += prop('Footprint', '', 0, 0, 'F.Fab', True) + prop('Datasheet', 'https://www.meanwell.com/Upload/PDF/LOP-300/LOP-300-SPEC.PDF', 0, 0, 'F.Fab', True)
s += prop('Description', 'Mean Well LOP-300 mounting', 0, 0, 'F.Fab', True)
s += '\t(attr through_hole)\n'
s += rect(0, 0, L, W, 'F.Fab', 0.1) + rect(-0.5, -0.5, L + 0.5, W + 0.5, 'F.CrtYd', 0.05)
# silk outline drawn with gaps around the four corner holes / FG pads (pads are 7 mm)
for a, b in [((8, -0.15), (L - 8, -0.15)), ((8, W + 0.15), (L - 8, W + 0.15)), ((-0.15, 8), (-0.15, W - 8)), ((L + 0.15, 8), (L + 0.15, W - 8))]:
    s += line(a[0], a[1], b[0], b[1], 'F.SilkS')
s += text('MODULE ABOVE ON 10 mm STANDOFFS - NO COMPONENTS', L / 2, W / 2 - 4, 'F.SilkS', 1.5)
s += text('PRIMARY SIDE', 22, 12, 'F.SilkS', 1.2) + text('SECONDARY (24 V)', 80, 12, 'F.SilkS', 1.2)
s += text('CN1 (AC)', 9, 31, 'F.SilkS', 1.0) + text('CN2 (DC)', 91, 26, 'F.SilkS', 1.0)
s += text('NYLON', E + 6.5, W - E, 'F.SilkS', 1.0)
s += text('${REFERENCE}', L / 2, W / 2 + 3, 'F.Fab', 1.5)
for num, (x, y) in [('FG1', (E, E)), ('FG2', (L - E, E)), ('FG3', (L - E, W - E))]:
    s += (f'\t(pad "{num}" thru_hole circle (at {x} {y}) (size 7 7) (drill 3.3) (layers "*.Cu" "*.Mask") '
          f'(remove_unused_layers no) (uuid "{U()}"))\n')
s += f'\t(pad "" np_thru_hole circle (at {E} {W - E}) (size 3.3 3.3) (drill 3.3) (layers "*.Cu" "*.Mask") (uuid "{U()}"))\n'
s += circle(E, W - E, 3.5, 'F.SilkS') + circle(E, W - E, 4.0, 'F.CrtYd', 0.05)
s += '\t(embedded_fonts no)\n)\n'
open(os.path.join(OUT, 'MeanWell_LOP-300_Mount.kicad_mod'), 'w').write(s)

# ---------------------------------------------------------------- TMOV14R
s = head('TMOV14R_P7.5mm', 'Littelfuse TMOV14R thermally protected varistor, 2 leads, 7.5 mm pitch. Body outline is a conservative '
         'assumption (21 x 9 mm); verify against Littelfuse drawing', 'varistor MOV TMOV')
s += prop('Reference', 'REF**', 3.75, -5.5, 'F.SilkS') + prop('Value', 'TMOV14RP275E', 3.75, 5.5, 'F.Fab')
s += prop('Footprint', '', 0, 0, 'F.Fab', True) + prop('Datasheet', 'https://www.littelfuse.com/products/varistors/thermally-protected-varistors', 0, 0, 'F.Fab', True)
s += prop('Description', 'TMOV14R 7.5 mm', 0, 0, 'F.Fab', True)
s += '\t(attr through_hole)\n'
s += rect(-6.75, -4.5, 14.25, 4.5, 'F.Fab', 0.1) + rect(-6.87, -4.62, 14.37, 4.62, 'F.SilkS') + rect(-7.25, -5.0, 14.75, 5.0, 'F.CrtYd', 0.05)
s += text('${REFERENCE}', 3.75, 0, 'F.Fab', 1.0)
for num, x in (('1', 0), ('2', 7.5)):
    s += f'\t(pad "{num}" thru_hole circle (at {x} 0) (size 2.2 2.2) (drill 1.1) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{U()}"))\n'
s += '\t(embedded_fonts no)\n)\n'
open(os.path.join(OUT, 'TMOV14R_P7.5mm.kicad_mod'), 'w').write(s)
print('footprints written to', OUT)

# ---------------------------------------------------------------- corrected copies of two KiCad library footprints
# The KiCad library places 0.65 mm-pitch pins at rounded positions (e.g. 0.33 / 0.97), which leaves 0.14-0.19 mm
# between some pads of different nets. With 2 oz outer copper the fab minimum spacing is typically 0.2 mm, so the
# project uses copies with exact-pitch positions (TI drawings) and, for the MOSFET gate pin, a 0.40 mm pad height.
import re as _re
KLIB = '/snap/kicad/current/usr/share/kicad/footprints/'
def derive(src_lib, src, dst, descr_add, pad_fix):
    t = open(KLIB + src_lib + '.pretty/' + src + '.kicad_mod').read()
    t = t.replace('(footprint "%s"' % src, '(footprint "%s"' % dst, 1)
    t = _re.sub(r'\(descr "([^"]*)"', lambda m: '(descr "%s %s"' % (m.group(1), descr_add), t, 1)
    def fix(m):
        num, body = m.group(1), m.group(0)
        if num in pad_fix:
            x, y, h = pad_fix[num]
            body = _re.sub(r'\(at [-\d.]+ [-\d.]+\)', '(at %g %g)' % (x, y), body, 1)
            if h is not None:
                body = _re.sub(r'\(size ([-\d.]+) [-\d.]+\)', lambda s: '(size %s %g)' % (s.group(1), h), body, 1)
        return body
    t = _re.sub(r'\t\(pad "([^"]*)".*?\n\t\)', fix, t, flags=_re.S)
    open(os.path.join(OUT, dst + '.kicad_mod'), 'w').write(t)
P = 0.65
derive('Package_SO', 'HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm', 'TI_PWP0020A_HTSSOP-20-1EP_ExactPitch',
       '(project copy: pins on exact 0.65 mm pitch per TI PWP0020A; EP pad 21 unchanged; add thermal vias on the board)',
       {**{str(k): (-2.95, round(-2.925 + P * (k - 1), 3), None) for k in range(1, 11)},
        **{str(k): (2.95, round(2.925 - P * (k - 11), 3), None) for k in range(11, 21)}})
# XP Power ITQ (SIP, -H option has no pin 5): the library pads are 1.85 mm, leaving 5.77 mm between pin 3 (channel side)
# and pin 6 (logic side). Pins are 0.5 mm, drill 0.85 mm, so 1.5 mm pads (0.325 mm annular ring) give 6.12 mm, which meets
# the 6.0 mm channel-to-logic floor (calculations/isolation_analysis.md, S_LOG).
t = open(KLIB + 'Converter_DCDC.pretty/Converter_DCDC_XP_POWER-ITQxxxxS-H_THT.kicad_mod').read()
t = t.replace('(footprint "Converter_DCDC_XP_POWER-ITQxxxxS-H_THT"', '(footprint "XP_ITQ_SIP7_Pad1.5"', 1)
t = _re.sub(r'\(descr "([^"]*)"', lambda m: '(descr "%s (project copy: pads 1.85 -> 1.5 mm for 6.1 mm input-output copper gap)"' % m.group(1), t, 1)
t, k = _re.subn(r'\(size 1\.85 1\.85\)', '(size 1.5 1.5)', t)
assert k == 6, k
# silkscreen that would cross the isolation slot (local y 7.4-10.4 between pins 3 and 6) or sit on the long left side
# (it collides with C4 / C9 on the carrier) is left out; the body outline stays on F.Fab
def strip_silk(t, drop):
    def f(m):
        b = m.group(0)
        if '"F.SilkS"' not in b: return b
        xy = [(float(x), float(y)) for x, y in _re.findall(r'\((?:start|end|xy|mid|center) ([-\d.]+) ([-\d.]+)\)', b)]
        return '' if xy and drop(xy) else b
    return _re.sub(r'\t\(fp_(?:line|rect|poly|arc|circle)\b.*?\n\t\)\n', f, t, flags=_re.S)
t = strip_silk(t, lambda xy: (min(y for _, y in xy) < 10.4 and max(y for _, y in xy) > 7.4) or max(x for x, _ in xy) < -6.0)
open(os.path.join(OUT, 'XP_ITQ_SIP7_Pad1.5.kicad_mod'), 'w').write(t)
derive('Package_SON', 'VSON-8_3.3x3.3mm_P0.65mm_NexFET', 'TI_CSD19537Q3_VSON-8_Gate0.4',
       '(project copy: pins 1-4 on exact 0.65 mm pitch per TI SLPS549B 7.2; gate pad 4 height reduced 0.50 -> 0.40 mm for 0.2 mm spacing to pin 3)',
       {'1': (-1.44, -0.975, None), '2': (-1.44, -0.325, None), '3': (-1.44, 0.325, None), '4': (-1.44, 0.975, 0.40)})
# ISO1644 in SOIC-16W straddles the slot that runs between its pin rows: drop the silk lines crossing local x = 0
t = open(KLIB + 'Package_SO.pretty/SOIC-16W_7.5x10.3mm_P1.27mm.kicad_mod').read()
t = t.replace('(footprint "SOIC-16W_7.5x10.3mm_P1.27mm"', '(footprint "SOIC-16W_7.5x10.3mm_P1.27mm_SlotSilk"', 1)
t = _re.sub(r'\(descr "([^"]*)"', lambda m: '(descr "%s (project copy: no silkscreen across the isolation slot under the body)"' % m.group(1), t, 1)
t = strip_silk(t, lambda xy: min(x for x, _ in xy) < 1.4 and max(x for x, _ in xy) > -1.4)
open(os.path.join(OUT, 'SOIC-16W_7.5x10.3mm_P1.27mm_SlotSilk.kicad_mod'), 'w').write(t)
print('derived footprints written')
