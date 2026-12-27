# Yosys synthesis reference backend

The stable reference is the existing ORFS Yosys/ABC flow:
```sh
scripts/chip run --design counter --to synth
```
ORFS uses the RTL, Liberty, SDC and platform configuration, then produces
mapped Verilog (`1_2_yosys.v`) and an OpenDB checkpoint with SDC.
The implementation and version are pinned by `flows/openroad/toolchain.lock.json`.
No fork of upstream Yosys lives here.
