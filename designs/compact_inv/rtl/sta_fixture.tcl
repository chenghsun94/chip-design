read_lef $::env(COMPACT_TECH_LEF)
read_lef $::env(COMPACT_VIEWS)/compact_inv.lef
read_liberty $::env(COMPACT_VIEWS)/compact_inv.lib
read_verilog $::env(COMPACT_FIXTURE)
link_design compact_inv_sta
set_input_transition 0.06 [get_ports A]
set_load 0.005 [get_ports Y]
report_checks -from [get_ports A] -to [get_ports Y] -unconstrained -fields {slew cap} -digits 4
