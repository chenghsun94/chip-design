#!/usr/bin/env python3
"""Design-independent entry point for the pinned OpenROAD Flow Scripts toolchain."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from report_metrics import collect, resolve_identity
import backend_registry

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "flows/openroad/toolchain.lock.json"
STAGES = ("synth", "floorplan", "place", "cts", "route", "finish", "all", "drc", "lvs", "abstract")
IDENTITY = ("PLATFORM", "DESIGN_NAME", "DESIGN_NICKNAME", "FLOW_VARIANT")
FILES = ("VERILOG_FILES", "SDC_FILE", "LIB_FILES", "TECH_LEF", "SC_LEF",
         "ADDITIONAL_LEFS", "ADDITIONAL_LIBS", "GDS_FILES", "ADDITIONAL_GDS",
         "ADDITIONAL_GDSOAS", "ADDITIONAL_CDLS", "CDL_FILE",
         "MACRO_PLACEMENT_TCL", "MACRO_PLACEMENT", "SYNTH_SCRIPT", "SYNTH_NETLIST_FILES",
         "FLOORPLAN_DEF", "PDN_TCL", "TAPCELL_TCL", "MAKEFILE_LIST")
SETTINGS = ("VERILOG_DEFINES", "SYNTH_ARGS", "CORE_UTILIZATION", "DIE_AREA",
            "CORE_AREA", "PLACE_DENSITY", "OPENROAD_HIERARCHICAL", "BLOCKS", "ABSTRACT_SOURCE")
DIRS = ("VERILOG_INCLUDE_DIRS",)
VARIABLES = IDENTITY + FILES + SETTINGS + DIRS


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def component(value, label):
    if not re.fullmatch(r"[A-Za-z0-9_.+-]+", value or "") or value in (".", ".."):
        raise ValueError(f"{label} must be a simple directory name: {value!r}")
    return value


def command_output(args, cwd=None, env=None):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True).strip()


def environment(lock):
    if not os.getenv("ORFS_ROOT"):
        raise ValueError("Set ORFS_ROOT to the pinned ORFS checkout (docs/setup.md).")
    orfs = Path(os.environ["ORFS_ROOT"]).expanduser().resolve()
    env = os.environ.copy()
    for var, default in (("OPENROAD_EXE", "openroad"), ("YOSYS_EXE", "yosys"),
                         ("PYTHON_EXE", "python3")):
        exe = shutil.which(env.get(var, default))
        if not exe:
            raise ValueError(f"{var}: executable not found")
        # Do not resolve Python's symlink: that would lose the virtualenv.
        env[var] = os.path.abspath(exe)
    versions = {
        "orfs_commit": command_output(["git", "-C", str(orfs), "rev-parse", "HEAD"]),
        "openroad_version": command_output([env["OPENROAD_EXE"], "-version"]),
        "yosys_full_version": command_output([env["YOSYS_EXE"], "-V"]),
        "klayout_python_version": command_output([env["PYTHON_EXE"], "-c",
            "from importlib.metadata import version; print(version('klayout'))"]),
    }
    for key in ("orfs_commit", "openroad_version", "klayout_python_version"):
        if versions[key] != lock[key]:
            raise ValueError(f"{key} differs from lock: {versions[key]} (expected {lock[key]})")
    y = lock["yosys_version"].split()
    actual = versions["yosys_full_version"].split()
    if len(actual) < 2 or actual[1] != y[0] or y[1].strip("()") not in versions["yosys_full_version"]:
        raise ValueError(f"Yosys differs from lock: {versions['yosys_full_version']}")
    if subprocess.run(["git", "-C", str(orfs), "diff", "--quiet", "HEAD", "--"]).returncode:
        raise ValueError("Tracked ORFS files differ from the pinned commit; use a clean checkout.")
    return orfs, env, versions


def config_path(args, orfs, lock):
    if args.design_config:
        path = Path(args.design_config).expanduser().resolve()
    elif args.design in (None, "gcd"):
        path = orfs / "flow" / lock["reference_design_config"]
    else:
        path = ROOT / "designs" / component(args.design, "design") / "config/orfs.mk"
    if not path.is_file():
        raise ValueError(f"ORFS design configuration not found: {path}")
    return path


def make_args(orfs, config, run_dir, variant, cores, synth_netlists=()):
    result = ["make", "--no-print-directory", "-C", str(orfs / "flow"),
            f"DESIGN_CONFIG={config}", f"WORK_HOME={run_dir}",
            f"FLOW_VARIANT={variant}", f"NUM_CORES={cores}"]
    if synth_netlists:
        result.append("SYNTH_NETLIST_FILES=" + " ".join(map(str, synth_netlists)))
    return result


def inspect(args, env):
    # GNU Make resolves the actual ORFS configuration, including included .mk
    # files and variable expansions. No handwritten .mk parser is necessary.
    names = " ".join(VARIABLES)
    rule = ".PHONY: chip_inspect\nchip_inspect: ; $(foreach V," + names +            ",$(info CHIP_META $(V)=$($(V)))) @:"
    output = command_output(args + ["-s", "--eval=" + rule, "chip_inspect"], env=env)
    values = {}
    for line in output.splitlines():
        if line.startswith("CHIP_META "):
            key, _, value = line[len("CHIP_META "):].partition("=")
            values[key] = value.strip()
    for key in ("PLATFORM", "DESIGN_NICKNAME", "FLOW_VARIANT"):
        component(values.get(key), key)
    if not values.get("DESIGN_NAME"):
        raise ValueError("ORFS did not resolve a top module (DESIGN_NAME).")
    return values


def path_label(path, orfs):
    for label, base in (("repo:", ROOT), ("orfs:", orfs)):
        if path.is_relative_to(base):
            return label + path.relative_to(base).as_posix()
    return "external:" + str(path)


def inputs(config, values, orfs, run_dir, extras):
    """Fingerprint resolved files plus explicitly declared extra dependencies."""
    flow = orfs / "flow"
    found = set()

    def add(path, required=True):
        path = path.resolve()
        if path.is_relative_to(run_dir):
            return  # ORFS-generated intermediates are not source inputs.
        if path.is_file():
            found.add(path)
        elif path.is_dir():
            for item in path.rglob("*"):
                if item.is_file() and not item.resolve().is_relative_to(run_dir):
                    found.add(item.resolve())
        elif required:
            raise ValueError(f"Design input not found: {path}")

    add(config)
    for name in FILES + DIRS:
        for item in values.get(name, "").split():
            if name == "SYNTH_NETLIST_FILES":
                netlist = (flow / item).resolve()
                if not netlist.is_file() or netlist.is_relative_to(run_dir):
                    raise ValueError("External mapped netlist must exist outside the new run directory: " + str(netlist))
            # Verilog source, constraints, libraries and the explicitly
            # resolved makefiles must exist. Optional generated Tcl/DEF paths
            # may be absent until a stage creates them.
            add(flow / item, name in ("VERILOG_FILES", "SDC_FILE", "MAKEFILE_LIST",
                                      "LIB_FILES", "TECH_LEF", "SC_LEF",
                                      "ADDITIONAL_LEFS", "ADDITIONAL_LIBS", "VERILOG_INCLUDE_DIRS", "SYNTH_NETLIST_FILES"))
    for item in extras:
        add(Path(item).expanduser())
    return {path_label(p, orfs): sha256(p) for p in sorted(found)}


def manifest_for(config, values, versions, orfs, run_dir, cores, extras, design_id):
    return {
        "schema_version": 2,
        "toolchain": versions,
        "design": {
            "id": design_id,
            "platform": values["PLATFORM"],
            "top": values["DESIGN_NAME"],
            "nickname": values["DESIGN_NICKNAME"],
            "variant": values["FLOW_VARIANT"],
            "config": path_label(config, orfs),
        },
        "num_cores": cores,
        "settings": {**{k: values.get(k, "") for k in SETTINGS},
                     **({"SYNTH_NETLIST_FILES": values["SYNTH_NETLIST_FILES"]}
                        if values.get("SYNTH_NETLIST_FILES") else {})},
        "input_sha256": inputs(config, values, orfs, run_dir, extras),
    }


def verify_reference(lock, orfs):
    paths = {
        "constraint.sdc": "flow/designs/sky130hd/gcd/constraint.sdc",
        "config.mk": "flow/designs/sky130hd/gcd/config.mk",
        "gcd.v": "flow/designs/src/gcd/gcd.v",
        "sky130_fd_sc_hd__tt_025C_1v80.lib": "flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib",
    }
    for name, path in paths.items():
        if sha256(orfs / path) != lock["reference_input_sha256"][name]:
            raise ValueError(f"Pinned GCD reference input changed: {path}")


def save_manifest(path, manifest, lock, reference):
    if path.exists():
        previous = json.loads(path.read_text())
        if previous == manifest:
            return
        # Migrate only the exact v0.1 pinned GCD manifest.
        old_expected = dict(lock, num_cores=manifest["num_cores"])
        if not (reference and manifest["design"]["variant"] == "base" and previous == old_expected):
            raise ValueError("Run inputs/settings changed; choose a new --run-dir, or restore the original inputs.")
    elif any((path.parent / d).exists() for d in ("logs", "results", "reports", "objects")):
        raise ValueError("Existing outputs have no run manifest; choose a new --run-dir.")
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def run(args):
    stage = args.to or args.stage or "all"
    if args.to and args.stage and args.to != args.stage:
        raise ValueError("Specify only one stage (positional or --to).")
    cores = args.num_cores if args.num_cores is not None else int(os.getenv("NUM_CORES", "4"))
    if cores < 1:
        raise ValueError("NUM_CORES must be positive.")
    variant = component(args.variant, "variant")
    lock = json.loads(LOCK.read_text())
    orfs, env, versions = environment(lock)
    config = config_path(args, orfs, lock)
    reference = config == orfs / "flow" / lock["reference_design_config"]
    if reference:
        verify_reference(lock, orfs)
    synth_netlists = [Path(p).expanduser().resolve() for p in args.synth_netlist]
    for path in synth_netlists:
        if not path.is_file() or re.search(r"[\s#$]", str(path)):
            raise ValueError(f"Mapped netlist must exist and have a path without whitespace, # or $: {path}")
    # Probe in a temporary work directory to determine default run paths.
    with tempfile.TemporaryDirectory(prefix="chip-inspect-") as temp:
        values = inspect(make_args(orfs, config, Path(temp), variant, cores, synth_netlists), env)
    design_id = args.design or values["DESIGN_NICKNAME"]
    if args.run_dir or os.getenv("RUN_DIR"):
        run_dir = Path(args.run_dir or os.environ["RUN_DIR"]).expanduser().resolve()
    else:
        label = "baseline" if variant == "base" else variant
        run_dir = (ROOT / "runs" / f'{values["DESIGN_NICKNAME"]}-{values["PLATFORM"]}' / label).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    make = make_args(orfs, config, run_dir, variant, cores, synth_netlists)
    with (run_dir / ".chip-run.lock").open("w") as guard:
        try:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f"A flow is already running in {run_dir}") from None
        values = inspect(make, env)
        manifest = manifest_for(config, values, versions, orfs, run_dir, cores, args.input, design_id)
        save_manifest(run_dir / "run-manifest.json", manifest, lock, reference)
        print(f'{values["DESIGN_NICKNAME"]} ({values["PLATFORM"]}/{variant}): {stage} -> {run_dir}', flush=True)
        subprocess.run(make + ["generate_abstract" if stage == "abstract" else stage], env=env, check=True)


def report(args):
    if args.run_dir and args.design:
        raise ValueError("Use either --run-dir or --design, not both.")
    if args.run_dir:
        run_dir = Path(args.run_dir).expanduser().resolve()
    elif args.design:
        matches = []
        for path in (ROOT / "runs").glob("*/*/run-manifest.json"):
            m = json.loads(path.read_text())
            info = m.get("design", {})
            if not isinstance(info, dict):
                continue
            if args.design in (info.get("id"), info.get("nickname")):
                matches.append(path.parent)
        if len(matches) != 1:
            raise ValueError(f"Expected one run matching {args.design!r}; found {len(matches)}. Use --run-dir. "
                             + " ".join(str(p) for p in matches))
        run_dir = matches[0]
    else:
        run_dir = ROOT / "runs/gcd-sky130hd/baseline"
    if not run_dir.is_dir():
        raise ValueError(f"Run directory does not exist: {run_dir}")
    identity = resolve_identity(run_dir, args.platform, None, args.variant)
    print(json.dumps(collect(run_dir, *identity), indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("run", help="Run an ORFS stage")
    runner.add_argument("stage", nargs="?", choices=STAGES, help="Legacy positional stage")
    runner.add_argument("--to", choices=STAGES)
    design = runner.add_mutually_exclusive_group()
    design.add_argument("--design", help="Local designs/<name>/config/orfs.mk or gcd")
    design.add_argument("--design-config", help="Any trusted ORFS config.mk")
    runner.add_argument("--run-dir", help="Independent WORK_HOME; overrides RUN_DIR")
    runner.add_argument("--variant", default="base")
    runner.add_argument("--num-cores", type=int)
    runner.add_argument("--input", action="append", default=[], help="Extra input file/directory to fingerprint (repeatable)")
    runner.add_argument("--synth-netlist", action="append", default=[], help="Import mapped Verilog via ORFS SYNTH_NETLIST_FILES (repeat on every stage of this run)")
    reporter = commands.add_parser("report", help="Emit structured QoR JSON from an existing run")
    reporter.add_argument("--run-dir")
    reporter.add_argument("--design", help="Find a unique saved run by design ID/nickname")
    reporter.add_argument("--platform", help="Explicit platform for legacy runs")
    reporter.add_argument("--variant", help="Explicit variant for legacy runs")
    backend_registry.add_parser(commands)
    args = parser.parse_args()
    try:
        {"run": run, "report": report, "backend": backend_registry.dispatch}[args.command](args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"chip: {error}\n")


if __name__ == "__main__":
    main()
