# Adding and maintaining designs

## Recommended repository model

Keep this repository as the reusable flow framework: versioned tools, CLI,
report schemas, verification helpers, and a few regression designs. Put each
production design in its own repository. This avoids duplicating flow scripts
and lets a project stay on a reviewed framework commit even as the framework
improves.

```text
chip-design/                 # shared framework (pin a commit or release)
├── flows/                   # toolchain integration
├── scripts/                 # CLI and reporting
├── docs/                    # flow contracts and usage
├── designs/                 # small regression/reference designs
└── tests/
my-chip/                     # separate design repository
├── rtl/
├── tb/
├── constraints/
├── config/orfs.mk
├── macros/                  # permitted, versioned macro views
├── docs/                    # design specification and decisions
└── runs/                    # generated, ignored by Git
```

Use a pinned checkout of this framework alongside the project, or as a Git
submodule pinned to a specific commit. Do not copy and independently maintain
the scripts in every project. Add `/runs/` to the design repository's own
`.gitignore`; only commit macro collateral when its licensing allows it.

## First design

For a small in-repo regression design, create
`designs/<name>/config/orfs.mk` together with RTL and timing constraints
under that design's directory. See [counter](../designs/counter/) for a
working example:

```make
export DESIGN_NAME = counter
export DESIGN_NICKNAME = counter
export PLATFORM = sky130hd
DESIGN_DIR := $(abspath $(dir $(DESIGN_CONFIG))/..)
export VERILOG_FILES = $(DESIGN_DIR)/rtl/counter.v
export SDC_FILE = $(DESIGN_DIR)/constraints/counter.sdc
export DIE_AREA = 0 0 60 60
export CORE_AREA = 5 5 55 55
```

The top module must match DESIGN_NAME. Select a compatible platform and
provide meaningful timing constraints, floorplan parameters, RTL sources and
any required memory/macro models. Use absolute paths derived from
DESIGN_CONFIG so they resolve even when Make runs inside ORFS. The example
uses a small fixed floorplan; choose suitable dimensions or utilization for
your own design rather than copying those values blindly.

```sh
scripts/chip run --design counter --to synth
scripts/chip run --design counter --to all
scripts/chip run --design counter --to drc
scripts/chip run --design counter --to lvs
scripts/chip report --design counter
```

## Existing or external projects

From the design repository, invoke the checked-out framework:

```sh
../chip-design/scripts/chip run --design-config config/orfs.mk --run-dir runs/baseline --to all
../chip-design/scripts/chip run --design-config config/orfs.mk --run-dir runs/baseline --to drc
../chip-design/scripts/chip run --design-config config/orfs.mk --run-dir runs/baseline --to lvs
../chip-design/scripts/chip report --run-dir runs/baseline
```

The same interface works for an upstream ORFS reference config. For example,
synthesis of `$ORFS_ROOT/flow/designs/nangate45/gcd/config.mk` was validated
separately from SKY130HD. Nangate45 is a research benchmark platform, not a
fabrication-qualified PDK. The framework supports the design languages,
macros and platforms supported by the **pinned ORFS tools** and the supplied
design configuration; it does not make arbitrary RTL or proprietary PDKs
automatically compatible. Run only trusted Make configurations.

## Run identity and experiments

The runner asks ORFS to resolve the actual design nickname, top, platform,
variant, RTL, constraints, libraries and configuration rather than assuming
GCD. Default output is `runs/<nickname>-<platform>/baseline` for variant
`base`; other variants have their own directory. External projects should
always specify `--run-dir` in their own workspace.

Use `--variant eco-001` or a distinct `--run-dir` for an independent
experiment. Repeated stages in the same directory resume only if the saved
manifest matches. The manifest records tool versions, resolved design ID,
configuration and common input file SHA-256 values, effective settings and
thread count. It refuses changed inputs and disallows concurrent stages in
one run. It does not claim a complete transitive dependency closure; pass
additional externally sourced Tcl, simulation headers, custom libraries or
other inputs using repeatable `--input <path>` (file or directory). Keep the
external project's source revision, framework revision and PDK release
pinned. Use a new run directory after changing the RTL, SDC or configuration.

Original GCD commands (`scripts/run_flow.sh all`, etc.) still work and retain
the original GCD input hash checks.

## Hard macros and custom-layout projects

For a digital block produced by the flow, run `--to abstract` after
implementation. ORFS exports a block LEF and timing model along with its
existing GDS (tested for the counter). The generated typical-corner
`counter_typ.lib` is an extracted block timing abstraction, not a substitute
for full transistor-level characterization at all corners.

For a separately designed custom-layout macro, the chip-level ORFS config
can reference compatible views using `ADDITIONAL_LEFS`, `ADDITIONAL_LIBS`,
`ADDITIONAL_GDS` and `ADDITIONAL_CDLS`; provide the matching HDL interface
and any placement/keepout constraints using the documented ORFS variables.
Consider the electrical boundary, power pins, naming, timing corners, and
the allowed use of each library view. Refer to the
[ORFS variables documentation](https://openroad-flow-scripts.readthedocs.io/en/latest/user/FlowVariables.html).

See [custom-layout.md](custom-layout.md) for a distinct, tested reference:
an original transistor-level inverter with standalone DRC/LVS, single-corner
ngspice timing characterization and parent RTL integration. Hierarchical LVS
is not closed (targeted-flat LVS matches); extracted multi-corner and power
characterization remain future work.
