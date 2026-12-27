# Simulation adapters (planned)

Verilator is the preferred RTL backend; Icarus is an alternative.
The existing `chip backend` registry covers implementation stages only:
generic simulator adapters, waveform inspection/export, and a separate
SDF timing-simulation contract must be designed and tested before registration.
This directory is the intended location for those adapters.
