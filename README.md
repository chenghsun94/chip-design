# chip-design

A reusable open-source RTL-to-GDS flow framework for experimenting with digital chip designs. Keep real chip projects in separate repositories and reuse this framework at a pinned revision.

## Repository layout

- `designs/` — small reference designs and regression fixtures, not production chip projects.
- `docs/` — setup notes and flow documentation.
- `flows/` — reusable simulation, formal, and physical-design flow configuration.
- `interfaces/` — logical stage input/output contracts.
- `backends/` — reference and experimental backend descriptors.
- `research/` — independent algorithm prototypes.
- `scripts/` — helper scripts for the workspace.
- `tests/` — lightweight checks and regression entry points.

EDA tools and PDKs are installed outside this repository. See [docs/setup.md](docs/setup.md) to prepare the environment and [docs/flow.md](docs/flow.md) for the proposed RTL-to-GDS stages.

Generated files belong under `build/` or tool-specific run directories and are ignored by Git.

## First reproducible baseline

The upstream ORFS GCD reference on SKY130HD has completed RTL-to-GDS, with zero
reported DRC violations and matching LVS. Setup timing remains open. See
[baseline results](docs/baseline-gcd.md) and [pinned environment setup](docs/setup.md#reproduce-the-tested-sky130hd-gcd-baseline).

With the pinned tools installed:

```sh
scripts/run_flow.sh all
scripts/run_flow.sh drc
scripts/run_flow.sh lvs
python3 scripts/report_metrics.py runs/gcd-sky130hd/baseline
```

Each stage can be run separately and emits inspectable reports, logs and
checkpoints. The metrics extractor provides structured JSON for future AI
analysis; ECO and formal equivalence automation are still to be implemented.


## General design workflow

```sh
scripts/chip run --design counter --to all
scripts/chip run --design counter --to drc
scripts/chip run --design counter --to lvs
scripts/chip report --design counter
```

External design repos can use the same CLI without copying the framework:

```sh
../chip-design/scripts/chip run --design-config config/orfs.mk --run-dir runs/baseline --to all
../chip-design/scripts/chip report --run-dir runs/baseline
```

Use a new run directory or variant for experiments. The runner records the
resolved design and input fingerprints before running each stage. The original
`scripts/run_flow.sh` remains compatible.

## Modular backend development

Inspect the current stage interfaces and reference backend assignment:

```sh
scripts/chip backend list
scripts/chip backend plan
scripts/chip backend show yosys
```

These commands describe plans; they do not execute them. The existing
ORFS runner remains the default. A separately mapped synthesis netlist
can already be imported with `chip run --synth-netlist PATH` in a new run.
See [development guide](docs/development.md) for branch/release policy,
algorithm adapters, research issues and verification requirements.

## Documentation map

- [Environment setup](docs/setup.md) — pinned tools and quickstart
- [Adding and maintaining designs](docs/designs.md) — external project contract, examples, macros
- [Development guide](docs/development.md) — backend adapters, stable releases, research branches and issues
- [Flow stages](docs/flow.md) — design stages and checkpoints
- [Inspecting reports](docs/reports.md) — metrics, timing paths, layout and validation
- [GCD reference baseline](docs/baseline-gcd.md) — measured results
- [Custom-layout macro proof](docs/custom-layout.md) — transistor-level layout, SPICE and macro integration

Digital block abstraction is supported with `--to abstract`. A separate
custom-layout reference demonstrates an original inverter, standalone
DRC/LVS, single-corner timing characterization and parent-block integration.
Targeted-flat LVS passes; hierarchical LVS and full extracted/multi-corner
characterization remain open. Formal equivalence and ECO automation remain
future milestones.
