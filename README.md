# chip-design

An open source RTL-to-GDS workspace for experimenting with digital chip designs.

## Repository layout

- `designs/` — RTL, testbenches, constraints, and per-design configuration.
- `docs/` — setup notes and flow documentation.
- `flows/` — reusable simulation, formal, and physical-design flow configuration.
- `scripts/` — helper scripts for the workspace.
- `tests/` — lightweight checks and regression entry points.

EDA tools and PDKs are installed outside this repository. See [docs/setup.md](docs/setup.md) to prepare the environment and [docs/flow.md](docs/flow.md) for the proposed RTL-to-GDS stages.

Generated files belong under `build/` or tool-specific run directories and are ignored by Git.
