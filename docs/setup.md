# Environment setup

## Keep tools and PDKs outside this repository

This repository tracks design sources and flow configuration. Install EDA tools and PDK files separately so tool downloads, generated builds, and licensed collateral do not end up in Git.

Suggested baseline:

- Verilator for RTL lint and simulation.
- Yosys for synthesis.
- EQY for formal equivalence checks.
- OpenROAD-flow-scripts (ORFS) for physical implementation through GDS generation.
- SKY130 or GF180MCU as an initial PDK.

Use the installation or container workflow documented by the selected ORFS release. Record the ORFS revision or release and PDK version used for each reproducible run. Do not copy PDK files into this repository.

## Environment paths

Set paths in your shell or local environment configuration. Common variables include:

```sh
export PDK_ROOT=/path/to/pdk-root
export ORFS_ROOT=/path/to/OpenROAD-flow-scripts
```

The exact directory layout depends on how the tools and PDK were installed. Keep machine-specific paths out of tracked configuration; use environment variables or an untracked local config file instead.

## Check tools

Confirm the expected commands are available in `PATH`:

```sh
verilator --version
yosys -V
eqy --help
openroad -version
```

ORFS may provide its own pinned versions of some tools. Prefer the versions bundled or specified by the ORFS setup you selected so the flow remains consistent.

## PDK and licensing

Read and follow the PDK's license and usage terms. Keep proprietary or restricted PDK collateral out of Git, and do not assume an open source tool flow's generated GDS is automatically ready for fabrication signoff.
