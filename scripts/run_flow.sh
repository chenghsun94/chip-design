#!/usr/bin/env bash
# Run the pinned ORFS reference flow, preserving independent run directories.
set -euo pipefail
repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
usage() {
  cat <<'USAGE'
Usage: scripts/run_flow.sh [synth|floorplan|place|cts|route|finish|all|drc|lvs]
Required: ORFS_ROOT=/path/to/OpenROAD-flow-scripts
Optional: OPENROAD_EXE, YOSYS_EXE, PYTHON_EXE (default: tools on PATH)
          RUN_DIR (default: <repo>/runs/gcd-sky130hd/baseline)
          NUM_CORES (default: 4)
This runner uses the pinned upstream SKY130HD GCD design and constraints.
Use a new RUN_DIR for independent experiments; existing directories resume.
USAGE
}
if [[ ${1:-} == --help || ${1:-} == -h ]]; then usage; exit 0; fi
if [[ $# -gt 1 ]]; then usage >&2; exit 2; fi
stage=${1:-all}
case "$stage" in synth|floorplan|place|cts|route|finish|all|drc|lvs) ;; *) usage >&2; exit 2;; esac
: "${ORFS_ROOT:?Set ORFS_ROOT to the pinned ORFS checkout (see docs/setup.md)}"
ORFS_ROOT=$(cd -- "$ORFS_ROOT" && pwd)
export OPENROAD_EXE=${OPENROAD_EXE:-openroad} YOSYS_EXE=${YOSYS_EXE:-yosys} PYTHON_EXE=${PYTHON_EXE:-python3}
export OPENROAD_EXE=$(command -v "$OPENROAD_EXE") YOSYS_EXE=$(command -v "$YOSYS_EXE") PYTHON_EXE=$(command -v "$PYTHON_EXE")
# Resolve executables before changing directories; preserve the symlink path for virtualenv Python.
for name in OPENROAD_EXE YOSYS_EXE PYTHON_EXE; do
  if [[ ! ${!name} = /* || ! -x ${!name} ]]; then echo "$name must resolve to an executable with an absolute path" >&2; exit 1; fi
done
lock="$repo_root/flows/openroad/toolchain.lock.json"
"$PYTHON_EXE" - "$lock" "$ORFS_ROOT" <<'PY'
import hashlib, json, pathlib, subprocess, sys
from importlib.metadata import version
lock=json.loads(pathlib.Path(sys.argv[1]).read_text()); root=pathlib.Path(sys.argv[2])
import os
checks=[('ORFS commit',subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),lock['orfs_commit']),('OpenROAD',subprocess.check_output([os.environ['OPENROAD_EXE'],'-version'],text=True).strip(),lock['openroad_version']),('Yosys',subprocess.check_output([os.environ['YOSYS_EXE'],'-V'],text=True),lock['yosys_version'].split()[0]),('KLayout Python',version('klayout'),lock['klayout_python_version'])]
for name,actual,expected in checks:
    ok=(actual.strip()==expected if name!='Yosys' else len(actual.split())>=2 and actual.split()[1]==expected and lock['yosys_version'].split()[1].strip('()') in actual)
    if not ok: raise SystemExit(f'{name} differs from pinned reference: {actual.strip()} (expected {expected})')
paths={'constraint.sdc':'flow/designs/sky130hd/gcd/constraint.sdc','config.mk':'flow/designs/sky130hd/gcd/config.mk','gcd.v':'flow/designs/src/gcd/gcd.v','sky130_fd_sc_hd__tt_025C_1v80.lib':'flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib'}
for name,relative in paths.items():
    if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=lock['reference_input_sha256'][name]:
        raise SystemExit(f'Pinned reference input has changed: {relative}')
PY
run_dir=${RUN_DIR:-"$repo_root/runs/gcd-sky130hd/baseline"}
mkdir -p -- "$run_dir"
run_dir=$(cd -- "$run_dir" && pwd)
cores=${NUM_CORES:-4}
[[ "$cores" =~ ^[1-9][0-9]*$ ]] || { echo 'NUM_CORES must be positive' >&2; exit 2; }
# Keep a manifest that refuses to mix different ORFS/tool inputs within an existing run.
"$PYTHON_EXE" - "$lock" "$run_dir" "$cores" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[2])/'run-manifest.json'; m=json.loads(pathlib.Path(sys.argv[1]).read_text()); m['num_cores']=int(sys.argv[3])
if p.exists() and json.loads(p.read_text())!=m: raise SystemExit('Run manifest differs; choose a new RUN_DIR.')
p.write_text(json.dumps(m,indent=2)+'\n')
PY
cd "$ORFS_ROOT/flow"
exec make DESIGN_CONFIG=./designs/sky130hd/gcd/config.mk WORK_HOME="$run_dir" NUM_CORES="$cores" "$stage"
