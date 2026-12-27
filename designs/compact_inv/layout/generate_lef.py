"""Produce a BLOCK abstract from the compact cell's labeled GDS pins."""
import argparse
from pathlib import Path
import klayout.db as db

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", required=True, type=Path)
out = parser.parse_args().out
layout = db.Layout()
layout.read(str(out / "compact_inv.gds"))
cell = layout.top_cell()
assert cell.name == "compact_inv"

def region(layer, datatype):
    return db.Region(cell.shapes(layout.layer(layer, datatype)))

def rect(box):
    return "RECT " + " ".join(f"{v*layout.dbu:.3f}" for v in
        (box.left,box.bottom,box.right,box.top)) + " ;"

boundary = region(235,4).bbox()
assert boundary.left == boundary.bottom == 0
lines = ['VERSION 5.8 ;','BUSBITCHARS "[]" ;','DIVIDERCHAR "/" ;',
         'MACRO compact_inv','  CLASS BLOCK ;','  ORIGIN 0 0 ;',
         f'  SIZE {boundary.width()*layout.dbu:.3f} BY {boundary.height()*layout.dbu:.3f} ;',
         '  SYMMETRY X Y ;']
pins = {"A":("INPUT","SIGNAL"), "Y":("OUTPUT","SIGNAL"),
        "VGND":("INOUT","GROUND"), "VPWR":("INOUT","POWER"),
        "VNB":("INOUT","GROUND"), "VPB":("INOUT","POWER")}
labels = {s.text.string:s.text.trans.disp for s in cell.shapes(layout.layer(68,5)).each() if s.is_text()}
assert set(labels) == set(pins)
pin_region = region(68,16)
drawing = region(68,20)
for name,(direction,use) in pins.items():
    matches = [p.bbox() for p in pin_region.each() if p.bbox().contains(db.Point(labels[name].x, labels[name].y))]
    if len(matches)!=1 or not (db.Region(matches[0])-drawing).is_empty():
        raise ValueError(f"Invalid pin geometry for {name}")
    lines.extend([f"  PIN {name}",f"    DIRECTION {direction} ;",f"    USE {use} ;",
        "    PORT","      LAYER met1 ;","      "+rect(matches[0]),"    END",f"  END {name}"])
lines.append("  OBS")
for layer,r in (("li1",region(67,20)),("met1",drawing-pin_region)):
    if r.is_empty(): continue
    lines.append(f"    LAYER {layer} ;")
    for p in r.decompose_trapezoids_to_region().each():
        if not p.is_box(): raise ValueError("Unsupported nonrectilinear obstruction")
        lines.append("      "+rect(p.bbox()))
lines.extend(["  END","END compact_inv","END LIBRARY"])
(out/"compact_inv.lef").write_text("\n".join(lines)+"\n")
