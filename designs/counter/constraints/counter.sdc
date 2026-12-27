create_clock -name core_clock -period 15.0 [get_ports clk]
set_input_delay  -clock core_clock 1.0 [get_ports {reset enable}]
set_output_delay -clock core_clock 1.0 [get_ports count*]
