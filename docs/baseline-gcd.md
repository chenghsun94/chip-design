# SKY130HD GCD baseline (v0.1)

The upstream ORFS 16-bit GCD reference design completed **RTL-to-GDS** on a Debian 13 x86-64 host with four tool threads. The upstream RTL, configuration and clock constraints were unchanged; see the [toolchain lock](../flows/openroad/toolchain.lock.json) for versions and input hashes.

## Verified reference run

| Stage | Standard cells | Cell area (µm²) | Setup worst slack (ns) | Setup TNS (ns) | Hold worst slack (ns) |
|---|---:|---:|---:|---:|---:|
| Synthesis | 222 | 2,313.47 | — | — | — |
| Floorplan | 265 | 2,735.12 | -1.179 | -47.920 | +0.287 |
| Global placement | 475 | 3,709.81 | -1.342 | -56.227 | +0.442 |
| Detailed placement | 475 | 3,709.81 | -1.376 | -57.264 | +0.454 |
| CTS | 497 | 4,131.46 | -1.250 | -54.712 | +0.426 |
| Global routing | 499 | 4,179.01 | -1.250 | -56.337 | +0.431 |
| Final extracted STA | 499 | 4,179.01 | -1.250 | -54.598 | +0.427 |

Final timing was evaluated at the bundled `tt_025C_1v80` corner. Clock target 1.10 ns; estimated minimum period 2.35 ns (426.34 MHz reported Fmax). Estimated power 4.730 mW, utilization 71.0%, routed wirelength 7,113 µm, and 2,544 vias. Fill cells are excluded from the final standard-cell count.

- GDS generation: complete
- Detailed-route DRC: 0 violations
- KLayout DRC: 0 violations with the bundled deck
- KLayout LVS: netlists matched
- Setup: **66 setup violations reported**, hold: 0
- Max slew, max capacitance and antenna: 0 violations reported
- RTL-to-final formal equivalence: **not run**

The design is **not timing-closed**. These results are not foundry-qualified signoff; this is a single typical-corner, open-source reference run. The tight clock target intentionally remains unchanged for later comparisons. OpenROAD also warned that the hierarchical flow is under development and the virtual clock cannot be propagated.

The worst setup path ran from `dpath.b_reg.out[4]` to `dpath.a_reg.out[13]` (arrival 2.40 ns, required 1.15 ns, slack -1.25 ns). This is a candidate for future ECO experiments, not a claim that a particular ECO will work.

## Reproduce and inspect

Follow [setup.md](setup.md) to install the pinned tools; then from the repository root:

```sh
scripts/run_flow.sh all
scripts/run_flow.sh drc
scripts/run_flow.sh lvs
python3 scripts/report_metrics.py runs/gcd-sky130hd/baseline
```

All artifacts are local and ignored by Git. Open the stage databases and reports under the run directory:

- `results/sky130hd/gcd/base/1_2_yosys.v`: synthesized netlist
- `reports/sky130hd/gcd/base/synth_stat.txt`: cell usage and area
- `reports/sky130hd/gcd/base/6_finish.rpt`: full timing path details
- `results/sky130hd/gcd/base/{1_synth,2_floorplan,3_place,4_cts,5_route,6_final}.odb`: inspectable stage checkpoints
- `results/sky130hd/gcd/base/6_final.{gds,def,v,spef,sdc}`: final layout, netlist, parasitics and constraints
- `logs/sky130hd/gcd/base/*.json`: raw ORFS QoR metrics
- `reports/sky130hd/gcd/base/6_drc.lyrdb`: DRC database; `results/sky130hd/gcd/base/6_lvs.lvsdb`: LVS database

Use a different `RUN_DIR` for independent trials. Future ECOs should compare against the unchanged baseline and re-check timing, area, power, DRC/LVS and equivalence as applicable. No generated designs, logs, PDK files or binary tools are committed.
