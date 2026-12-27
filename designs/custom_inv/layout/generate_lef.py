"""Generate a LEF abstract directly from this layout's drawing and pin shapes."""
import argparse
from pathlib import Path
import klayout.db as db
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', required=True, type=Path)
root = parser.parse_args().out.resolve()
l=db.Layout();l.read(str(root/'custom_inv.gds')); c=l.top_cell()
assert c.name=='custom_inv'
def region(layer,datatype):
    return db.Region(c.shapes(l.layer(layer,datatype)))
def rect(b):
    return "RECT " + " ".join(f"{x*l.dbu:.3f}" for x in (b.left,b.bottom,b.right,b.top)) + " ;"
lines=['VERSION 5.8 ;','BUSBITCHARS "[]" ;','DIVIDERCHAR "/" ;','MACRO custom_inv','  CLASS BLOCK ;','  ORIGIN 0 0 ;','  SIZE 32 BY 36 ;','  SYMMETRY X Y ;']
pins=[('A','INPUT','SIGNAL','met1',(0.9,5.15,1.5,5.65)),('Y','OUTPUT','SIGNAL','met1',(6.05,5.15,6.65,5.65)),('VDD','INOUT','POWER','met4',(1.0,.4,2.6,35.6)),('VSS','INOUT','GROUND','met4',(7.4,.4,9.0,35.6))]
bylayer={}
for name,direction,use,layer,x in pins:
    b=db.Box(*(round(v/l.dbu) for v in x))
    actual = region(68 if layer == 'met1' else 71, 16)
    if not (db.Region(b)-actual).is_empty():
        raise ValueError(f'LEF pin {name} does not match a GDS pin shape')
    bylayer.setdefault(layer,db.Region()).insert(b)
    lines += [f'  PIN {name}',f'    DIRECTION {direction} ;',f'    USE {use} ;','    PORT',f'      LAYER {layer} ;',f'      {rect(b)}','    END',f'  END {name}']
lines.append('  OBS')
for layer,number in [('li1',67),('met1',68),('met2',69),('met3',70),('met4',71)]:
    r=region(number,20)-bylayer.get(layer,db.Region())
    if r.is_empty():continue
    lines.append(f'    LAYER {layer} ;')
    for poly in r.decompose_trapezoids_to_region().each():
        if not poly.is_box():raise ValueError('Nonrectilinear obstruction not supported')
        lines.append('      '+rect(poly.bbox()))
lines += ['  END','END custom_inv','END LIBRARY']
(root/'custom_inv.lef').write_text('\n'.join(lines)+'\n')
