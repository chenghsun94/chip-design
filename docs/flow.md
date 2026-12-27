# RTL-to-GDS flow

The initial flow is intended for reproducible learning and prototyping. Each design should keep its RTL, testbench, constraints, and configuration together under `designs/<design-name>/`.

## Stages and tools

1. **Lint and RTL simulation:** Verilator; use Icarus Verilog when event-driven simulator behavior is useful.
2. **Synthesis:** Yosys maps RTL to cells from the selected PDK libraries.
3. **Equivalence:** EQY compares the RTL reference with a synthesized or otherwise transformed design where the supported models allow it.
4. **Physical implementation:** ORFS invokes OpenROAD for floorplanning, placement, clock-tree synthesis, optimization, and routing.
5. **Timing analysis:** OpenSTA is used for timing analysis within the flow, based on design constraints and available timing models.
6. **Layout checks and viewing:** KLayout and Magic for layout inspection and DRC-related steps; Netgen for LVS where the PDK flow supports it.
7. **Stream out:** Produce GDS with the selected flow and PDK configuration.

## Per-design files

```text
designs/<design-name>/
├── rtl/          # synthesizable RTL
├── tb/           # testbench and simulation support
├── constraints/  # clocks, I/O delays, and other timing constraints
└── config/       # design-specific flow settings
```

Keep source inputs and concise configuration in Git. Put generated databases, logs, reports, waveforms, and GDS under ignored build or run directories.

## Reproducibility notes

For each run, record the tool/ORFS revision, PDK and standard-cell library version, top module, source list, constraints, and relevant configuration. Review timing, DRC, and LVS results rather than treating successful GDS generation as signoff.


## General entry points

`scripts/chip run` accepts a local regression design name or any trusted
ORFS design configuration, a stage, variant, and independent run directory.
Use [designs.md](designs.md) for the external-project contract. The old
`scripts/run_flow.sh` interface delegates to the same CLI.

The `abstract` target creates an abstract LEF and extracted timing model
for an implemented digital block via ORFS's `generate_abstract` target.
This permits future hierarchical macro flows; custom-layout creation
and transistor-level characterization are separate tasks.

See [reports.md](reports.md) for inspectable outputs at each stage and
how to read structured QoR without treating missing checks as passing.
