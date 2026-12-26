# SysArray: a tiling compiler, cycle model and verified RTL for an int8 systolic array

[![CI](https://github.com/Fe3w/systolic-array-gemm-accelerator/actions/workflows/ci.yml/badge.svg)](https://github.com/Fe3w/systolic-array-gemm-accelerator/actions/workflows/ci.yml)

SysArray takes an int8 matrix multiply of any size (M × N × K) and:

1. **compiles** it, in Python, into load, compute and store commands for an
   8 × 8 weight-stationary systolic array (the same dataflow as the matrix
   unit in Google's first TPU);
2. **predicts** its cycle count from those commands, without running the RTL;
3. **runs** it on the SystemVerilog design in simulation, and checks the
   result bit for bit against NumPy and the cycle count against the prediction.

<p align="center"><a href="https://abhishek--singh.pages.dev/projects/systolic-array-accelerator/#animation"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/array-dark.webp"><img src="docs/img/array.webp" width="560" alt="A 4 by 4 systolic array, cycle by cycle: weights stay in the cells, inputs move right, each row one cycle later, sums move down, and 16 results are ready after 16 cycles"></picture></a></p>
<p align="center"><sub>A 4 × 4 array with small numbers and the timing of <code>rtl/array/sa_array.sv</code>.
<a href="https://abhishek--singh.pages.dev/projects/systolic-array-accelerator/#animation">Project page with the running animation</a> ·
<a href="docs/img/tile_s4.gif">Recording from the RTL simulation</a></sub></p>

<a href="docs/img/flow.svg"><picture><source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/img/flow-tall-dark.svg"><source media="(max-width: 700px)" srcset="docs/img/flow-tall.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/img/flow-dark.svg"><img src="docs/img/flow.svg" width="100%" alt="The compiler turns a matrix multiply into commands. The SystemVerilog design runs them in simulation. The result is compared bit for bit with NumPy, and the cycle count with the prediction of the cycle model."></picture></a>

## Results

| Part | Result | Data |
| --- | --- | --- |
| **Scheduling** (compiler and controller) | overlapping loads with compute (double buffering) raises utilization of the 64 multiply-add units from 0.43–0.45 to **0.78–0.82** on BERT and ResNet-50 3×3 layer shapes, up to **1.8× fewer cycles** | [before](results/perf/f5c0a0c.csv), [after](results/perf/be6f466.csv) |
| **Loop order** (compiler) | reusing each weight tile moves **2–4× less weight data** than reloading it for every block of inputs (three shapes, 64-row blocks) | [perf CSV](results/perf/be6f466.csv) |
| **Cycle model** | equals the RTL cycle counters in **16 / 16** benchmark runs. It mirrors the controller's schedule and assumes memory that never stalls | [perf CSV](results/perf/be6f466.csv) |
| **Verification** | **1,000 random matrix multiplies** in one simulation campaign, 0 mismatches against NumPy, plus corner cases | [campaign JSON](results/verification/campaign_cd2849e.json) |
| **FPGA estimate** | full accelerator at **92.89 MHz** on a Lattice ECP5, from place-and-route timing; not run on a board | [synthesis JSON](results/synth/sa_top_S8_ebfc542.json) |
| **ASIC estimate** | the 8 × 8 array alone, placed and routed for SkyWater SKY130: **1.053 mm²** core at a 15 ns clock. Not fabricated, and not signed off: **12,787 max-slew violations** remain | [place-and-route JSON](results/asic/sa_array_S8_0d8ca14_15ns_io30.json) |

All cycle counts come from RTL simulation (Verilator) with an ideal memory:
fixed latency, 8 bytes per cycle.

## Try it in 2 minutes (no hardware tools)

Needs Python 3.10+ only:

```bash
python3 -m pip install numpy pytest
python3 -m pytest compiler -q      # compiler, cycle model and NumPy reference
make compile M=128 N=768 K=768     # compile a BERT projection and predict its cycles
```

The last command writes the command stream to `build/` and predicts 1,516,071
cycles, the number the RTL measured for that shape
([perf CSV](results/perf/be6f466.csv), row `bert_proj`).

To run the RTL as well you need Verilator 5.036 or newer (Ubuntu 24.04 ships
5.020). Follow [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md), then:

```bash
make check lint test    # all Python and RTL tests
make demo               # one 128 × 64 × 768 multiply on the RTL, checked against NumPy and the prediction
```

## The compiler

The compiler splits a matrix multiply into 8 × 8 weight tiles and blocks of
input rows, pads the edges, and emits four commands: `LOAD_W`, `LOAD_A`,
`COMPUTE` and `STORE`. Two of its choices decide most of the speed.

**Scheduling.** The input buffer is split into two halves by a compiler
convention. The compiler alternates between them and moves each load ahead of
the commands before it, so the next block of inputs loads while the current one
is being computed. The controller was extended to run the two at the same time.

**Loop order.** Keeping each weight tile in the array and streaming all inputs
through it (order A) beats reloading the weights for every block of inputs
(order B):

| Layer (64-row blocks) | Order A utilization | Order B utilization | Order B weight traffic |
| --- | --- | --- | --- |
| 256 × 256 × 256 | **0.745** | 0.618 | 4.0× of A |
| BERT projection | **0.742** | 0.654 | 2.0× of A |
| ResNet-50 1×1 | **0.579** | 0.497 | 3.8× of A |

## The cycle model

`compiler/sysarray/predict.py` replays the controller's timing rules on the
command stream. It matches the RTL exactly because it mirrors that schedule,
and it was updated whenever the controller's timing changed. So 16 / 16 shows
that the model and the RTL agree, not that it would predict a real
system: DRAM stalls are not modelled, and with stalls the hardware is slower
than predicted.

It is useful for two things: comparing tile sizes and loop orders in
milliseconds instead of simulating them, and catching timing bugs, because any
unplanned extra cycle in the RTL makes a test fail.

## Architecture

<a href="docs/img/architecture.svg"><picture><source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/img/architecture-tall-dark.svg"><source media="(max-width: 700px)" srcset="docs/img/architecture-tall.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/img/architecture-dark.svg"><img src="docs/img/architecture.svg" width="100%" alt="A Python compiler sends load, compute and store commands to a controller. The controller starts the DMA and the array. The DMA loads weights and inputs from memory into two buffers, the 64 processing elements multiply and add, an accumulator collects int32 sums, and the DMA stores the result."></picture></a>

- The **compiler** turns a matrix multiply into four simple commands:
  load weights, load inputs, compute, store.
- The **controller** runs them, keeping the DMA and the array busy at the
  same time.
- Each of the **64 processing elements** holds one weight, multiplies it by
  the input passing through, and passes the running sum down to the
  **accumulator**.
- The **input buffer has two halves** (ping-pong): the next block of data
  loads while the current one is being computed.

## Performance

![Utilization, first version vs double buffering](docs/img/utilization_before_after.png)

The first version did one thing at a time: load, compute, store. Overlapping
the next load with the current compute (double buffering) almost doubled the
useful work per cycle. The black marks are the cycle model's predictions.

| Layer | Size (M × N × K) | Cycles | Utilization |
| --- | --- | --- | --- |
| 256³ square | 256 × 256 × 256 | 335,463 | 0.781 |
| BERT projection | 128 × 768 × 768 | 1,516,071 | 0.778 |
| BERT FFN down | 128 × 768 × 3072 | 5,912,103 | 0.798 |
| BERT FFN up | 128 × 3072 × 768 | 6,063,879 | 0.778 |
| ResNet-50 3×3 | 3136 × 64 × 576 | 2,195,807 | 0.823 |
| ResNet-50 1×1 | 3136 × 256 × 64 | 1,338,343 | 0.600 |

Cycle counters of the RTL in simulation (`results/perf/be6f466.csv`), at the
default block size. The cycle model gives the same counts.

<p align="center">
  <img src="docs/img/roofline_before_after.png" width="100%" alt="Roofline before and after double buffering">
</p>
<p align="center"><sub>Roofline: the array peaks at 64 multiply-adds per cycle and the DMA moves 8 bytes per cycle.
Each dashed arrow goes from the first version (hollow marker, f5c0a0c) to the double-buffered design (filled, be6f466).
The BERT and ResNet-50 layers move up close to their roofs.</sub></p>

More detail: [Performance deep dive](docs/PERFORMANCE.md)

## How data moves through the array

The animation at the top of this page shows this cycle by cycle.

Each input row enters one cycle later than the row above it (the *skew*), so
every number meets the right partial sum at the right time. A finished row of
results leaves 2 × 8 = 16 cycles after its inputs enter.

![Weight-stationary dataflow, S = 4](docs/img/dataflow_s4.png)

The same tile as signal traces from the simulation:

![One tile at S = 4, signal traces](docs/img/tile_s4.png)

## Verification

![GTKWave view of one tile](docs/img/waves_tile_s4.png)

- Every block got a spec and a cocotb test **before** its RTL was written.
- **NumPy** is the reference: every result is compared bit for bit.
- **1,000 random matrix multiplies** in one campaign (random sizes up to
  35 × 35 × 35, both loop orders, random memory delays and stalls), plus corner
  cases (all −128, all 127, int32 overflow). 0 mismatches in each of the three
  recorded campaigns (`results/verification/`).
- The large BERT and ResNet-50 shapes are checked against NumPy in the
  benchmark runs.
- All **16 command pairs** tested back to back.
- Random seeds are logged so any failure can be replayed; CI runs lint and
  all tests on every push.

More detail: [Verification](docs/VERIFICATION.md) ·
[How to read the waveforms](docs/waveforms/README.md)

## Hardware cost

These are tool estimates after place-and-route. The design has not been run on
an FPGA board, and no chip was made.

**FPGA** (Lattice ECP5 LFE5U-85F, Yosys + nextpnr)

| Block | Fmax | DSP | Flip-flops | LUT4 | Block RAM |
| --- | --- | --- | --- | --- | --- |
| One processing element | 191.13 MHz | 1 | 49 | 1 | 0 |
| 8 × 8 array | 112.99 MHz | 64 | 3,896 | 15 | 0 |
| Full accelerator | **92.89 MHz** | 64 | 7,301 | 2,728 | 10 |

**ASIC** (SkyWater SKY130, LibreLane), the 8 × 8 array only, without buffers,
DMA or controller:

| Run | Clock | Core area | Setup and hold | DRC / LVS / antenna | Max-slew violations |
| --- | --- | --- | --- | --- | --- |
| [Run 4](results/asic/sa_array_S8_0d8ca14_15ns_io30.json) | 15 ns | 1.053 mm² | met at all nine corners | 0 / 0 / 0 | **12,787** |
| [Run 8](results/asic/sa_array_S8_bbe0222_15ns_io30_nox1_margin_grttiming.json), after slew repair | 15 ns | 1.053 mm² | setup fails by 0.453 ns at the slow corner | 0 / 0 / 0 | **91** |

No run is clean on both timing and slew yet, so neither counts as a finished
sign-off. The core area is set by a 40 % target utilization; the standard cells
themselves take 0.509 mm² in run 4.

More detail: [FPGA and ASIC results](docs/PPA.md)

## Key design choices

- **Weight-stationary dataflow:** each weight stays in place and is reused by
  every input row, which cuts weight traffic.
- **Double buffering through the compiler:** a buffer convention and a
  smarter controller instead of new hardware in every PE, so the verified
  array stayed untouched.
- **Safety checks kept:** reading never-written memory is caught in
  hardware. It first cost clock speed; a two-cycle check brought the full
  design to 92.89 MHz for one extra cycle per command.

All decisions, with alternatives and trade-offs: [DECISIONS.md](docs/DECISIONS.md)

## Repository

| Folder | What's inside |
| --- | --- |
| `compiler/` | Python compiler, cycle model, NumPy reference |
| `rtl/` | SystemVerilog hardware |
| `tb/` | cocotb testbenches |
| `scripts/` | synthesis, ASIC flow, measurement, figures |
| `results/` | all measured data |
| `docs/` | [architecture](docs/ARCHITECTURE.md), [performance](docs/PERFORMANCE.md), [verification](docs/VERIFICATION.md), [FPGA/ASIC](docs/PPA.md), [decisions](docs/DECISIONS.md), [original brief](docs/BRIEF.md) |

**Where the numbers come from.** Every number on this page is in a file under
`results/`, written by a script in `scripts/`; [results/README.md](results/README.md)
says which file backs which number. Result files are named after the commit
that produced them. Those commits belong to the private development repository
and are not in this repository's history, which is a published snapshot.

[MIT License](LICENSE)
