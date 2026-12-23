# results/

Measured data only. Every file here must be produced by a committed script, and
docs/README/PRs must cite the file a number came from. Predictions never go here
unless the file name says `predicted`.

## Layout

- `latency/`       measured fill/drain and per-tile cycles
- `synth/`         Yosys/nextpnr reports and summary JSON
- `verification/`  random-campaign summaries: count, seeds, failures
- `perf/`          cycles and utilization per GEMM shape and tile order
- `scalesim/`      SCALE-Sim configs, inputs and outputs
- `asic/`          LibreLane SKY130 summaries

File names carry the commit that produced them. Those commits are in the private
development repository, not in the public history; the full list with scripts is
in `docs/RESULTS.md`.

## Which file backs which README number

| README number | File |
| --- | --- |
| Cycles, utilization, loop orders, 16 / 16 cycle-model match | `results/perf/be6f466.csv` (`cycles_total`, `utilization`, `weight_bytes`, `predicted_cycles`) |
| First version, before double buffering | `results/perf/f5c0a0c.csv` |
| 1,000 random matrix multiplies, 0 mismatches | `results/verification/campaign_cd2849e.json` (`gemms`, `failures`); earlier campaigns: `results/verification/campaign_3dbf80b.json`, `results/verification/campaign_126930e.json` |
| FPGA, full accelerator, 92.89 MHz | `results/synth/sa_top_S8_ebfc542.json` |
| FPGA, one processing element and the 8 × 8 array | `results/synth/sa_pe_S0_c64045a.json`, `results/synth/sa_array_S8_c64045a.json` |
| ASIC run 4: 1.053 mm², 15 ns, 12,787 max-slew violations | `results/asic/sa_array_S8_0d8ca14_15ns_io30.json` (`area_um2`, `signoff`) |
| ASIC run 8: 91 max-slew violations, setup −0.453 ns | `results/asic/sa_array_S8_bbe0222_15ns_io30_nox1_margin_grttiming.json` |

The other files are earlier or failed runs, kept on purpose. `docs/PPA.md` lists
every ASIC run with its outcome.

CSV schemas are defined in `docs/BRIEF.md` section 9.
