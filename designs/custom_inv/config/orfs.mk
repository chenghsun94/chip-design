export DESIGN_NAME = macro_top
export DESIGN_NICKNAME = macro_top
export PLATFORM = sky130hd
THIS := $(abspath $(dir $(DESIGN_CONFIG))/..)
# The driver sets MACRO_VIEWS_DIR to a generated, untracked views directory.
export VERILOG_FILES = $(THIS)/rtl/custom_inv_blackbox.v $(THIS)/rtl/macro_top.v
export SDC_FILE = $(THIS)/constraints/macro_top.sdc
export ADDITIONAL_LEFS = $(MACRO_VIEWS_DIR)/custom_inv.lef
export ADDITIONAL_LIBS = $(MACRO_VIEWS_DIR)/custom_inv.lib
export ADDITIONAL_GDS = $(MACRO_VIEWS_DIR)/custom_inv.gds
export ADDITIONAL_CDLS = $(THIS)/schematic/custom_inv.cdl
export SYNTH_BLACKBOXES = custom_inv
export DIE_AREA = 0 0 120 120
export CORE_AREA = 5 5 115 115
