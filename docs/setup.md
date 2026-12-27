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

## Reproduce the tested SKY130HD GCD baseline

The versions and upstream input hashes are pinned in
[`flows/openroad/toolchain.lock.json`](../flows/openroad/toolchain.lock.json).
Use Linux x86-64 and Python 3.12 (tested on Debian 13). Keep the installation
outside this repository, in a writable directory of your choice.

1. Clone ORFS and check out commit `ab3f839e9229a2276ae3d50084233c7431d7bd2b`.
   Its bundled SKY130HD platform contains the required libraries and physical
   collateral for this reference. No separate PDK install was required.
2. Install OpenROAD `26Q4-4893-gc5dfe53e3a` from the official
   [release](https://github.com/The-OpenROAD-Project/OpenROAD/releases/tag/26Q4-4893-gc5dfe53e3a),
   verifying its provided SHA256SUMS before extraction. The Linux tar archive
   worked without sudo on the tested host; see [ORFS prebuilt installation](https://openroad-flow-scripts.readthedocs.io/en/latest/user/BuildWithPrebuilt.html)
   for prerequisites.
3. Install OSS CAD Suite release `2026-12-26` from the official
   [release](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-26).
   Verify the Linux x64 archive SHA256 against the lock file. It provides
   Yosys `0.72+120 (792a22c39)` along with Verilator and EQY.
4. Create a Python 3.12 virtual environment outside the repo and install the
   dependencies recorded in `flows/openroad/requirements.lock.txt`:

   ```sh
   python3 -m venv /path/to/eda-venv
   /path/to/eda-venv/bin/pip install -r flows/openroad/requirements.lock.txt
   ```

5. Set executable paths and run the reference flow from this repository root:

   ```sh
   export ORFS_ROOT=/path/to/OpenROAD-flow-scripts
   export OPENROAD_EXE=/path/to/openroad/bin/openroad
   export YOSYS_EXE=/path/to/oss-cad-suite/bin/yosys
   export PYTHON_EXE=/path/to/eda-venv/bin/python
   export PATH="/path/to/eda-venv/bin:/path/to/openroad/bin:/path/to/oss-cad-suite/bin:$PATH"
   scripts/run_flow.sh all
   scripts/run_flow.sh drc
   scripts/run_flow.sh lvs
   python3 scripts/report_metrics.py runs/gcd-sky130hd/baseline
   ```

   The runner checks tool versions, ORFS commit and reference-design input
   hashes before invoking the flow. Stage targets (`synth`, `floorplan`,
   `place`, `cts`, `route`, `finish`, `abstract`) are also supported.
   For a different design, use `scripts/chip run --design-config /path/to/config.mk`.
   See [designs.md](designs.md) for new or external designs, run directories,
   variants and input validation.

See [baseline-gcd.md](baseline-gcd.md) for the measured reference results.
