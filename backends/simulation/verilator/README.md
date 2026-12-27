# Verilator RTL simulation (manual reference)

The counter's existing testbench was compiled and run successfully with
the pinned OSS CAD Suite's Verilator 5.055 devel (v5.054-701-gfd909f1ff).
From the framework root, with the pinned suite on PATH:

```sh
mkdir -p runs/sim
verilator --binary --timing --timescale 1ns/1ps \
  --top-module counter_tb --Mdir runs/sim/verilator-counter \
  designs/counter/rtl/counter.v designs/counter/tb/counter_tb.v
runs/sim/verilator-counter/Vcounter_tb
```

The explicit default timescale matches this testbench; do not assume it
for arbitrary designs. Add testbench dump tasks and use `--trace-vcd` or
`--trace-fst` to generate waveforms when needed. A generic runner and
waveform renderer remain planned. Verilator's timed HDL support is not
full SDF back-annotation.
