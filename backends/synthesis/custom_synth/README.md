# Custom synthesis adapter (planned)

This is where a future adapter will invoke a pinned custom synthesis
engine, translate design/library configuration, and collect its technology-
mapped netlist, logs and metrics. It is deliberately marked `planned`.
Do not select it as a runnable backend yet.

A prototype algorithm can start in
[`research/synthesis/custom_synth/`](../../../research/synthesis/custom_synth/README.md).
A standalone engine should live in its own repository. For now, use the
[external-netlist handoff](../external_netlist/README.md) after running the
engine yourself. A candidate must pass functional equivalence against RTL
before its downstream PPA can be promoted as an improvement.
