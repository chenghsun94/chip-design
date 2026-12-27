#!/usr/bin/env bash
# Reproduce compact inverter layout, verification and typical timing model.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
design="$root/designs/compact_inv"
if [[ ${1:-} == -h || ${1:-} == --help ]]; then
  echo "Usage: ORFS_ROOT=/path/to/ORFS PDK_MODEL_LIB=/path/to/sky130.lib.spice NGSPICE_EXE=/path/to/ngspice OPENROAD_EXE=/path/to/openroad scripts/run_compact_inv.sh [new-work-directory]"
  exit 0
fi
[[ $# -le 1 ]] || exit 2
: "${ORFS_ROOT:?Set ORFS_ROOT}" "${PDK_MODEL_LIB:?Set PDK_MODEL_LIB}"
orfs=$(realpath "$ORFS_ROOT"); model=$(realpath "$PDK_MODEL_LIB")
py=$(command -v "${PYTHON_EXE:-python3}")
spice=$(command -v "${NGSPICE_EXE:-ngspice}")
openroad=$(command -v "${OPENROAD_EXE:-openroad}")
"$py" - "$root/flows/openroad" "$orfs" "$model" "$spice" "$openroad" <<'PY'
import hashlib,json,pathlib,subprocess,sys
import klayout.db
locks=pathlib.Path(sys.argv[1])
flow=json.loads((locks/'toolchain.lock.json').read_text())
macro=json.loads((locks/'custom-layout.lock.json').read_text())
orfs,model,spice,openroad=sys.argv[2:]
def require(ok,msg):
    if not ok: raise SystemExit(msg)
require(subprocess.check_output(['git','-C',orfs,'rev-parse','HEAD'],text=True).strip()==flow['orfs_commit'],'Wrong ORFS revision')
require(subprocess.run(['git','-C',orfs,'diff','--quiet','HEAD','--']).returncode==0,'Modified ORFS checkout')
require(klayout.db.__version__==flow['klayout_python_version'],'Wrong KLayout version')
require(hashlib.sha256(pathlib.Path(model).read_bytes()).hexdigest()==macro['model_entrypoint_sha256'],'Wrong model entrypoint')
require('ngspice-'+macro['ngspice_version'] in subprocess.check_output([spice,'--version'],text=True),'Wrong ngspice version')
require(flow['openroad_version'] in subprocess.check_output([openroad,'-version'],text=True),'Wrong OpenROAD version')
PY
work=${1:-"$root/runs/compact-inv/reference"}
mkdir -p "$work"; work=$(realpath "$work")
[[ -z $(ls -A "$work") ]] || { echo "Choose a new, empty work directory" >&2; exit 1; }
views="$work/views"; mkdir -p "$views"
flow="$orfs/flow"; platform="$flow/platforms/sky130hd"
"$py" "$design/layout/generate_layout.py" --out "$views"
"$py" "$design/layout/generate_lef.py" --out "$views"
"$py" "$design/layout/generate_hierarchy.py" --out "$views"
"$py" "$design/layout/generate_hierarchy.py" --out "$views" --omit-substrate-strap
"$py" "$design/layout/check_straps.py" --out "$views"
cat "$design/schematic/compact_inv.cdl" "$design/schematic/compact_inv_wrap.cdl" > "$views/compact_inv_wrap.cdl"
"$py" - "$platform/drc/sky130hd_drc.py" "$work/full_drc.py" <<'PY'
import pathlib,sys
s=pathlib.Path(sys.argv[1]).read_text()
if s.count('FEOL = False')!=1: raise SystemExit('Unexpected FEOL deck setting')
pathlib.Path(sys.argv[2]).write_text(s.replace('FEOL = False','FEOL = True',1))
PY
for cell in compact_inv compact_inv_wrap; do
  cdl="$design/schematic/compact_inv.cdl"
  [[ $cell == compact_inv ]] || cdl="$views/compact_inv_wrap.cdl"
  "$py" "$flow/util/klayout_drc.py" --deck="$work/full_drc.py" --in-gds="$views/$cell.gds" --report-file="$work/$cell.drc.lyrdb" > "$work/$cell.drc.log" 2>&1
  "$py" "$flow/util/klayout_lvs.py" --deck="$platform/lvs/sky130hd_lvs.py" --in-gds="$views/$cell.gds" --cdl-file="$cdl" --top-cell="$cell" --report-file="$work/$cell.lvs.lvsdb" > "$work/$cell.lvs.log" 2>&1
done
# Negative control is intentionally broken; log deck behavior separately.
"$py" "$flow/util/klayout_lvs.py" --deck="$platform/lvs/sky130hd_lvs.py" --in-gds="$views/compact_inv_wrap_negative.gds" --cdl-file="$views/compact_inv_wrap.cdl" --top-cell=compact_inv_wrap --report-file="$work/negative.lvs.lvsdb" > "$work/negative.lvs.log" 2>&1
"$py" "$root/designs/custom_inv/characterization/characterize.py" --ngspice "$spice" --model "$model" --spec "$design/characterization.json" --out "$views"
COMPACT_TECH_LEF="$platform/lef/sky130_fd_sc_hd.tlef" COMPACT_VIEWS="$views" COMPACT_FIXTURE="$design/rtl/sta_fixture.v" \
    "$openroad" -exit "$design/rtl/sta_fixture.tcl" > "$work/sta.log" 2>&1
"$py" - "$work" "$design" <<'PY'
import json, pathlib, sys
import klayout.db as db
import klayout.rdb as rdb
p,design=map(pathlib.Path,sys.argv[1:])
checks = {}
for cell in ('compact_inv','compact_inv_wrap'):
    r=rdb.ReportDatabase('drc'); r.load(str(p/f'{cell}.drc.lyrdb'))
    l=db.LayoutVsSchematic(); l.read(str(p/f'{cell}.lvs.lvsdb'))
    pairs=list(l.xref().each_circuit_pair())
    expected={'compact_inv'} if cell=='compact_inv' else {'compact_inv','compact_inv_wrap'}
    names={x.first().name for x in pairs if x.first() is not None}
    ok=(names==expected and all(x.first() and x.second() and str(x.status())=='Match' for x in pairs)
        and 'Congratulations! Netlists match.' in (p/f'{cell}.lvs.log').read_text())
    checks[cell]={'drc_count':r.num_items(),'lvs':'pass' if ok else 'fail',
                  'matched_layout_circuits': sorted(names),
                  'drc_log':f'{cell}.drc.log','lvs_log':f'{cell}.lvs.log'}
sta=(p/'sta.log').read_text()
spec=json.loads((design/'characterization.json').read_text())
layout=db.Layout();layout.read(str(p/'views/compact_inv.gds'))
box=db.Region(layout.top_cell().shapes(layout.layer(235,4))).bbox()
area=box.width()*box.height()*layout.dbu**2
assert abs(area-spec['area_um2']) < 1e-6,'Characterization area does not match layout'
sta_ok='u0/Y (compact_inv)' in sta and 'data arrival time' in sta and '[ERROR' not in sta
negative=(p/'negative.lvs.log').read_text()
negative_lvs='pass' if 'Congratulations! Netlists match.' in negative else 'fail' if "Netlists don't match" in negative else 'unknown'
strap_check=json.loads((p/'views/strap-check.json').read_text())
summary={'schema_version':1,'body_strap_geometry':strap_check,'broken_strap_lvs':negative_lvs,
         'broken_strap_lvs_log':'negative.lvs.log','footprint_um2':round(area,6),'width_um':box.width()*layout.dbu,
         'height_um':box.height()*layout.dbu,'verification':checks,'sta_fixture':'pass' if sta_ok else 'fail',
         'sta_log':'sta.log','characterization':'views/characterization.json','signoff_ready':False,
         'limitations':['Wrapper is hand-routed, not full RTL P&R','Schematic-only TT timing; no PEX or full power model','Available open DRC/LVS decks are not foundry signoff']}
(p/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
if not all(r['drc_count']==0 and r['lvs']=='pass' for r in checks.values()) or not sta_ok or strap_check['status']!='pass' or negative_lvs=='unknown':
    raise SystemExit('Compact inverter checks failed')
PY
