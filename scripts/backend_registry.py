"""Inspect and validate proposed stage/backend assignments without running EDA tools."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PLAN = ROOT / "flows/reference.backends.json"

def read_object(path):
    v = json.loads(Path(path).read_text())
    if not isinstance(v, dict) or v.get("schema_version") != 1:
        raise ValueError(f"Unsupported schema in {path}")
    return v

def registry(root=ROOT):
    stages = read_object(root / "interfaces/stages.json")["stages"]
    ids = [s["id"] for s in stages]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate stage contracts")
    backends = {}
    for p in sorted((root / "backends").glob("*/*/backend.json")):
        backend = read_object(p)
        name = backend["id"]
        if not isinstance(name, str) or name != p.parent.name or name in backends:
            raise ValueError(f"Invalid or duplicate backend: {name}")
        supported = backend["stages"]
        if (backend["status"] not in ("reference", "handoff", "planned") or
                not isinstance(supported, list) or not supported or
                len(supported) != len(set(supported)) or not set(supported) <= set(ids)):
            raise ValueError(f"Invalid stage capabilities for {name}")
        backends[name] = dict(backend, path=p.parent.relative_to(root).as_posix())
    return stages, backends

def plan(path=REFERENCE_PLAN, root=ROOT, allow_planned=False):
    stages, backends = registry(root)
    assignments = read_object(path).get("stages")
    if not isinstance(assignments, dict):
        raise ValueError("Plan requires a stage-to-backend mapping")
    expected = {s["id"] for s in stages}
    missing, unknown = expected - assignments.keys(), assignments.keys() - expected
    if missing or unknown:
        raise ValueError(f"Stage mismatch: missing={sorted(missing)} unknown={sorted(unknown)}")
    result = []
    for stage in stages:
        name = assignments[stage["id"]]
        if not isinstance(name, str) or name not in backends:
            raise ValueError(f"Unknown backend for {stage['id']}: {name!r}")
        backend = backends[name]
        if stage["id"] not in backend["stages"]:
            raise ValueError(f"Backend {name} does not support stage {stage['id']}")
        if backend["status"] == "planned" and not allow_planned:
            raise ValueError(f"Backend {name} is planned, not runnable; use --allow-planned to inspect only")
        result.append(dict(stage, backend=name, status=backend["status"]))
    return {"schema_version": 1, "execution": "planning_only", "stages": result}

def add_parser(commands):
    p = commands.add_parser("backend", help="Inspect the stage/backend design (does not execute a plan)")
    sub = p.add_subparsers(dest="backend_command", required=True)
    sub.add_parser("list", help="List available and planned backend descriptors")
    s = sub.add_parser("show", help="Show one backend and the related stage interfaces")
    s.add_argument("name")
    v = sub.add_parser("plan", help="Validate and print a complete backend plan")
    v.add_argument("--config", type=Path, default=REFERENCE_PLAN)
    v.add_argument("--allow-planned", action="store_true", help="Allow planned adapters in a non-executable research plan")

def dispatch(args):
    stages, backends = registry()
    if args.backend_command == "list":
        value = {"schema_version": 1, "backends": list(backends.values())}
    elif args.backend_command == "show":
        if args.name not in backends:
            raise ValueError(f"Unknown backend: {args.name}")
        backend = backends[args.name]
        value = dict(backend, interfaces=[s for s in stages if s["id"] in backend["stages"]])
    else:
        value = plan(args.config, allow_planned=args.allow_planned)
    print(json.dumps(value, indent=2))
