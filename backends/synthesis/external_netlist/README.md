# External mapped synthesis netlist handoff

This is the first supported replacement boundary. A research engine can
produce a technology-mapped Verilog netlist compatible with the same
platform, cell library, top ports and macro interfaces. Keep its outputs
in a different directory from the downstream ORFS run.

```sh
scripts/chip run --design counter \
  --synth-netlist /path/to/mapped-counter.v \
  --run-dir runs/counter-external --to all
```

Repeat the same `--synth-netlist` option(s) for DRC, LVS, or another
stage of that run. The runner uses ORFS `SYNTH_NETLIST_FILES` and hashes
the imported files; altered inputs require a fresh run. The option does
not run the external synthesis engine and does not prove equivalence.
Multiple netlist files can also be provided (their order is relevant).
Use EQY or an independent equivalence check, preserve the original RTL
and functional assumptions, and then compare the downstream PPA and
verification results. Do not relax the constraints to improve the scores.

## Regression control

The reference counter was implemented with normal Yosys synthesis. Its
mapped netlist was copied outside the reference run and imported into a
new run using this handoff. On the pinned SKY130HD toolchain both runs
produced matching final metrics: 134 standard cells, area 893.357 µm²,
setup slack +13.0313 ns, hold slack +0.51988 ns, zero reported DRC
violations and passing LVS. The imported netlist's SHA-256 was recorded,
and changing its contents caused the runner to reject the existing run
directory. This validates the handoff against identical synthesized
logic, not a new synthesis algorithm or independent equivalence test.
