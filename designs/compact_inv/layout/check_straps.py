"""Independent same-layer geometry check for the wrapper's body straps.

The pinned LVS deck normalizes VNB/VSS at the top. It does not by itself
prove the physical strap exists. Probe joined met1 components in the
positive and deliberately broken control. This is not a full extractor.
"""
import argparse
import json
from pathlib import Path
import klayout.db as db

def inspect(path):
    layout = db.Layout()
    layout.read(str(path))
    top = layout.top_cell()
    # Recursive shapes include transformed child geometry and parent metal.
    metal = db.Region(top.begin_shapes_rec(layout.layer(68,20))).merged()
    def joined(a,b):
        def probe(pt):
            x,y=(round(v/layout.dbu) for v in pt)
            return db.Region(db.Box(x-1,y-1,x+1,y+1))
        return any((probe(a)-db.Region(poly)).is_empty() and
                   (probe(b)-db.Region(poly)).is_empty() for poly in metal.each())
    return {"substrate_to_ground":joined((.55,.775),(.55,.20)),
            "well_to_power":joined((.55,2.50),(.55,3.25))}

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out",type=Path,required=True)
out=parser.parse_args().out
positive=inspect(out/"compact_inv_wrap.gds")
negative=inspect(out/"compact_inv_wrap_negative.gds")
ok=(positive=={"substrate_to_ground":True,"well_to_power":True} and
    negative=={"substrate_to_ground":False,"well_to_power":True})
(out/"strap-check.json").write_text(json.dumps({"positive":positive,"negative_control":negative,
    "status":"pass" if ok else "fail","method":"recursive merged met1 geometry, not netlist extraction"},indent=2)+"\n")
if not ok: raise SystemExit("Body strap geometry check failed")
