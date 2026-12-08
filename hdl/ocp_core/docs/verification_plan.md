# ocp_core: Verification Plan

## 1. Overview

The testbench compresses the test image of a configuration twice in a row and compares both compressed images, byte by
byte and including the last-word marker and the valid bytes of the last word, with the compressed image of the CNES
reference software (`tb/golden/<configuration>/compressed.bin`). The configurations are the 30 configurations that cover
the options of the standard, four configurations with small images for the error injection and the reset tests, two
configurations for rare paths of the speculative weight loop and of the block-adaptive coder (c35 to c37), one
configuration at the bounds of the header fields (c38) and 24 random
configurations (`r01_random` to `r24_random`, all parameters drawn in the ranges of the standard,
`tools/ocp_configs.py`). Locally the testbench also runs a selection of the CCSDS test data set
(`tools/ocp_testvectors.py`): compressed images of randomly chosen configurations whose golden data does not come from
the CNES reference software.

Two further tests run on a selection of configurations: `test_ecc` injects a single and a double bit error into every
memory of the configuration (`ErrInj_Channel`) and checks that a corrected error leaves the compressed image unchanged
and that a double error is signalled; `test_reset` resets the core at random times of an image (header, body, tail) and
checks the next image; `test_idle` runs the core without an image after the reset with the warnings of the IEEE
packages, which the other tests switch off. The testbench of the bit packer (`ocp_bit_packer_tb`) packs random codewords
of random images and checks every word (`test_random`), and packs an image of numbered bytes to show the position of
every byte in the interface word (`test_byte_order`). The core testbench checks the byte order as well: byte n of a word
in bits 8n + 7 to 8n, the valid bytes contiguous from byte 0 and all bytes valid except in the last word of an image.
The interface width changes from configuration to configuration (8, 16, 32 and 64 bits in turn; 32 bits for the
throughput configurations).

Every configuration of `test_golden`, `test_ecc` and `test_reset` runs twice: without the image framing, with random
values on `In_Last`, and with `UseInLast_g` and `In_Last` on the last sample of every image (suffix `_last`).
`test_framing` follows a plan of images with early and missing `In_Last` between correct images: an aborted image must
equal the compressed image of the samples taken, written by the reference model (`tb/golden/<config>/aborted_<n>.bin`),
and every correct image before and after an error must equal the reference. The error limit values of periodic updating
come from the same file as for the CNES encoder. After the second image the output must stay idle and no memory error
may be signalled. For the throughput configurations the testbench compares the cycles between the first and the last
accepted sample of both images with the throughput model (`tools/ocp_throughput.py`).

## 2. Test configuration

| Testbench | DUT and environment |
| --- | --- |
| `ocp_core_tb` | `ocp_core` at 100 MHz with the generics of a configuration of `tools/ocp_configs.py`; file-based source of the samples and of the error limits, sink with optional random stalls; the test sequencer runs jobs of one or several images, each image with its framing (correct, `In_Last` early at a given sample, `In_Last` missing with a given number of samples to discard), a reset aborts a job; the size of the header (`HeaderBytes_g`, from `tools/ocp_model.py`) for the checks of an aborted image |
| `ocp_bit_packer_tb` | `ocp_bit_packer` with a random source of codewords (lengths 0 to 96 bits) and a sink that builds the expected words from the same random sequence; in `test_byte_order` a source of 8-bit codewords with the values 1, 2, 3, ... |

Every configuration is a VUnit configuration of the test `test_golden`; four configurations also run with 30 % input
gaps and 60 % output stalls (suffix `_bp`), as does every third random configuration. `test_ecc` and `test_reset` run
on the configurations of `ECC` and `RESET` in `hdl/ocp_core/tb/vunit_config.py`; together the configurations of `ECC`
have all 14 memories of the core. The test vectors of the CCSDS test data set run when `OCP_TESTVECTORS` names a
directory prepared by `tools/ocp_testvectors.py` (not in CI). The configurations with large image dimensions (`LARGE`
of `tools/ocp_configs.py`) run when `OCP_LARGE` is set: in the CI job `ghdl-large` of a release (pull requests to
`main`, `main` itself, a manual run), not in the regression of every change. Simulators: GHDL and QuestaSim.

### 2a. Runtime configurations

| Configuration | Maxima NX, NY, NZ | Order, coder | Fidelity |
| --- | --- | --- | --- |
| rc01 | 16, 12, 8 | BI with M = 1, sample-adaptive | lossless |
| rc02 | 12, 8, 10 | BI with M = NZ, hybrid | absolute (DA = 6), P = 3 |
| rc03 | 10, 10, 6 | BSQ, block-adaptive | relative (DR = 8) |
| rc04 | 16, 8, 12 | BI with M = 4, sample-adaptive | absolute and relative |
| rc05 | 8, 8, 5 | BSQ, reduced prediction, column-oriented local sums, hybrid | lossless (NX = 1 allowed) |

The configurations are defined in `tools/ocp_configs.py`; `tools/golden.py` writes the golden data of every image
of the seeded sequence with `ocp_model`.

### 2b. Runtime parameter configurations

`RuntimeParams_g` true, one configuration per entropy coder; the generics that are maxima of a parameter are at the
top of their ranges, so that every value of the ranges of CO-RP-02 can occur.

| Configuration | Based on | Order, coder | Maxima of the parameters |
| --- | --- | --- | --- |
| rp01 | rc04 | BI, sample-adaptive (Umax, gamma0, gamma\*, K) | M up to 4, gamma\* up to 11 |
| rp02 | rc02 | BI, hybrid (Umax, gamma0, gamma\*); one initial accumulator of 40000 raises the lower bound of gamma0 to 2 | M up to NZ, gamma\* up to 11 |
| rp03 | rc03 | BSQ, block-adaptive (r); constant bands, so that runs of all-zeros blocks end at the reference sample interval | r up to 4096 |
| rp04 | rq06 | BSQ, hybrid; 128 bands and flat images, so that the tail of an image (one accumulator per band) is longer than the codeword buffers (TC-CO-61 only) | gamma\* up to 11 |
| rp05 | rp03 | BSQ, block-adaptive with blocks of 8 samples: images of up to 75 blocks, so that a segment of 64 blocks ends within the reference sample interval of an image (TC-CO-59 only) | r up to 4096 |
| rp06 | rp01 | BI, sample-adaptive with band-varying accumulator initialisation values: K is not a runtime parameter, the header carries 15, and an image of NZ bands uses the first NZ values of `AccuInit_g` (TC-CO-59 only) | M up to 4, gamma\* up to 11 |

Every image of a sequence draws the user-defined data, the weight update parameters and the parameters of its coder
(seeded): the first image takes every parameter at the high bound of its range, the second at the low bound, the
others random values, in rp03 r up to twice the blocks of the image in half of them; a last image of the maximum
dimensions has log2 t_inc 4 and vmin = vmax = -6, so that the weight update scaling exponent reaches the vmax of the
image from t = NX + 16 on, and r = 2 (in rp05 r = 4096: like the first image, 75 blocks in one reference sample
interval). The inputs of
parameters not in use carry random values. The dimensions and error limit values vary as in section 2a. The golden
data (`python tools/golden.py --runtime rp01_bi_m4_sample rp02_bi_mnz_hybrid rp03_bsq_block
rp04_bsq_column_hybrid_nz128 rp05_bsq_block_j8 rp06_bi_sample_kvar`) holds per image the driven and the taken values
of the configuration and of the parameters.

## 3. Test cases

| Test ID | Description | Requirements |
| --- | --- | --- |
| `test_golden` c01_lossless_bip (TC-CO-01) | Lossless, BIP, sample-adaptive coder, B = 4 | CO-IF-01, CO-IF-02, CO-IF-03, CO-HD-01, CO-HD-02, CO-HD-04, CO-HD-07, CO-PK-01, CO-PK-02, CO-PK-03, EC-IF-01, EC-SA-01, EC-SA-02, EC-SA-03, EC-FT-01 |
| `test_golden` c02_lossless_bil_column (TC-CO-02) | BIL, accumulator initialisation table in the header, B = 2 | CO-HD-02, CO-HD-07, CO-PK-02, EC-SA-02 |
| `test_golden` c03_lossless_bsq_narrow (TC-CO-03) | BSQ (no sub-frame depth), weight exponent offset table in the header, B = 1 | CO-HD-02, CO-HD-04, EC-SA-01 |
| `test_golden` c04_near_abs_hybrid (TC-CO-04) | Quantization subpart with a band-independent absolute limit, sample representative subpart with fixed damping and offset, hybrid coder metadata, B = 8 | CO-HD-05, CO-HD-06, CO-HD-07, CO-PK-02, EC-HY-01, EC-HY-02, EC-HY-03, EC-HY-04 |
| `test_golden` c05_near_rel_bi4_signed (TC-CO-05) | Signed samples, band-dependent relative limits in the header, hybrid coder, B = 3 | CO-HD-02, CO-HD-05, CO-PK-02, EC-HY-01, EC-HY-02, EC-HY-03, EC-HY-04 |
| `test_golden` c06_near_both_block (TC-CO-06) | Absolute and relative limit blocks, damping and offset tables, block-adaptive coder metadata, B = 2 | CO-HD-05, CO-HD-06, CO-HD-07, EC-BA-01, EC-BA-02, EC-BA-03 |
| `test_golden` c07_lossless_block_bsq (TC-CO-07) | Block-adaptive coder, J = 64, zero blocks, remainder of segment | EC-BA-01, EC-BA-02, EC-BA-03 |
| `test_golden` c08_restricted_d4 (TC-CO-08) | D = 4, restricted code options, J = 8 | CO-HD-07, EC-BA-01, EC-BA-03 |
| `test_golden` c09_custom_weights (TC-CO-09) | Weight initialisation table in the header, weight exponent offsets not in the header | CO-HD-04 |
| `test_golden` c10_periodic_limits (TC-CO-10) | Periodic error limit updating: error limit update period block, limit blocks without values, limits in the body | CO-IF-01, CO-HD-05, EC-IF-02 |
| `test_golden` c11_wide_d32 (TC-CO-11) | D = 32 (large dynamic range flag), B = 8 | CO-HD-02, CO-PK-02, EC-SA-01 |
| `test_golden` c12_single_column (TC-CO-12) | NX = 1 | CO-HD-02 |
| `test_golden` c13_single_band_hybrid (TC-CO-13) | NZ = 1, hybrid coder on a low-entropy image | EC-HY-03, EC-HY-04 |
| `test_golden` c14_supplementary_tables (TC-CO-14) | Four supplementary information tables, user-defined data | CO-HD-03 |
| `test_golden` c15_noise_escape (TC-CO-15) | Escape codewords of the sample-adaptive coder | EC-SA-01, EC-SA-03 |
| `test_golden` c16_hybrid_low_entropy (TC-CO-16) | Hybrid coder with all 16 low-entropy codes, escape symbols and flush words of many active prefixes | CO-HD-05, EC-HY-01, EC-HY-02, EC-HY-03, EC-HY-04 |
| `test_golden` c17_block_zero_runs (TC-CO-17) | Block-adaptive coder: runs of all-zeros blocks up to a full segment, remainder of segment, reference interval of 70 blocks | EC-BA-01, EC-BA-02, EC-BA-03 |
| `test_golden` c18_block_d24_mixed (TC-CO-18) | Block-adaptive coder with D = 24: 5-bit option identifiers, no-compression option, split-sample options up to k = 22, J = 32 | CO-HD-02, EC-BA-01, EC-BA-03 |
| `test_golden` c19_block_restricted_d2 (TC-CO-19) | D = 2, restricted set of code options (1-bit identifiers), periodic error limits in the block-adaptive coder input | CO-IF-01, CO-HD-05, EC-BA-01, EC-BA-03 |
| `test_golden` c20_hybrid_d28 (TC-CO-20) | Hybrid coder with D = 28 and gamma0 = 5: initial accumulators up to 2^33 - 1, 40-bit final accumulators in the tail, B = 5 | CO-HD-02, CO-PK-02, EC-HY-01, EC-HY-02, EC-HY-04 |
| `test_golden` c21_sample_periodic (TC-CO-21) | Sample-adaptive coder with periodic error limits in the body: error limit update period block, limit blocks without values | CO-IF-01, CO-HD-05, EC-IF-02, EC-SA-03 |
| `test_golden` c22_single_pixel_hybrid (TC-CO-22) | Image of one pixel per band with the hybrid coder: uncoded samples only, tail with the initial accumulators | CO-HD-02, CO-PK-02, EC-HY-02, EC-HY-04 |
| `test_golden` c23_extreme_weights (TC-CO-23) | D = 3, Omega = 19, weight exponent offset table with -6 | CO-HD-04, EC-SA-01, EC-SA-03 |
| `test_golden` c24_reduced_p0 (TC-CO-24) | Reduced prediction with P = 0, block-adaptive coder with J = 8 and r = 16 | CO-HD-04, EC-BA-01, EC-BA-03 |
| `test_golden` c25_tp_bsq_lossless (TC-CO-25) | Throughput: BSQ with the sample-adaptive coder, one sample per cycle over two images | CO-TP-01, EC-TP-01 |
| `test_golden` c26_tp_bil_near_abs (TC-CO-26) | Throughput: BIL with the hybrid coder, one sample per cycle over two images including the tail | CO-TP-01, EC-TP-01, EC-HY-04 |
| `test_golden` c27_tp_bip_full (TC-CO-27) | Throughput: BIP with the block-adaptive coder (J = 16), one sample per cycle over two images | CO-TP-01, EC-TP-01, EC-BA-03 |
| `test_golden` c28_tp_bsq_near_abs (TC-CO-28) | Throughput: BSQ near-lossless with the sample-adaptive coder, one sample per cycle over two images | CO-TP-01, EC-TP-01 |
| `test_golden` c29_tp_bip_near_stride (TC-CO-29) | Stride order of the predictor with the sample-adaptive coder, two images | CO-PK-03, EC-SA-01 |
| `test_golden` c30_tp_bip_both_stride (TC-CO-30) | Stride order with absolute and relative error limits and the hybrid coder, two images | CO-HD-05, EC-HY-01, EC-HY-04 |
| `test_golden` c01_lossless_bip_bp (TC-CO-31) | As TC-CO-01 with input gaps and output stalls | CO-IF-01, CO-IF-02, CO-PK-03 |
| `test_golden` c04_near_abs_hybrid_bp (TC-CO-32) | As TC-CO-04 with input gaps and output stalls | CO-IF-02, CO-PK-03 |
| `test_golden` c06_near_both_block_bp (TC-CO-33) | As TC-CO-06 with input gaps and output stalls | CO-IF-02, CO-PK-03 |
| `test_golden` c10_periodic_limits_bp (TC-CO-34) | As TC-CO-10 with input gaps and output stalls | CO-IF-01, CO-IF-02, CO-PK-03, EC-IF-02 |
| `test_golden` r01_random to r24_random (TC-CO-35) | Random configurations: images of 1 to 480 samples (also NX, NY or NZ of 1), D from 2 to 32, signed and unsigned, BSQ and BI with random M, B from 1 to 8, P from 0 to 15, both prediction modes, all local sums, Omega from 4 to 19, R from its minimum to 64, weight exponent offsets and custom weights in or outside the header, all fidelity modes with band-dependent or band-independent limits and periodic updating, sample representatives with damping and offset tables, all coders with random parameters, supplementary information tables of all types; every third with back pressure | CO-IF-01, CO-IF-02, CO-HD-01 to CO-HD-07, CO-PK-01 to CO-PK-03, EC-IF-01, EC-IF-02, EC-SA-01 to EC-SA-03, EC-HY-01 to EC-HY-04, EC-BA-01 to EC-BA-03 |
| `test_golden` tv_<number> (TC-CO-36) | CCSDS test data set (local): 300 test vectors of up to 4096 samples, selected to cover the parameter values of the data set (`tools/ocp_testvectors.py`), every fourth with back pressure | CO-IF-01, CO-IF-02, CO-HD-01 to CO-HD-07, CO-PK-01 to CO-PK-03, EC-IF-01, EC-SA-01 to EC-SA-03, EC-HY-01 to EC-HY-04, EC-BA-01 to EC-BA-03 |
| `test_ecc` c31, c32, c33, c34 (TC-CO-37) | For every memory of the configuration: a single bit error injected into its first write leaves the compressed image unchanged and is signalled on `Ecc_Sec`; a double bit error is signalled on `Ecc_Ded`; after a reset the next image is correct and free of errors | CO-IF-03, CO-IF-04, CO-RS-01, PR-FT-01, PR-FT-02, EC-FT-01, EC-FT-02 |
| `test_reset` c22, c31, c32, c33, c34 (TC-CO-38) | Eight resets at random times of an image (header, body, tail of the hybrid coder, end of the image), each followed by a correct image; 10 % input gaps and 20 % output stalls | CO-RS-01, CO-PK-03 |
| `test_random` ocp_bit_packer_tb w8_b1 to w64_b8 (TC-CO-39) | Bit packer with interface widths of 8, 16, 32 and 64 bits and output word sizes from 1 to 8 bytes: 50 random images of up to 40 codewords of 0 to 96 bits; data, valid bytes and last flag of every word | CO-IF-02, CO-PK-02, CO-TP-01 |
| `test_random` ocp_bit_packer_tb w8_b1_bp to w64_b8_bp (TC-CO-40) | As TC-CO-39 with 20 % source gaps and 50 % sink stalls | CO-IF-02, CO-PK-02 |
| `test_random` ocp_bit_packer_tb w8_b1_small to w64_b8_small (TC-CO-41) | 200 images of up to three codewords with 80 % sink stalls: several image ends queued in the packer | CO-IF-02, CO-PK-02, CO-PK-03 |
| `test_golden` c31_small_bi_periodic_abs to c34_small_bsq_lossless (TC-CO-42) | Small images of 120 to 144 samples: BI order with M = 2 and periodic band-dependent absolute limits (sample-adaptive coder), BIP with periodic band-dependent relative limits (hybrid coder), stride order (block-adaptive coder), BSQ lossless with full prediction | CO-IF-01, CO-HD-05, CO-PK-02, EC-IF-02 |
| `test_golden` c22_single_pixel_hybrid_seq, c31_small_bi_periodic_abs_seq, c34_small_bsq_lossless_seq (TC-CO-43) | Ten images in a row with 70 % output stalls: several images wait for their header while the bit packer takes the body of an earlier image, and an image starts in the cycle in which the header of a waiting image starts | CO-IF-01, CO-PK-03 |
| `test_golden` c35_small_bil_periodic_spec, c36_block_j64_spikes, c37_block_d32_custom (TC-CO-44) | BIL order with periodic updating of band-dependent absolute error limits every row and reduced prediction with narrow neighbour-oriented local sums: the error limit values pass the speculative weight loop; block-adaptive coder with J = 64 on constant bands with spikes: two fundamental sequence codewords that do not fit into one codeword together, a run of all-zeros blocks before the last block of the image; block-adaptive coder with D = 32 on noise: split-sample options with k >= 25, custom weight initialization with Q = Omega + 3 | CO-IF-01, CO-HD-04, CO-HD-05, EC-BA-01, EC-BA-03 |
| `test_byte_order` ocp_bit_packer_tb w8_b1, w16_b1, w32_b1, w64_b1, w32_b3 (TC-CO-45) | One image of 2 `OutWidth_g` / 8 - 1 numbered bytes (1, 2, 3, ...) as 8-bit codewords, at every interface width; with B = 3 the last word holds a fill byte only: byte n of every word in `Out_Data` bits 8n + 7 to 8n (for 32 bits the words x"04030201", x"00070605"), `Out_Keep` contiguous from byte 0 in the last word, all bytes valid in the others | CO-IF-02, CO-PK-02 |
| `test_golden`, `test_ecc`, `test_reset` with the suffix `_last` (TC-CO-46) | Every configuration of TC-CO-01 to TC-CO-44 and TC-CO-48 again with `UseInLast_g` and `In_Last` on the last sample of every image: the same compressed images, `Out_Error` '0' on every word and no `Ev_ImageError`; without `UseInLast_g` the source drives random values on `In_Last` and `In_Error` | CO-FR-01, CO-FR-02, CO-FR-05, CO-FR-06 |
| `test_framing` (TC-CO-47) | Eleven images back to back: correct images and images with `In_Last` on the first sample, in the middle of the image, on the last sample but one and on a seeded sample, and with `In_Last` missing (complete compressed image with `Out_Error`, then a random number of samples or one sample up to the next `In_Last`, each taken in the cycle it is offered). Then aborted images back to back at every abort position of the configuration (`AbortPos_g`: the first sample, the middle, the last sample but one, a seeded sample and, in BI order, the last band of the first pixel, the first band of the second pixel, the last band of the last pixel but one and the middle band of the middle pixel: the classes of the slot window of the stride order), followed by a correct image. Every aborted image is compared byte by byte with the compressed image of the samples taken (`tb/golden/<config>/aborted_<n>.bin`, `ocp_model.compress_aborted`), with input gaps, output stalls and back to back, so its bytes do not depend on the timing; every correct image before and after an error equals the compressed image of the CNES reference software; one `Ev_ImageError` per image with an error. Then eight images back to back with `In_Error` (CO-FR-08): with `In_Last` on the last sample (twice; the complete compressed image of the CNES reference software with `Out_Error`), with an early `In_Last` (aborted as above), without `In_Last` at a random sample (ignored: the reference image without `Out_Error`) and on every sample discarded after a missing `In_Last` (ignored: one error for that image), between correct images; four `Ev_ImageError`. The error limit source drops the values of an aborted image on the error event. Then eight resets at random times of an image with an error (during the early end, the discarded samples or the next image) and one reset with the error event of an image that follows a correct image back to back, each followed by a correct image. Sixteen configurations: BSQ, BIL, BIP and BI order with sub-frames, the stride order with the three coders (near-lossless), the hybrid coder in BSQ, BIL, BIP and stride order with images that end before every band has its first coded sample after an image that left other accumulators in the memory, the speculative weight loop, periodic error limits, the three coders, B from 1 to 8, interface widths of 8 to 64 bits, five of them with input gaps and output stalls | CO-FR-02, CO-FR-03, CO-FR-04, CO-FR-05, CO-FR-06, CO-FR-07, CO-FR-08, CO-FR-09, CO-RS-01, CO-PK-02, CO-PK-03, PR-FR-01, PR-FR-02 |
| `test_golden` c38_header_bounds (TC-CO-48) | Bounds of the header fields: user-defined data 255, 15 supplementary information tables, error limit update period 2^9, DA = DR = 16 (encoded as 0) with D = 20, K = min(D - 2, 14) = 14, gamma\* = gamma0 + 1 = 8, Umax = 32 | CO-HD-02, CO-HD-03, CO-HD-05, CO-HD-07 |
| TC-CO-49 (`lint/synth_check.py`) | GHDL synthesis of `ocp_core` with every configuration of the regression at the interface width of its test, without and with `UseInLast_g`; the bounds that no configuration of the regression reaches: NX, NY, NZ and M of 65536 (the other dimensions 1 or 2), `Speculation_g` false, `RamStyle_g` "block", `EccImageError_g` true without and with `UseInLast_g` (c34, c33); eleven configurations outside the ranges of the standard (M above NZ, J = 12, restricted code options with D = 5, gamma\* below gamma0 + 1, K above D - 2 as a constant and as band-varying values with fewer values than bands, `OutWidth_g` = 12, width 1 with full prediction, R below D + Omega + 2, vmin above vmax, periodic updating in BSQ order) stop the elaboration with their message | CO-CF-01, CO-CF-02, CO-CF-03, CO-IF-02 |
| `test_golden` c03_lossless_bsq_narrow, c25_tp_bsq_lossless, c29_tp_bip_near_stride, c05_near_rel_bi4_signed, c26_tp_bil_near_abs, c04_near_abs_hybrid, c30_tp_bip_both_stride, c07_lossless_block_bsq, c27_tp_bip_full, c06_near_both_block, c33_small_bip_stride_block, c35_small_bil_periodic_spec (TC-CO-50) | Image period: the first sample of the second image is accepted exactly `image_period` cycles (`tools/ocp_throughput.py`) after the first sample of the first image; every coder without and with the stride order, at one sample per cycle and at lower rates, with periodic error limit updating, also with the image framing. Sequences of hybrid images without back pressure (c22_single_pixel_hybrid 20 images, c20_hybrid_d28 6 images, c26_tp_bil_near_abs 8 images at one sample per cycle, suffix `_rate`): the first sample of every image is accepted in the cycle of the throughput model, which holds the next image back by the tail of the hybrid coder | CO-TP-01, PR-TP-01, PR-TP-03 |
| TC-CO-51 (every test of `ocp_core_tb`) | Every compressed image, also of the CCSDS test data set, is at most `max_image_bytes` (`tools/ocp_model.py`) bytes long | CO-PK-01, CO-PK-02 |
| `test_runtime` rc01 to rc05 (TC-CO-52) | `RuntimeConfig_g` true (section 2a): a sequence of 20 images per configuration with NX, NY, NZ and the error limit values drawn per image (seeded) within the maxima and the bit depths, among them the bounds 1 and the maximum of every dimension and the limit values 0 and 2^DA - 1, 2^DR - 1; the images back to back, with 30 % input gaps and 60 % output stalls in every second configuration. Every compressed image equals byte by byte the compressed image of `ocp_model` for the parameters of that image, and its header, decoded by the header parser of `ocp_model`, carries the dimensions and limit values of the image; `Cfg_Taken` pulses once per image and the `Act_` outputs show the values of the image from the next clock cycle on; rc02 (a configuration that uses the stride order with constant generics) shows CO-RC-04 | CO-RC-01, CO-RC-02, CO-RC-04, CO-HD-08, PR-RC-01, PR-RC-02, PR-RC-04, EC-RC-01 |
| `test_runtime_timing` rc01, rc04 (TC-CO-53) | The configuration inputs change two cycles before, in the cycle of and two cycles after the acceptance of the first sample of an image, and in the middle of an image; with the image framing an image with an early and one with a missing `In_Last`: every image uses the values at its start, the aborted image and the discarded samples keep their configuration, the next image takes the new values | CO-RC-03 |
| `test_runtime` rc01 to rc05 (TC-CO-54) | Without back pressure the first sample of every image is accepted in the cycle of the throughput model with the runtime dimensions (`tools/ocp_throughput.py`, `runtime_accept_cycles`), which counts the image-start cycles and, with the hybrid coder, the tail of every image that holds back the next one (CO-TP-01) | CO-RC-05, PR-RC-03, CO-TP-01 |
| TC-CO-55 (regression and `lint/synth_check.py`, before and after the runtime configuration) | With `RuntimeConfig_g` false every existing test passes on the unchanged golden data, byte for byte, and the register bits and cells of the GHDL netlist of every configuration differ from those before the runtime configuration only by logic without loads (the fields of the runtime configuration in the registers of the predictor, the output `Cfg_Done` of the hybrid coder) and by refactorings with the same function, listed per configuration in the verification report; the utilisation after FPGA synthesis is compared in the out-of-context flow of Vivado (`lint/vivado_ooc.py` c01, before and after the runtime configuration) | CO-RC-06 |
| TC-CO-56 (`lint/synth_check.py`) | rc01 to rc05 synthesize with `RuntimeConfig_g` true at their maxima, and with the maxima NX = 65536 and NZ = M = 65536; with `RuntimeConfig_g` true, periodic updating, band-dependent absolute and band-dependent relative limits, each header table whose length depends on NZ (weight initialisation, weight exponent offset, damping, offset and accumulator initialisation table) and supplementary information tables (CCSDS 5.3.2.3) stop the elaboration with their message | CO-CF-04 |
| `test_runtime_range` rc04, rc05 (TC-CO-57) | Values outside their ranges on the configuration inputs at the image start, alone and together, between images with valid values: 0, the maximum + 1 and 2^17 - 1 for NX, NY and NZ, NX = 1 in rc04 (which needs NX >= 2), error limit values 2^DA, 2^DR and 2^16 - 1. Every image equals the compressed image of `ocp_model` for the limited values, its header carries them, the `Act_` outputs show them, and the next image with valid values is compressed normally | CO-RC-07 |
| `test_runtime_queue` rc03, rc05, rq06 (TC-CO-58) | `RuntimeConfig_g` true, the configuration queue full: 24 images of the smallest size (1 or 2 x 1 x 1) and 4 larger ones back to back, `Out_Ready` held low until the core holds back the first sample of an image for 1000 clock cycles (more than any wait for the samples it depends on), then released. At least 16 images are taken before the stall; every image equals the compressed image of `ocp_model` for its values and the `Act_` outputs show them, so no image and no configuration is lost while the queue is full. In rc03 and rc05 the queue fills behind the header pointer. rq06 (rc05 with 128 bands and flat images, a configuration of this test only) starts with an image of 1 x 1 x 128 samples: its codewords fit into the codeword buffers while the output is held, but the tail of the hybrid coder (one final accumulator per band) does not, so the queue fills behind the pointer of the tail while the header pointer has room. With the image framing the error flag queue of the framer (also 16 entries) holds back the input one image earlier, so the configuration queue full is reached without the framing | CO-RC-03 |
| `test_runtime` rp01 to rp03, rp05, rp06 (TC-CO-59) | `RuntimeParams_g` true (section 2b): a sequence of 21 images per configuration, each image with its own parameters, back to back and (rp01 to rp03) with input gaps and output stalls (suffix `_bp`), also with the image framing (suffix `_last`). Every compressed image equals byte by byte the compressed image of `ocp_model` for the parameters of that image, its header decoded by the header parser of `ocp_model` carries them, and the `Act_` outputs show them; without back pressure the first sample of every image is accepted in the cycle of the throughput model with the M of the image | CO-RP-01, CO-RP-03, CO-RP-05, PR-RP-01, PR-RP-02, EC-RP-01, EC-RP-02 |
| `test_runtime_range` rp01 to rp03 (TC-CO-60) | Parameters outside their ranges, alone and together, between images with valid values: Umax 7, 33 and the input maximum; gamma0 0, 9 and 15, in rp02 1 (below its lower bound 2, taken as 2); gamma0 at its maximum with gamma\* below gamma0 + 1; gamma\* 3 and above `RescaleCounterSize_g`; K above min(D - 2, 14); r 0 and above `RefInterval_g`; log2 t_inc 3 and 12; vmin -16, -7, 10 and 15; vmax below vmin, 10 and 15; M 0, above `SubFrameDepth_g` and above the NZ of the image (also an NZ that is limited itself). Every image equals the compressed image of `ocp_model` for the values limited in the order of CO-RP-02, its header and the `Act_` outputs carry them, and the next image with valid values is compressed normally | CO-RP-02 |
| `test_runtime_queue` rp01 to rp04, rp01_hold, rp03_hold (TC-CO-61) | The queue test of TC-CO-58 with parameters that differ from image to image: while 16 configurations wait, the coder and the header generator use the parameters of their own image; every image equals the compressed image of `ocp_model` for its parameters. In rp04 the first image has all 128 bands and a tail longer than the codeword buffers, so that the queue fills behind the tail pointer of the hybrid coder while the header pointer has room. In rp01_hold and rp03_hold (`QueueHoldBytes_g`, `queuehold.txt`) the output is held only after the header and 16 bytes of the body of a first image of 16 x 8 x 1 and 10 x 8 x 2 samples (noise), so that the sample-adaptive or the block-adaptive coder still takes items of that image while the header pointer has passed it, and the queue fills behind the read pointer of the coder: exactly 16 images are taken before the stall (with the coder done with the first image it would be 17). The size lies in a window: a smaller first image is coded before the stall, a larger one fills the output FIFO of the predictor before 16 images are taken | CO-RP-01, CO-RP-05 |
| TC-CO-62 (regression and `lint/synth_check.py`, before and after the runtime parameters) | With `RuntimeParams_g` false the tests of rc01 to rc05 pass on their unchanged golden data, byte for byte, and the register bits and cells of the GHDL netlist of rc01 to rc05 differ from those of version 0.2.0 only by logic without loads, listed per configuration in the verification report | CO-RP-04 |
| TC-CO-63 (elaboration of `ocp_core`, every test and `lint/synth_check.py`) | For every value of the range of every parameter, decoding the encoding of its header field gives the value back (an elaboration assertion over the full ranges); a mutation of one decoding stops the elaboration | CO-RP-05 |
| TC-CO-64 (`lint/synth_check.py`) | rp01 to rp03 synthesize; `RuntimeParams_g` true with `RuntimeConfig_g` false, and rp02 with initial accumulators of 5000000 (no gamma0 up to 8 keeps them below 2^(D + gamma0)), stop the elaboration with their message | CO-CF-05 |
| `test_ecc` c31, c32, c33, c34 with `EccImageError_g` (suffix `_eccimg`, also `_eccimg_last`; TC-CO-66) | As TC-CO-37 with the image flag of double memory errors: the image with a corrected error carries neither `Out_Error` nor `Out_EccError`; the image with a double error carries both on its last word and on no other word; the next image, without a reset, equals the reference without a flag and without a memory error. Without `EccImageError_g` (TC-CO-37) the image with a double error carries neither flag | CO-EF-01, CO-EF-03 |
| `test_ecc_flags` c33, c34_last (TC-CO-67) | `EccImageError_g`: eight images back to back (no back pressure, so that images overlap in the core), a double bit error injected into every memory of the configuration in turn, at the first sample, in the middle and at the last sample of the images 2 to 7. The sink compares every image with the reference without stopping and records its flags and the clock cycle of its last word; the testbench records the clock cycle of every `Ecc_Ded` pulse and of the first sample of every image. After the job: every image that differs from the reference carries `Out_Error` (a falsified image is never passed as correct), every flagged image was in the core at a double error (first sample accepted at or before the pulse, last word at or after it), at every double error one image in the core is flagged, and `Out_EccError` equals `Out_Error` on every image. Then after a reset the next image equals the reference without a flag | CO-EF-01, CO-EF-02, CO-EF-03 |
| TC-CO-68 (regression and GHDL netlists, before and after the image flag of double memory errors) | With `EccImageError_g` false every existing test passes on the unchanged golden data, and the GHDL netlist of `ocp_core` equals that of the previous release for the configurations of the hardware test (the four configuration families at TRL 4) and for c11 (the configuration of the resource calibration), listed in the verification report | CO-EF-03 |
| `test_golden` l01_bsq_nz512_last (TC-CO-69, `OCP_LARGE`) | A large image: 8 x 8 samples in 512 bands in BSQ order (32768 samples, 16 bits), full prediction with three prediction bands, the sample-adaptive coder, lossless, with the image framing; the compressed image equals the image of the CNES reference software byte for byte (52408 bytes), the samples are accepted within the cycles of the throughput model (`ocp_throughput.issue_span`), no memory error. The weights and the statistics of 512 bands, the band and position counters at nine and more bits, and a sample count above 2^15 | CO-IF-01, CO-IF-02, CO-PK-01, CO-PK-02, CO-FR-02 |
| `test_idle` c22, c31, c32, c33, c34, c35, rc03, rp02 (TC-CO-65) | 2000 clock cycles without an image after a reset of five cycles, with the warnings of the IEEE packages: no output word and no memory error. From the release of `Rst` on, in the middle of every clock cycle, no output of the core is a metavalue (`is_x` on the ports: the valid and ready of every stream, `Ecc_Sec`, `Ecc_Ded`, `Ev_ImageError`, `Cfg_Taken`, every `Act_` output, and the data of the output stream while `Out_Valid` is '1'). The post check of the test (`no_metavalues` in `vunit_config.py`) finds no warning of the IEEE packages in the output of the simulator (GHDL and QuestaSim) from the window logged by the testbench on. The testbench derives the window from its constants and a generic: `Clk` is '0' at time 0 with a period of 10 ns (first rising edge at 5 ns), `Rst` is '1' from time 0 for five rising edges and is released after the edge at 45 ns, and the core resets synchronously without a reset generator, so every reset register has its value from the first edge on; the datapath fields without reset of the pipeline items pass the stages of the predictor once after the release, so the window opens `IdleDepth_g` clock cycles after it, the depth of the predictor pipeline from `ocp_throughput.latencies` (the model the predictor testbench checks cycle by cycle). The testbench checks that its reset procedure ends one edge after the release, and the post check prints the time of the last warning; the verification report lists it against the depth for every configuration (the margin of the window). A warning without a time and an output without the window fail the test. In the configurations without the reads that CO-RS-02 fixed (rc03: BSQ, block-adaptive coder) the test also passes on the RTL before the fix; they are the control that the check does not fail on the burst after the release alone. Together: BSQ, BIL, BIP and BI order with sub-frames, the stride order, the three coders, lossless and near-lossless compression, sample representatives with damping, periodic error limits, the runtime configuration and the runtime parameters, four with the image framing | CO-RS-02 |

## 4. Requirement coverage

| Requirement | Test cases |
| --- | --- |
| CO-IF-01, CO-IF-02 | TC-CO-01, TC-CO-10, TC-CO-19 to TC-CO-36, TC-CO-39 to TC-CO-41, TC-CO-45 (byte order); interface widths of 8, 16, 32 and 64 bits; TC-CO-69 (512 bands) |
| CO-IF-03, CO-IF-04 | TC-CO-37 (no error in all other test cases) |
| CO-HD-01 to CO-HD-07 | TC-CO-01 to TC-CO-24, TC-CO-35, TC-CO-36, TC-CO-48 (bounds of the header fields) |
| CO-PK-01 to CO-PK-03 | all (two images per test), TC-CO-39 to TC-CO-41, TC-CO-43 (ten images per test), TC-CO-51 (size bound) |
| CO-TP-01 | TC-CO-25 to TC-CO-28, TC-CO-39, TC-CO-50 (image period, sequences of hybrid images) |
| CO-RS-01 | TC-CO-37, TC-CO-38, TC-CO-47 |
| CO-RS-02 | TC-CO-65 |
| CO-FR-01 | TC-CO-01 to TC-CO-44, TC-CO-48 (random `In_Last` and `In_Error` without `UseInLast_g`) |
| CO-CF-01 to CO-CF-03 | TC-CO-49 |
| CO-FR-02 to CO-FR-09 | TC-CO-46, TC-CO-47 |
| PR-FR-01, PR-FR-02 (predictor) | TC-CO-47 (exact aborted images in the input order and in the stride order) |
| CO-RC-01, CO-RC-02, CO-RC-04, CO-HD-08 | TC-CO-52 |
| CO-RC-03 | TC-CO-53, TC-CO-52 (`Cfg_Taken`, `Act_` outputs), TC-CO-58 (queue full) |
| CO-RC-05 | TC-CO-54 |
| CO-RC-06 | TC-CO-55 |
| CO-RC-07 | TC-CO-57 |
| CO-CF-04 | TC-CO-56 |
| PR-RC-01, PR-RC-02, PR-RC-04, EC-RC-01 | TC-CO-52 |
| CO-RP-01 | TC-CO-59, TC-CO-61 |
| CO-RP-02 | TC-CO-60 |
| CO-RP-03 | TC-CO-59 |
| CO-RP-04 | TC-CO-62 |
| CO-RP-05 | TC-CO-63, TC-CO-59, TC-CO-61 |
| CO-CF-05 | TC-CO-64 |
| CO-EF-01 | TC-CO-66 (single image: the image of the error is flagged), TC-CO-67 |
| CO-EF-02 | TC-CO-67 |
| CO-EF-03 | TC-CO-37 (without `EccImageError_g`), TC-CO-66, TC-CO-67, TC-CO-68 |
| PR-RP-01, PR-RP-02, EC-RP-01, EC-RP-02 | TC-CO-59 |
