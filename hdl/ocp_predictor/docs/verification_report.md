# ocp_predictor: Verification Report

## 1. Test results

Run on 2026-11-18 with GHDL 6.0.0 (mcode, in the CI of the repository), VUnit 5.0.0.dev7, UVVM (commit 4f1e13b), Open
Logic 4.8.0-ft.2: `python run.py "*predictor*" "*image_start*"`. The same tests pass in QuestaSim (Questa Pro Microchip
Edition 2024.3, time resolution 1 fs, 2026-11-18 and 2026-11-19), in one run with code coverage (the RTL changed in this
release; a run with coverage is the functional evidence and the code coverage at once); the code coverage is in
[coverage.md](../../../docs/coverage.md). The tests of the CCSDS test data set ran in GHDL 6.0.0 on 2026-11-18
(`OCP_TESTVECTORS`, selection of `tools/ocp_testvectors.py`).

| Testbench | Tests | Passed |
| --- | --- | --- |
| `ocp_predictor_tb` | 75 (62 configurations, 5 of them also with back pressure, 3 also with strong output stalls, 5 also without the speculative weight loop) | 75 |
| `ocp_predictor_tb` `test_runtime` (TC-PR-41) | 10 (rc01 to rc05, sequences of 20 images, each also with back pressure) | 10 |
| `ocp_predictor_tb` `test_runtime` (TC-PR-42) | 6 (rp01 to rp03, sequences of 21 images with their own M and weight update parameters, each also with back pressure) | 6 |
| `ocp_image_start_tb` `test_sweep` (TC-PR-40) | 14 (the latencies and flags of rc01 to rc05 and of c03, c04, c05, c28 and c30, which cover the other combinations of order, sample representatives and local sums, and of c03 without prediction bands; rp01, rp02 and c01 in lossless BIP order with every M of an image on `In_M`) | 14 |
| `ocp_predictor_tb` with the CCSDS test data set | 375 (300 test vectors, 75 of them also with back pressure) | 375 |

## 2. Summary

All test cases pass: the entropy coder input sequence of every configuration equals the sequence of the reference model,
item by item, and the predictor takes and outputs the samples of every configuration without back pressure in exactly
the clock cycles that the throughput model `tools/ocp_throughput.py` computes. Every requirement of the specification is
covered by a test case; the error injection into the memories of the predictor (PR-FT-01, PR-FT-02) runs in the core
testbench (TC-CO-37).

With the runtime configuration the entropy coder input sequence of every image of the sequences of rc01 to rc05 equals
that of the reference model, and without back pressure the input cycles and the image-start cycles equal the throughput
model with the dimensions of every image (TC-PR-41); rc02 runs without the stride order. For BI and BSQ order and every
combination of NX from 1 to 64, M from 1 to the maximum NZ and NY of 1, 2, 3 and 64, also without prediction bands
(P = 0), and at nine further points up to
65536 in every dimension (the maxima and the saturation of the factors), the image-start sequencer computes the same
issue conditions as the elaboration function for constant generics and needs the same number of cycles for every input
(TC-PR-40). Two mutations of the runtime path (NX not taken, issue distance 0) each make their test fail
([ocp_core verification report](../../ocp_core/docs/verification_report.md), section 6).

With the runtime parameters the entropy coder input sequence of every image of the sequences of rp01 to rp03 equals
that of the reference model for the M and the weight update parameters of the image, among them every bound of their
ranges, also while two images with different parameters share the pipeline; without back pressure the input cycles
and the image-start cycles equal the throughput model with the M of every image (TC-PR-42). The image-start sequencer
gives the issue conditions of the elaboration function for every M from 1 to min(`SubFrameDepth_g`, NZ) given on
`In_M` (rp01: 6674 image starts, rp02: 39698), also in lossless BIP order (c01), where the distance of the local
differences of the previous sub-frame decides with M < NZ.

The weight update scaling exponent rho(t) + D - Omega takes both ends of its range (TC-PR-43, architecture section 6):
vmin + D - Omega at t = 0 of every band, vmax + D - Omega in 27 of the 62 configurations, and -6 + D - Omega and
9 + D - Omega in the runtime parameter sequences of rp01 to rp03. The simulator checks every value against the range
of the field, so that a range narrowed by one at either end makes the test cases fail:

| Mutation | Test cases | Failed |
| --- | --- | --- |
| Lower end + 1 with constant parameters | c01, c19 `test_golden` | 2 of 2 |
| Upper end - 1 with constant parameters | c01, c19 `test_golden` | 2 of 2 |
| Lower end -5 instead of -6 with `RuntimeParams_g` | rp01, rp03 `test_runtime` | 2 of 2 |
| Upper end 8 instead of 9 with `RuntimeParams_g` | rp01, rp03 `test_runtime` | 2 of 2 |

The GHDL netlists (GHDL 6.0.0 synthesis, hierarchical) of the four `ocp_channel` instances of the reference system
spfi_compress and of c11 equal those of version 1.1.0 without the change in every entity except `ocp_predictor`, after
the normalisation of the generic hashes and the net numbers (63 to 81 entities per netlist). The netlist of
`ocp_predictor` has the same number of lines; its pipeline register is narrower by the bits of the field of
rho(t) + D - Omega (5 instead of 7 bits per pipeline stage: 30, 56, 60 and 64 bits in the four channels, 32 in c11),
and its memories are equal. The run-time fields of vmin and vmax keep their 5 bits.

Findings:

| Finding | Resolution |
| --- | --- |
| Weight increments larger than the increment register were truncated instead of saturated for non-negative exponents (uncorrelated noise, TC-PR-15) | Saturation of the increment for both exponent signs before the clipping of the weight |
| D = 32: the remainder of the division was sliced beyond its width (TC-PR-11) | Remainder resized to the width of the quantizer operands |
| GHDL synthesis stopped with an internal error on a slice with variable bounds (weight exponent offsets) | Offsets stored as an array indexed by the component |
| Pipeline: the weights were read one stage before the band of the sample was known, so the first sample of a new band used the weights of the previous band (TC-PR-01) | Weight memory addressed by the band of stage 2 |
| Threshold error sign: the thresholds overflowed the integer range for D = 32 (TC-PR-11) | Thresholds as signed vectors of the width of the local sum |
| Stride order: the context of a band was overwritten by the next column of the same band when the stride S exceeds the number of bands M (TC-PR-04, TC-PR-06) | One context entry per band and column slot of the stride period |
| Images of a few samples (CCSDS test data set, for example 2 x 1 x 15): the address of the memory of local differences of the stride order took more bits from the pixel index than the index has (simulation overflow; the memory exists in the stride order only) | Number of entries per band 1 outside the stride order; pixel index resized instead of sliced |
| Lossless compression with damping (Theta > 0, phi_z > 0; random configurations and the CCSDS test data set): the predictor took the samples as sample representatives, but with damping the representative depends on the high-resolution predicted sample also when m_z = 0 (CCSDS 4.9.2) | The shortcut applies to lossless compression without damping only; with damping the path of near-lossless compression runs with m_z = 0 |
| Speculative weight loop with gaps in the input (BIL with three columns, CCSDS test data set, and back pressure from the block-adaptive coder): a cycle without a sample keeps the fields of the previous item, so after the first sample of a run (x = 0) or after t = 1 it reloaded the weights of the band instead of passing the candidates on | A cycle without a sample always passes the candidates on; the speculative configurations also run with back pressure |
| Memory error flags were raised for reads in cycles without an item: a stale word with an error (left by the error injection, or an upset) was reported again in the next image (TC-CO-37) | A flag counts only in a cycle in which an item takes the read data |
| GHDL command of a simulation: VUnit 5.0.0.dev7 appends the generics of a test to the list of the option `ghdl.sim_flags` in place, and configurations added after the option is set share that list, so a simulation would also run with the generics of a configuration started before it. `run.py` sets the option after adding the configurations, so every configuration had its own list; QuestaSim is not affected | `run.py` copies the list per simulation and stops when a GHDL command does not carry exactly the generics of its configuration; all configurations pass with this check |
| `test_runtime` rc05: the expected input cycles included the tail of the hybrid coder, which the throughput model counts since CO-TP-01 but which the predictor testbench, without an entropy coder, does not have (1604 instead of 1371 cycles) | The predictor testbench uses the throughput model without the coder tail; the expected cycles of rc01 to rc05 equal those of the model before CO-TP-01 |
| c11 on PolarFire (Libero SoC 2025.2, Synplify Pro) with the error injection into data bits: 81192 LUTs instead of 38695. The field of rho(t) + D - Omega had the integer range -64 to 63; the shifters of the weight increments took that width unless the mapper proved the sign bit constant, which small changes elsewhere in the core decided (the error injection of any memory, or the injection bit positions alone) | The field has the range of its values (architecture section 6): c11 needs 27902 LUTs in synthesis with the error injection inputs in use and 27506 with them tied to '0', with any injection bit positions |
| With `RuntimeParams_g` the initial value of the fields of vmin and vmax (-16, the left end of -16 to 15) put rho(t) + D - Omega below its range in the first evaluation of the pipeline (bound check of the simulator, rp01 and rp03 `test_runtime`) | The fields have the range -6 to 9 of the interface (5 bits as before) |
