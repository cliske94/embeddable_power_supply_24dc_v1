#!/bin/bash
# Manufacturing and documentation exports from the generated KiCad design. Run after scripts/build.sh.
set -e
cd "$(dirname "$0")/.."
CLI=kicad.kicad-cli
B=hardware/eps24dc.kicad_pcb
S=hardware/eps24dc.kicad_sch
q() { "$@" 2>&1 | grep -v -i debug | tail -1; }
rm -rf manufacturing/gerbers/* manufacturing/drill/* manufacturing/assembly/*
q $CLI pcb export gerbers -o manufacturing/gerbers/ --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,B.Paste,Edge.Cuts $B
q $CLI pcb export drill -o manufacturing/drill/ --format excellon --excellon-separate-th --excellon-units mm --generate-map --map-format pdf $B
q $CLI pcb export pos -o manufacturing/assembly/eps24dc-top-pos.csv --side front --format csv --units mm $B
q $CLI pcb export pdf -o manufacturing/assembly/eps24dc_assembly_top.pdf --mode-single --layers F.Fab,Edge.Cuts --sketch-pads-on-fab-layers --include-border-title $B
q $CLI sch export pdf -o hardware/schematic/eps24dc_schematic.pdf $S
q $CLI pcb export pdf -o hardware/pcb/eps24dc_pcb_layers.pdf --mode-multipage --layers F.Cu,B.Cu,F.SilkS,F.Mask,Edge.Cuts --common-layers Edge.Cuts --include-border-title $B
q $CLI pcb export pdf -o hardware/pcb/eps24dc_pcb_composite.pdf --mode-single --layers F.Cu,B.Cu,F.SilkS,Edge.Cuts --include-border-title $B
mkdir -p hardware/pcb/renders
q $CLI pcb render --side top -w 2400 -h 1500 --quality high -o hardware/pcb/renders/eps24dc_top.png $B
q $CLI pcb render --side bottom -w 2400 -h 1500 --quality high -o hardware/pcb/renders/eps24dc_bottom.png $B
q $CLI pcb render --rotate 320,0,25 --perspective -w 2400 -h 1500 --quality high -o hardware/pcb/renders/eps24dc_iso.png $B
q $CLI sch export bom -o bom/bom_kicad_export.csv --fields 'Reference,Value,Footprint,Manufacturer,MPN,Description,${QUANTITY}' \
   --labels 'Refs,Value,Footprint,Manufacturer,MPN,Description,Qty' --group-by 'Value,Footprint,MPN' $S
(cd manufacturing && rm -f eps24dc_fab_package.zip && zip -qr eps24dc_fab_package.zip gerbers drill fabrication_notes.md 2>/dev/null || true)
ls manufacturing/gerbers manufacturing/drill manufacturing/assembly hardware/pcb hardware/pcb/renders
