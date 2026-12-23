# scripts/synth/

FPGA synthesis flow (Yosys + nextpnr) for a Lattice ECP5 LFE5U-85F (decisions
D-006, D-020). Outputs a summary JSON (LUTs, FFs, DSPs, BRAM, Fmax) plus raw
reports into `results/synth/`.
