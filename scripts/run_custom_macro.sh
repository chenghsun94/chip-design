#!/usr/bin/env bash
# Reproduce the small custom-layout inverter example, keeping outputs out of Git.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
design="$root/designs/custom_inv"
if [[ ${1:-} == -h || ${1:-} == --help ]]; then
  echo "Usage: PDK_MODEL_LIB=/path/to/sky130.lib.spice NGSPICE_EXE=/path/to/ngspice ORFS_ROOT=/path/to/ORFS scripts/run_custom_macro.sh [new-work-directory]"
  exit 0
fi
[[ $# -le 1 ]] || { echo "Expected at most one work directory" >&2; exit 2; }
: "${ORFS_ROOT:?Set ORFS_ROOT}" "${PDK_MODEL_LIB:?Set PDK_MODEL_LIB to the pinned Sky130A ngspice model library}"
orfs=$(cd -- "$ORFS_ROOT" && pwd)
py=$(command -v "${PYTHON_EXE:-python3}")
spice=$(command -v "${NGSPICE_EXE:-ngspice}")
model=$(realpath "$PDK_MODEL_LIB")
lock="$root/flows/openroad/custom-layout.lock.json"
"$py" - "$lock" "$model" "$spice" "$root/flows/openroad/toolchain.lock.json" "$orfs" <<'PY'
import hashlib,json,pathlib,subprocess,sys
lock=json.loads(pathlib.Path(sys.argv[1]).read_text())
if hashlib.sha256(pathlib.Path(sys.argv[2]).read_bytes()).hexdigest()!=lock['model_entrypoint_sha256']:
    raise SystemExit('Model library entrypoint differs from pinned reference')
v=subprocess.check_output([sys.argv[3],'--version'],text=True)
if 'ngspice-'+lock['ngspice_version'] not in v: raise SystemExit('ngspice version differs from pinned reference')
flow=json.loads(pathlib.Path(sys.argv[4]).read_text()); orfs=sys.argv[5]
if subprocess.check_output(['git','-C',orfs,'rev-parse','HEAD'],text=True).strip()!=flow['orfs_commit']:
    raise SystemExit('ORFS commit differs from pinned reference')
if subprocess.run(['git','-C',orfs,'diff','--quiet','HEAD','--']).returncode: raise SystemExit('ORFS checkout has modified tracked inputs')
PY
work=${1:-"$root/runs/custom-inv/reference"}
mkdir -p -- "$work"; work=$(cd -- "$work" && pwd)
if [[ -n $(ls -A -- "$work") ]]; then echo "Choose a new, empty custom macro work directory." >&2; exit 1; fi
views="$work/views"; mkdir -p -- "$views"
flow="$orfs/flow"; platform="$flow/platforms/sky130hd"; integration="$work/integration"
"$py" "$design/layout/generate_layout.py" --out "$views"
"$py" "$design/layout/generate_lef.py" --out "$views"
# The original ORFS deck defaults FEOL off for standard-cell flows.
# Enable its existing FEOL group in a separate copy; do not weaken rules.
"$py" - "$platform/drc/sky130hd_drc.py" "$work/sky130hd_full_drc.py" <<'PY'
import pathlib,sys
s=pathlib.Path(sys.argv[1]).read_text()
if s.count('FEOL = False')!=1: raise SystemExit('Unexpected FEOL deck setting')
pathlib.Path(sys.argv[2]).write_text(s.replace('FEOL = False','FEOL = True',1))
PY
"$py" "$flow/util/klayout_drc.py" --deck="$work/sky130hd_full_drc.py" --in-gds="$views/custom_inv.gds" --report-file="$work/standalone_drc.lyrdb" | tee "$work/standalone_drc.log"
"$py" - "$work/standalone_drc.lyrdb" <<'PY'
import klayout.rdb as r,sys
d=r.ReportDatabase('drc'); d.load(sys.argv[1])
if d.num_items()!=0: raise SystemExit(f'Standalone DRC violations: {d.num_items()}')
PY
"$py" "$flow/util/klayout_lvs.py" --deck="$platform/lvs/sky130hd_lvs.py" --in-gds="$views/custom_inv.gds" --cdl-file="$design/schematic/custom_inv.cdl" --top-cell=custom_inv --report-file="$work/standalone_lvs.lvsdb" | tee "$work/standalone_lvs.log"
grep -Fq 'Congratulations! Netlists match.' "$work/standalone_lvs.log"
"$py" "$design/characterization/characterize.py" --ngspice "$spice" --model "$model" --out "$views"
export MACRO_VIEWS_DIR="$views"
for stage in all drc lvs; do
  "$root/scripts/chip" run --design-config "$design/config/orfs.mk" --run-dir "$integration" --input "$design" --input "$views/characterization.json" --to "$stage" | tee "$work/integration-$stage.log"
done
"$root/scripts/chip" report --run-dir "$integration" > "$work/integration-summary.json"
# Preserve and explicitly report the hierarchical LVS result. The ORFS
# deck merges substrate nets at top level; its custom macro hierarchy can
# split VNB and VSS. A separate shape-equivalent, targeted-flat LVS view
# demonstrates connectivity without changing the original GDS or CDL.
result="$integration/results/sky130hd/macro_top/base"
"$py" "$design/layout/flatten_macro_for_lvs.py" --in-gds "$result/6_final.gds" --out-gds "$work/targeted_flat.gds" --top macro_top --macro custom_inv
"$py" "$flow/util/klayout_lvs.py" --deck="$platform/lvs/sky130hd_lvs.py" --in-gds="$work/targeted_flat.gds" --cdl-file="$integration/objects/sky130hd/macro_top/base/6_final_concat.cdl" --top-cell=macro_top --report-file="$work/targeted_flat.lvsdb" | tee "$work/targeted_flat.log"
grep -Fq 'Congratulations! Netlists match.' "$work/targeted_flat.log"
"$py" - "$work/integration-summary.json" <<'PY'
import json,sys
s=json.load(open(sys.argv[1])); v=s['verification']; print('Integration verification:',v)
if not (v['gds_present'] and v['klayout_drc_count']==0 and v['setup_timing']=='pass' and v['hold_timing']=='pass'):
    raise SystemExit('Integration did not meet reference checks.')
print('Standalone DRC/LVS and targeted-flat top LVS passed. Hierarchical LVS status is reported separately; NOT signoff.')
PY
