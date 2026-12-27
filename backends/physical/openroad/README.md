# OpenROAD physical-design reference backend

The default pinned ORFS flow uses OpenROAD for floorplan, placement, CTS,
routing, and digital-block abstractions. It retains the original segmented
`chip run` entry points and output directories.

The logical contracts describe boundaries, not a replacement runner.
For example, global placement uses `3_2_place_iop.odb` and produces
`3_3_place_gp.odb` before resize/legalization. A replacement must preserve
the relevant SDC, rows, fixed instances, pins, blockages, net connectivity,
PDN and other database state. See [development guide](../../../docs/development.md).
