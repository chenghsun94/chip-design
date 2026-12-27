"""Create a separate LVS view with just the custom macro instance flattened.

KLayout copies the instance shapes under their original transform; no
geometry, labels or schematic are edited. The original GDS is preserved.
"""
import argparse
from pathlib import Path
import klayout.db as db
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--in-gds', required=True, type=Path)
p.add_argument('--out-gds', required=True, type=Path)
p.add_argument('--top', required=True)
p.add_argument('--macro', required=True)
a = p.parse_args()
if a.in_gds.resolve() == a.out_gds.resolve():
    raise SystemExit('Output must be a separate file')
layout = db.Layout()
layout.read(str(a.in_gds))
top = layout.cell(a.top)
macro = layout.cell(a.macro)
if top is None or macro is None:
    raise SystemExit('Top or macro cell not found')
count = 0
for inst in list(top.each_inst()):
    if inst.cell.name == a.macro:
        inst.flatten(-1)
        count += 1
if not count:
    raise SystemExit('No macro instances in top to flatten')
if macro.parent_cells() == 0:
    layout.delete_cell(macro.cell_index())
layout.write(str(a.out_gds))
print(f'Preserved top GDS; flattened {count} macro instances in separate LVS view.')
