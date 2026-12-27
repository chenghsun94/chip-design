# Backend adapters

Each `<category>/<backend>/backend.json` describes a logical backend ID,
supported stages, and status. The stage contracts live in
[`interfaces/stages.json`](../interfaces/stages.json). Reference adapters
currently delegate to the pinned ORFS executor in `scripts/chip.py`.
A descriptor is not an independently executable engine.

- `reference`: existing default ORFS implementation.
- `handoff`: an explicit supported entry point for external artifacts.
- `planned`: reserved for a future algorithm, not executable.

`chip backend list`, `chip backend show <id>`, and `chip backend plan`
provide read-only, structured inspection of this registry. Plans do not
control the RTL-to-GDS runner yet. An eventual executable adapter must
consume immutable stage inputs, publish a fresh checkpoint, and record
versions, inputs, outputs, runtime, logs and metrics.

Do not implement algorithms in the adapter if they belong to a standalone
tool. Small prototypes may live under [research/](../research/README.md),
then graduate into their own versioned repositories.
