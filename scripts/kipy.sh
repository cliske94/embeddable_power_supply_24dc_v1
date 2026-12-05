#!/bin/bash
# run python3 with the KiCad snap's pcbnew bindings
K=/snap/kicad/current/usr
G=/snap/gnome-46-2404/current/usr
export LD_LIBRARY_PATH=$K/lib/x86_64-linux-gnu:$K/lib:$G/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export PYTHONPATH=$K/lib/python3/dist-packages
export KICAD9_FOOTPRINT_DIR=$K/share/kicad/footprints KICAD9_SYMBOL_DIR=$K/share/kicad/symbols KICAD9_3DMODEL_DIR=$K/share/kicad/3dmodels
exec python3 "$@"
