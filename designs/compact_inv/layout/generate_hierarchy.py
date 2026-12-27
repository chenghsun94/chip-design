"""Generate a one-instance physical wrapper; tie each bulk at parent level."""
import argparse
from pathlib import Path
import klayout.db as db

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", required=True, type=Path)
parser.add_argument("--omit-substrate-strap", action="store_true", help="Negative-control GDS only")
args = parser.parse_args()
out = args.out
layout = db.Layout()
layout.read(str(out / "compact_inv.gds"))
child = layout.cell("compact_inv")
parent = layout.create_cell("compact_inv_wrap")
parent.insert(db.CellInstArray(child.cell_index(), db.Trans()))
met1 = layout.layer(68, 20)
text = layout.layer(68, 5)

def box(x1, y1, x2, y2):
    parent.shapes(met1).insert(db.Box(*(round(v/layout.dbu) for v in (x1,y1,x2,y2))))

def label(name, x, y):
    parent.shapes(text).insert(db.Text(name, round(x/layout.dbu), round(y/layout.dbu)))

# Real parent-level metal connects the explicit child body contacts.
if not args.omit_substrate_strap:
    box(.32, .20, .78, .775)
box(.32, 2.50, .78, 3.25)
for name, x, y in (("VSS", .55, .20), ("VDD", .55, 3.25),
                    ("A", 2.2, 1.55), ("Y", 2.85, 1.55)):
    # Top-level patch provides a labeled overlap with the child terminal.
    box(x-.10, y-.10, x+.10, y+.10)
    label(name,x,y)
filename = "compact_inv_wrap_negative.gds" if args.omit_substrate_strap else "compact_inv_wrap.gds"
layout.write(str(out/filename))
