# Developing and evolving the shared EDA framework

## Stable flow, modular research

`chip-design` owns the shared workflow, not production RTL projects.
See [designs.md](designs.md) for using a pinned copy in each design repo.
Keep default Yosys/ORFS/OpenROAD, OpenSTA and KLayout implementations
available as repeatable reference backends. An experimental engine is an
optional alternative, not an automatic replacement.

```text
chip-design/
├── interfaces/                 # Logical stage I/O contracts
├── backends/
│   ├── synthesis/
│   │   ├── yosys/              # Existing ORFS reference
│   │   ├── external_netlist/   # Implemented mapped-netlist handoff
│   │   └── custom_synth/       # Planned custom engine adapter
│   ├── physical/
│   │   ├── openroad/           # Existing ORFS reference
│   │   └── custom_placer/      # Planned custom engine adapter
│   ├── simulation/             # Planned adapters; manual RTL examples
│   ├── extraction/openrcx/
│   ├── analysis/opensta/
│   └── verification/klayout/
├── research/                   # Small standalone algorithm prototypes
├── flows/                      # Reference backend plan, toolchain locks
├── scripts/                    # Orchestration and reporting
├── designs/                    # Regression fixtures, not production designs
├── docs/
└── tests/
```

A mature synthesis or placement engine can become its own Git repository
and be pinned independently. The framework retains its adapter, not a
second copy of the algorithm. A prototype can start inside `research/`
until it warrants an independent lifecycle. Do not change the pinned ORFS
source checkout in place.

## Backend interfaces and status

`interfaces/stages.json` lists logical inputs/outputs across synthesis,
floorplan, global and detailed placement, CTS, global and detailed
routing, extraction, STA, streamout, DRC/LVS and macro abstraction. These
are semantic contracts; the exact file mapping and context requirements
of an executable adapter must be versioned and verified.

```sh
scripts/chip backend list
scripts/chip backend show custom_synth
scripts/chip backend plan
scripts/chip backend plan --config flows/experimental-synthesis.backends.json --allow-planned
```

These commands inspect/validate a JSON plan; they do not run it.
`flows/reference.backends.json` records the default logical assignments.
The current RTL-to-GDS executor is still the tested ORFS runner. Planned
adapters cannot be mistaken for working tools.

### First concrete swap: synthesis

Use the [external mapped netlist adapter](../backends/synthesis/external_netlist/README.md)
to import an independently generated technology-mapped netlist. This
supported handoff uses ORFS `SYNTH_NETLIST_FILES`; source hashes and
settings belong in the run manifest, with a separate run directory for
each candidate. Feed the same SDC, technology platform and library to the
reference and candidate. Retain the RTL for equivalence.

### Future physical-stage swaps

OpenROAD persists ODB and SDC at stage boundaries. For native OpenROAD
adapters, use OpenDB to preserve context. For independent engines prefer
standard interchange formats such as LEF/DEF, mapped Verilog, SDC, Liberty,
SPEF and GDS, with explicit import/export adapters. Never assume DEF alone
preserves all DB state such as power connectivity, obstructions and clock
constraints.

The pinned ORFS supports pre/post-stage Tcl hooks and lower-level stage
targets, including `do-place`, `do-cts`, `do-grt`, and `do-route`,
which bypass dependency checking. They are integration tools, not safe
general-purpose checkpoint import commands. Validate all required inputs
and use a new run/variant before invoking a downstream stage.

Implement a global-placement adapter next: load the same
`3_2_place_iop.odb` and SDC, produce a valid `3_3_place_gp.odb` and
matching SDC, then run reference resizing, legalization, CTS and routing.
This is planned, not yet a supported command.

[ORFS pinned Makefile](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/blob/ab3f839e9229a2276ae3d50084233c7431d7bd2b/flow/Makefile)
and [OpenROAD database API](https://openroad.readthedocs.io/en/latest/main/openroad/README.html)
describe the upstream integration points.

## Development branches and releases

- `main`: stable default flow, reviewed changes only.
- `feature/<topic>`: scoped framework changes, e.g. stage interfaces or
  waveform utilities.
- `research/<algorithm>`: prototypes and experiments, e.g.
  `research/custom-synth` or `research/custom-placer`.
- Merge through a reviewable PR after the relevant checks pass. Avoid a
  permanent divergent branch per stage; periodically integrate stable,
  independently tested changes behind explicit backend options.
- Tag reviewed milestones (e.g. `v0.4.0`) when the release criteria are
  met. Existing design repositories pin a tag/commit and upgrade
  intentionally using a new run directory and baseline comparison.

An experimental backend can merge as opt-in without replacing the stable
default. Promote it to default only after it generalizes across the
intended design and PDK scope.

## Research backlog and decision records

Use GitHub Issues for open questions and ideas not yet decided (see the
[research issue template](../.github/ISSUE_TEMPLATE/research.md)). A
discussion does not imply a commitment to implement it immediately.
Before creating a duplicate, search existing issues.

For each research issue record:

1. The context and hypothesis, including the reference run or evidence.
2. Known constraints, unresolved questions and proposed experiment.
3. Success criteria and how independent verification will be performed.
4. Links to any branch, result bundle, or later PR, including failures.

Suggested labels: `research`, `enhancement`, `verification`, `blocked`.
Use issues to track the work and PRs to review actual changes. Close an
issue when the acceptance criteria are met or a decision is documented.
Keep proprietary chip details in the authorized design repository.

Current research topics include waveform debugging, formal equivalence,
hierarchical LVS, PEX/multi-corner characterization, backend swaps and
checkpoint-based ECO. Those are roadmap items, not implemented promises.

## Simulation strategy

Prefer Verilator for fast RTL simulation with timed SystemVerilog
testbenches and VCD/FST traces. Retain Icarus for event-driven behavior
and diagnostics; current counter simulation was previously tested with
Icarus. The same testbench now also passes with the pinned Verilator
5.055 devel build using the [manual reference command](../backends/simulation/verilator/README.md).
The generic simulator runner and headless waveform-to-PNG/JSON tools are planned.

Gate-level simulation is separate: zero-delay logical simulation is not
SDF back-annotated timing simulation. Verilator's `--timing` supports
timed HDL constructs but does not implement full `$sdf_annotate`
support. Icarus supports portions of SDF; verify the pinned simulator's
path and timing-check coverage with positive and negative fixtures before
using it for timing GLS. An appropriately licensed commercial simulator
can be an optional backend. OpenSTA remains the timing reference.

[Verilator warning documentation](https://verilator.org/guide/latest/warnings.html#specifyign)
and [Icarus timing flags](https://steveicarus.github.io/iverilog/usage/command_line_flags.html)
describe these limitations.

## Independent acceptance criteria

An algorithm should consume immutable inputs and produce a new checkpoint,
never overwrite the reference. Record engine revision, exact toolchain/
PDK, input hashes, seed, constraints, corner, timing/area/power and runtime
and inspectable logs. Compare against a reference on the same inputs and
evaluate the complete routed result, not just a stage-local objective.

Require functional equivalence for changes to the logical netlist,
placement legality, routing/DRC, LVS, timing and relevant electrical
checks. Report missing/unsupported/failed validation separately from
passing checks; never use a clean exit code alone as evidence. Do not tune
constraints to hide timing violations. Preserve unsuccessful experiments
and their results in the issue, while generated local results stay
outside Git. Passing a reference regression is not foundry signoff.
