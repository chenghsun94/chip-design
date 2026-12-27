# Repository-owned example; paths are relative to this config, not ORFS.
export DESIGN_NAME = counter
export DESIGN_NICKNAME = counter
export PLATFORM = sky130hd
COUNTER_HOME := $(abspath $(dir $(DESIGN_CONFIG))/..)
export VERILOG_FILES = $(COUNTER_HOME)/rtl/counter.v
export SDC_FILE = $(COUNTER_HOME)/constraints/counter.sdc
export DIE_AREA = 0 0 60 60
export CORE_AREA = 5 5 55 55
