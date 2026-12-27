# Inspecting results and quality of results (QoR)

For a completed or partial run:

```sh
scripts/chip report --run-dir runs/counter-sky130hd/baseline
# Or if there is a single local run for this design:
scripts/chip report --design counter
# Save a structured summary next to the raw artifacts:
scripts/chip report --run-dir runs/counter-sky130hd/baseline > runs/counter-sky130hd/baseline/summary.json
```

The report uses the saved design manifest, or discovers a unique legacy ORFS
log directory. If more than one design/variant is present, use
`scripts/report_metrics.py RUN_DIR --platform P --design N --variant V`
to select legacy results.

## What each stage produces

The paths below are relative to the run directory, with
`<platform>/<nickname>/<variant>` abbreviated as `<id>`.

| Stage | Primary evidence |
|---|---|
| Synthesis | `results/<id>/1_2_yosys.v`, `reports/<id>/synth_stat.txt`, `logs/<id>/1_synth.json` |
| Floorplan/placement | `results/<id>/2_floorplan.odb`, `3_place.odb`, placement reports and stage JSON |
| CTS | `results/<id>/4_cts.odb`, `reports/<id>/4_cts_final.rpt` |
| Routing | `results/<id>/5_route.odb`, congestion and routing DRC reports, `logs/<id>/5_2_route.json` |
| Final | `results/<id>/6_final.{gds,def,v,odb,spef,sdc}`, `reports/<id>/6_finish.rpt`, `logs/<id>/6_report.json` |
| DRC/LVS | `reports/<id>/6_drc.lyrdb`, `results/<id>/6_lvs.lvsdb`, verification logs |
| Digital block abstraction | `results/<id>/<top>.lef`, `<top>_typ.lib` (or corner-specific models), final GDS |

Use OpenROAD GUI to inspect saved ODB checkpoints and KLayout to inspect
GDS/DRC. The raw ORFS timing reports provide startpoint, endpoint, path group,
clock and per-pin delay; the JSON summary is an index, not a replacement for
the detailed reports.

## Interpretation

- Setup/hold worst slack: positive meets the analyzed timing constraint;
  negative indicates a violation. TNS sums negative slack over the reported
  violations. Always compare the same constraints and timing corners.
- Cell area (µm²), utilization, estimated power (W) and routed wirelength
  (µm): compare against a baseline of the same design and technology;
  estimated power is not measured silicon power.
- Router DRC and independent layout DRC: different checks; require both
  as applicable. LVS verifies layout-to-schematic connectivity, not
  RTL functional equivalence. The summary does not infer formal equivalence.
  A recorded LVS mismatch is a failure even when the tool exits zero.
- Missing metrics or missing stages are unknown, not zero and not a pass.
  `available` means a stage metrics file exists; check flow errors, exit
  status and full logs before treating a run as successful.

## Regression examples

The upstream GCD remains the original [reference baseline](baseline-gcd.md):
setup slack -1.24951 ns, hold +0.426954 ns, zero DRC, matching LVS.

A separate repository-owned 16-bit counter at 15 ns clock target completed
RTL simulation, synthesis, P&R, GDS generation, DRC/LVS and abstract LEF/Liberty
generation using SKY130HD. Final setup slack +13.0313 ns, hold +0.51988 ns,
134 standard cells, 893.357 µm² cell area, and zero setup/hold/DRC violations.
The validations are typical-corner reference tests, not foundry signoff.

For future ECO comparisons, retain the original immutable run and create
separate trials with the same constraints and tool versions. Evaluate
functional equivalence, PPA, timing, and verification before accepting a
change. ECO automation remains planned. See [custom-layout.md](custom-layout.md) for the single-corner custom macro proof and its verification limits.
