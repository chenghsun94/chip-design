# Custom-layout hard macro proof of concept

This is the second hard-macro development path: deliberately draw a
transistor-level layout rather than synthesizing its implementation from RTL.
The [custom inverter](../designs/custom_inv/) is a small, educational reference
block (two 1.8 V SKY130 MOSFETs, W=1 µm and L=0.20 µm). Its intentionally
oversized 32 × 36 µm boundary lets the macro power stripes reach the parent
power grid. It is not an area-optimized standard cell.

## Workflow and artifact contract

1. Schematic: `schematic/custom_inv.cdl` describes the two-device inverter.
2. Layout: `layout/generate_layout.py` creates original geometric shapes in
   KLayout, including the well, diffusion, implants, common polysilicon gate,
   contacts, wire connections, power taps and met4 supply stripes.
3. Standalone verification: use the pinned KLayout-compatible SKY130 ORFS
   DRC/LVS decks. The runner enables the existing FEOL rule group in a
   separate copy of the DRC deck; the default deck has FEOL disabled.
   This is not a foundry-qualified signoff deck.
4. Characterization: ngspice simulates the corresponding schematic with
   the drawn diffusion areas/perimeters, using the pinned Sky130A model.
   A 4×4 load/slew timing surface is measured at typical process,
   1.8 V and 25 °C; Liberty timing/delay/transition tables and an estimated
   input capacitance are generated. Interconnect RC extraction, multi-corner
   timing, actual pin capacitance characterization across states and
   internal/leakage power models are not included.
5. Abstract: a LEF is generated from the GDS pin geometry and routing
   obstructions. It is checked against the associated physical pin shapes.
   The HDL black box is used for synthesis; the functional Verilog model
   can be used separately for simulation.
6. Integration: the ORFS configuration binds the GDS, LEF, Liberty and CDL
   to the custom macro inside a small register-to-register RTL wrapper.
   OpenROAD places and routes the parent, and KLayout merges the custom cell.

Generated views and results are kept in the ignored run directory. A real
custom-layout project can supply verified views from a different layout
editor or characterization tool. The shared framework need not own the
project's source data or macro library.

## Reproduce

Use the [pinned digital toolchain](setup.md). Additionally install ngspice
44.2 and the Sky130A device models using the revision in
[`custom-layout.lock.json`](../flows/openroad/custom-layout.lock.json).
The reference used Ciel 3.3.0 and Open PDKs commit
`354ca965b3ea7bc881dc849e27f00d1e1d7a2376`. For example (with
[Ciel](https://github.com/fossi-foundation/ciel) installed):

```sh
ciel enable --pdk-root /path/to/pdks --pdk-family sky130 \
  -l sky130_fd_pr 354ca965b3ea7bc881dc849e27f00d1e1d7a2376
export PDK_MODEL_LIB=/path/to/pdks/sky130A/libs.tech/ngspice/sky130.lib.spice
export NGSPICE_EXE=/path/to/ngspice
scripts/run_custom_macro.sh
```

The script uses a new empty work directory (default
`runs/custom-inv/reference`). It records the raw SPICE measurements,
physical check logs, generated macro views and the parent run manifest.
It checks the model library entrypoint hash and the tested ngspice version;
retain the entire pinned PDK revision, not just this entrypoint file.
It runs both original hierarchical LVS and a targeted-flat LVS view as
separate checks. Never overwrite the original parent GDS with the flattened
copy.

## Observed results

- Standalone custom inverter: zero violations with available FEOL/BEOL/off-grid
  rule groups enabled; transistor-level LVS matched the CDL.
- SPICE: 16 input-slew/output-load combinations at the single TT corner;
  VOH ≈ 1.8 V and VOL ≈ 0 V. Output slopes and delays were measured,
  not copied from an existing standard-cell library.
- Parent: generated GDS with an actual custom macro instance; DRC count zero
  (default ORFS deck), setup worst slack +13.434 ns, hold worst slack
  +0.578 ns, zero setup and hold violations at a 15 ns clock target.
  The parent power estimate is incomplete because this macro Liberty
  does not contain internal power characterization.
- **Hierarchical LVS reports a mismatch**: the available ORFS deck exposes
  the macro substrate VNB as a separate hierarchical net, while the
  standalone/top-level deck ties VNB and VSS.
- **Targeted-flat top LVS matches**: KLayout flattened only the custom
  macro instance in a separate output GDS, preserving its transformed
  shapes and labels exactly. The original CDL and DRC/LVS deck were not
  changed. This validates flat connectivity, not hierarchical LVS closure.

LVS tools can return exit code zero even on a netlist mismatch. The normal
report parser explicitly records a mismatch as failure; the targeted-flat
result is separate and does not override it. Before claiming signoff, address
the hierarchical substrate modeling, perform layout parasitic extraction,
validate a complete timing/power model across the intended corners, and use
the correct foundry-qualified verification flow.

## Suggested next steps for real custom macros

Keep the authoritative schematic/layout sources and PDK-compatible views
in the individual design project. A dedicated custom-layout adapter can
later support interactive Magic/KLayout layout, extraction, parameter sweeps,
multi-corner Liberty characterization and independent verification. Reuse
the general ORFS runner for the digital top-level integration, rather than
mixing custom layout generation into the standard RTL synthesis flow.

## Compact inverter reference

The separate [compact inverter](../designs/compact_inv/) demonstrates a
substantially denser original layout, with a **3.68 × 3.48 µm** boundary
(12.8064 µm², approximately 90× smaller than the oversized 1,152 µm²
integration teaching macro). It uses the same device choices and drawn W/L
as SKY130HD `inv_1`: regular NMOS 0.65/0.15 µm and high-Vt PMOS 1.00/0.15 µm.
This is **not** a drop-in SKY130HD standard cell: it is taller than the
2.72 µm row, has locally drawn well/substrate taps and uses separate body
contacts, and its LEF declares BLOCK rather than CORE.

The physical layout has common poly, local interconnect contacts, horizontal
Metal1 supply rails and individually labeled A, Y, VGND, VPWR, VNB, VPB
pins. A small hand-routed hierarchical wrapper ties VNB to VGND and VPB
to VPWR at the parent level. This preserves separate child bulk nets,
matching the standard-cell-style six-terminal CDL interface.

With the same toolchain and environment variables as above, plus
`OPENROAD_EXE` pointing to the pinned OpenROAD:

```sh
scripts/run_compact_inv.sh
```

The new runner generates the layout GDS, LEF, wrapper GDS and CDL, and a
separately characterized Liberty; `verification.json` reports the two
independent DRC/LVS results, OpenSTA timing-fixture status and signoff
limitations. Both standalone and the hand-routed hierarchical wrapper
pass the unmodified pinned LVS deck, with explicit matching child and
parent circuit pairs; the available FEOL-enabled DRC reports zero
violations in both. Note that the deck still normalizes global substrate
VNB to VSS in the top-level comparison; a deliberately broken substrate-strap control still passes that deck.
The runner therefore separately checks the actual merged Metal1 geometry
for both parent body straps, including a negative control removing only
the substrate strap: the geometry check detects the open strap. This is
a limited independent geometry test, not a general netlist extractor. The original large macro's hierarchical
LVS result remains as documented above.

At the typical corner, the measured 60 ps input slew/5 fF output load point
has 44.56 ps falling delay and 78.50 ps rising delay, and an estimated input
capacitance of 2.179 fF. The model uses the new device sizes and drawn
source/drain area and perimeter, with the bulks tied to their respective
supplies for simulation. The generated Liberty and LEF successfully load
into the pinned OpenROAD, which reports the inverter timing arc on the
one-cell STA fixture. This is not extracted interconnect RC characterization
or a full RTL-to-GDS integration of the compact block; power-grid access,
routing, and hierarchical LVS of such a parent remain to be verified.
