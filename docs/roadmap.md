# OpenCompact Roadmap

The development follows the plan of the [architecture](architecture.md) (section 11). This page tracks the state of
every module; a module is done when its verification report is written and its regression is green.

## Technology readiness

Version 1.0.0 of the core is at **TRL 4** (tested on hardware in the laboratory) for the four configurations that ran on
hardware, described below. Version 1.1.0 is at TRL 3 (fully verified by simulation) for every configuration and
function: it changes the HDL of the four configurations in the predictor, and the hardware test has not been repeated
with it. The core has no flight heritage. The [TRL page](https://openspacehdl.org/trl/) explains what the levels mean
for an IP core.

### Evidence

Hardware test of the Open Space HDL reference system spfi_compress on the AMD VCK190 evaluation kit (Versal AI Core
XCVC1902), 2026-11-25, with OpenCompact 0.3.2: 23 of 23 test cases passed, with the images sent and the compressed
images received over a SpaceFibre link to a commercial SpaceFibre interface; the device image met every timing
constraint (worst negative slack 0.529 ns at the system clock of 150 MHz, which clocks the four channels). 352
compressed images of the run were decoded with the decoder of the reference model (`tools/ocp_model.py`), none left
undecoded: equal to the images sent on the three lossless channels, within the maximum error of every sample on the
near-lossless channel. In the rate test, the four channels together took 9.18 Gbit/s of samples. In the system, the
four `ocp_channel` instances use 59767 LUTs, 30125 flip-flops, 14 RAMB36 tiles, 1 URAM and 58 DSP blocks together
(10020 to 18149 LUTs per channel). The system's hardware test plan and report are the evidence; they state which
requirements of the core each test case exercised. Version 1.0.0 has the HDL of 0.3.2 unchanged (sources,
testbenches and Open Logic pin), so the evidence applies to it. Version 1.1.0 changes the HDL of the four
configurations: the field of the weight update scaling exponent rho(t) + D - Omega of the predictor has the range of its
values instead of -64 to 63 (`ocp_predictor` architecture section 6). The GHDL netlists of the four channels differ from
those of 1.0.0 in no memory and in no register bit except this field (2 bits less in each pipeline stage of the
predictor); the other differences are combinational: the identification constant of the register map, the bit positions
of the error injection, which act only while the injection inputs are '1' ('0' in the system), and the default paths of
the new options (verification reports of `ocp_core`, TC-CO-68, and `ocp_predictor`, TC-PR-43). The regression of 1.1.0
passes, but the evidence of the hardware test is for 1.0.0; the four configurations of 1.1.0 return to TRL 4 with a
hardware test of the reference system with 1.1.0.

### Scope of TRL 4

The four configurations of the system, `ocp_channel` with images of 64 x 64 samples in 48 bands, 16-bit unsigned
samples, the input adapter for Space Packet data units and the status interface: lossless with the sample-adaptive
coder in the orders BIP and BSQ, lossless with the block-adaptive coder, near-lossless with an absolute error limit
and the hybrid coder. The functions on hardware: runtime configuration and runtime parameters, lost data, reset of an
image in progress; every image equal to the model and decoded by the model decoder.

The test exercised 90 of the 143 requirements of the core on hardware (predictor 15 of 32, entropy coders 13 of 18,
core 25 of 44, channel 10 of 14, input adapter 12 of 13, status interface 15 of 17). Every requirement is verified in
simulation by the regression ([compliance matrix](compliance.md)).

### Not covered by TRL 4

These are verified by simulation only:

- configurations that the four channels do not use: other sample depths and signed samples, other numbers of
  prediction bands, custom weights and weight exponent offsets, relative and band-dependent error limits, the stride
  order, restricted codes, other block sizes and the accumulator table;
- the correction of memory errors (the system has no path to inject errors into the compressors; the error counters
  read 0 throughout the run);
- periodic error limit updating and the image error event;
- the options of `ocp_channel` for little-endian sample containers (`LittleEndian_g`) and for the image framing by
  the sample count (`UseEndMark_g` false), and the image flag of double memory errors (`EccImageError_g`);
- the requirements of the package.

### Verification by simulation

The core compresses the test images of 38 configurations, which cover every option of CCSDS 123.0-B-2, and of 24 random
configurations identically to the CNES reference software, in GHDL and in QuestaSim, at up to one sample per clock
cycle, and reproduces the compressed images of 300 vectors of the CCSDS test data set; the tests of a release add an
image of 512 bands in BSQ order. Unit testbenches verify the
predictor, the entropy coders and the bit packer; error injection reaches every memory; resets at random times are
followed by correct images; images with an early or a missing image end marker are flagged and followed by correct
images (image framing); with the runtime configuration and the runtime parameters, sequences of images with their own
dimensions, error limit values and parameters equal the reference model; code coverage is closed or justified
([coverage](coverage.md)). Synthesis, place and route of the core alone at 100 MHz on PolarFire for eleven
configurations are in the [user guide](user_guide.md#8-resources-and-performance).

### Next level

| Next level | What is needed | State |
| --- | --- | --- |
| TRL 4 for 1.1.0 | Hardware test of spfi_compress with OpenCompact 1.1.0 (the test plan of the 1.0.0 run) | Open |
| TRL 5 | Radiation-tolerant target FPGA; single-event effects test (heavy-ion or proton beam) with the core in operation that confirms the single-event mitigation (ECC of the memories, TMR, safe state machines) and quantifies the error rates (ECSS-E-HB-11A, Annex B, Table B-1); operation over the temperature range | Open |

A configuration outside the scope of TRL 4 reaches TRL 4 through the hardware test of a reference system that uses it.

## Modules

| Module | Blocks (architecture section 7) | Status |
| --- | --- | --- |
| `ocp_pkg` | PK-1, PK-2 (common definitions, low-entropy code tables) | Verified: tables checked against the standard, used by all testbenches |
| `ocp_predictor` | PR-1 to PR-6 (predictor, quantizer, mapper) | Verified: unit testbench against the reference model and the throughput model |
| `ocp_entropy_coder` | EC-1 to EC-3 (sample-adaptive, hybrid, block-adaptive coder) | Verified: unit testbench and core testbench against the CNES reference software |
| `ocp_core` | CO-1 to CO-4 (header, bit packer, image sequencing, image framing) | Verified: core testbench against the CNES reference software and the CCSDS test data set, error injection, resets, early and missing image end markers; unit testbench of the bit packer |

## Open items

| Item | State |
| --- | --- |
| Throughput | One sample per clock cycle in BI order with enough bands, with the speculative weight loop (BSQ, BIL; C <= 3) and in stride order (BIP, near-lossless); the entropy coders take one item per cycle ([user guide](user_guide.md#8-resources-and-performance)). Open: BIL input with encoding in BI order with several bands (a buffer of some lines) for configurations with more than three local differences; more than one sample per clock cycle (several datapaths for the bands of a pixel, or several cores on parts of an image) |
| CCSDS test data set in CI | The data set carries no licence statement and is not part of the repository; `tools/ocp_testvectors.py` prepares a selection locally and the regression runs it with `OCP_TESTVECTORS` |
| Scrubbing of the memories | The memories correct single errors on every read; an upset in a word that is not read again in the image is overwritten by the next image. Scrubbing of the memories during an image is open |
| Run-time configuration | Image dimensions and band-independent error limit values per image (`RuntimeConfig_g`, registers of `ocp_mib`; [user guide](user_guide.md#44-runtime-configuration)) and the scalar parameters per image (`RuntimeParams_g`: user-defined data, M, the weight update and the entropy coder parameters). Open: the per-band tables at run time with table memories and a header serializer (error limits, damping, offset, accumulator initialisation, weight initialisation and exponent offsets); candidates for that step: periodic error limit updating with the runtime configuration, supplementary information tables, the initial accumulators of the hybrid coder taken from the final accumulators of the image before. Investigate a stride order for runtime dimensions (with the runtime configuration the predictor does not use the stride order, so near-lossless BIP configurations run at the pipeline rate) |
| Fidelity method at run time | With the runtime configuration an image with the error limit value 0 is reconstructed exactly ([user guide](user_guide.md#44-runtime-configuration)), and its body equals the lossless body. Open: the quantizer fidelity control method per image (lossless, or the absolute or relative limits that `Fidelity_g` provides) as a runtime parameter: the predictor needs no change (the limit values 0 for the methods not in use), the header generator omits the Quantization subpart and the blocks of the methods not in use per image, so the header length varies from image to image |
| External memory for large images in BSQ order | Open: BSQ order keeps the local differences of a band in an internal memory of NX NY words |
| Predictor at the widest generic corner | Since 1.1.0 c11 of `tools/ocp_configs.py` (D = 32, Omega = 19, P = 15, R = 64) needs 27902 LUTs on PolarFire in synthesis (38695 with 0.3.2 to 1.0.0): the weight update scaling exponent has the range of its values. Open: it reaches 79 MHz after place and route, every other configuration of the user guide 100 MHz ([user guide](user_guide.md#82-resources)); the clock frequency of the predictor for this corner; the other rows of the resource table of the user guide with version 1.1.0 (measured with 0.3.0) and the fit of the estimate to them |
| Synthesis and timing on a radiation-tolerant target (RTG4, RT PolarFire, NG-Ultra, Versal XQR) | Open; on PolarFire every measured configuration except one with D = 32 reaches 100 MHz after place and route ([user guide](user_guide.md#8-resources-and-performance)) |
