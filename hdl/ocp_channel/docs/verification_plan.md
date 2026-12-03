# ocp_channel: Verification Plan

## 1. Overview

The testbench `ocp_channel_tb` is the integration test of the input adapter, the core, the output adapter and the
status interface (phase G). The source cuts the test image of a configuration (`tb/golden/<configuration>/image.raw`)
into SDUs of random length (1 to 40 samples, one in ten of a single sample) in big-endian containers of ceil(D/8)
bytes, with the user signal of the OpenSPP receive port: the CPTP User Application value 1 marks the last SDU of an
image, bit 12 is the Data Loss Indicator, bit 13 the receive buffer error; on every beat but the last the user signal
is random. The sink compares every packet of the output stream with the image compressed by the CNES reference
software (`compressed.bin`), byte by byte, with the valid bytes of every beat and `Out_Error` on the last beat. The
counters are read through the AXI4-Lite slave with the AXI-Lite VVC of UVVM and compared with a model of the input
adapter and of the expected packets in the source.

Expected packets: a reference image (`Out_Error` '0' or '1'); an aborted image (its header, a prefix of the reference
cut at a codeword, zero fill bits up to a multiple of B, `Out_Error`); an image of other samples than the reference
after a lost SDU or an incomplete container (its header, a multiple of B bytes, `Out_Error`); no packet for an image
that the adapter discards or the core swallows after a missing end mark.

Options of the channel: with `LittleEndian_g` the source writes the containers little-endian. With `UseEndMark_g`
false the source cuts the samples of all images of a job into SDUs of random length regardless of the image
boundaries, so that SDUs begin in one image and end in the next, and sets the end mark value on one SDU in three at
random; the expected packets follow from the sample count alone.

Simulators: GHDL (regression, CI) and QuestaSim (code coverage); VUnit with UVVM, test end `ocpTestEnd`.

## 2. Configurations

| Configuration | D, coder | `InStreamWidth_g` | `OutWidth_g` | `OutStreamWidth_g` | Back pressure |
| --- | --- | --- | --- | --- | --- |
| r08_random | 8, sample-adaptive, BSQ | 8 (no converter) | 8 | 128 | no |
| c36_block_j64_spikes | 12, block-adaptive, BSQ | 128 (to 16 bits) | 64 | 128 | no |
| r09_random | 16, sample-adaptive, BI | 16 (no converter) | 32 | 32 (no converter) | yes |
| r17_random | 20, hybrid, BI | 64 (to 24 bits) | 16 | 64 | no |
| c37_block_d32_custom | 32, block-adaptive, BSQ | 32 (no converter) | 64 | 64 (no converter) | yes |
| c33_small_bip_stride_block | 16, block-adaptive, stride order | 128 (to 16 bits) | 8 | 16 | yes |
| c32_small_bip_periodic_rel | 14, hybrid, periodic error limits | 32 (to 16 bits) | 16 | 128 | yes |
| r24_random | 18, sample-adaptive, BI | 128 (to 24 bits) | 32 | 8 (from 32 bits) | yes |

Options of the channel (`OPTIONS` of `vunit_config.py`):

| Configuration | D, coder | `InStreamWidth_g` | `OutWidth_g` | `OutStreamWidth_g` | Back pressure | Options |
| --- | --- | --- | --- | --- | --- | --- |
| r17_random_le | 20, hybrid, BI | 64 (to 24 bits) | 16 | 64 | yes | `LittleEndian_g` |
| c37_block_d32_custom_le | 32, block-adaptive, BSQ | 32 (no converter) | 64 | 64 (no converter) | no | `LittleEndian_g` |
| r24_random_count | 18, sample-adaptive, BI | 128 (to 24 bits) | 32 | 8 (from 32 bits) | yes | `UseEndMark_g` false |
| c33_small_bip_stride_block_count | 16, block-adaptive, stride order | 128 (to 16 bits) | 8 | 16 | no | `UseEndMark_g` false |
| r09_random_le_count | 16, sample-adaptive, BI | 16 (no converter) | 32 | 32 (no converter) | yes | `LittleEndian_g`, `UseEndMark_g` false |
| c37_block_d32_custom_eccimg | 32, block-adaptive, BSQ | 32 (no converter) | 64 | 64 (no converter) | yes | `EccImageError_g` |
| r24_random_count_eccimg | 18, sample-adaptive, BI | 128 (to 24 bits) | 32 | 8 (from 32 bits) | no | `UseEndMark_g` false, `EccImageError_g` |

## 3. Test cases

| Test | Description | Requirements |
| --- | --- | --- |
| `test_golden` (TC-CH-01) | Three images one after the other; the ID register reads 0x4F435004; every packet equals the reference with `Out_Error` '0', all bytes valid except in the last beat; IMAGES_DONE = 3, the other counters zero, no `Ev_ImageError`. c32 feeds the error limit values through `Lim_*`. Also in the configurations with the options: little-endian containers, and with `UseEndMark_g` false SDUs across the image boundaries with end mark values at random | CH-IF-01, CH-IF-02, CH-IF-03, CH-IF-04, CH-IF-05, CH-FN-01, CH-FN-03, CH-FN-04 |
| `test_errors` (TC-CH-02) | 17 images (all configurations without periodic updating): correct; faulty SDU inside (aborted, rest discarded); correct; faulty last SDU (reference with `Out_Error`); lost SDU inside with the Data Loss Indicator on the next SDU; correct; lost last SDU with the Data Loss Indicator on the first SDU of the next image (no packet of that image); incomplete last container inside; early end mark (aborted image and a second aborted image of the rest); correct; missing end mark (reference with `Out_Error`, the next image swallowed by the core); faulty SDU inside with the last SDU lost (the discard runs through the next image); correct. Every packet, every error flag, IMAGES_DONE, IMAGES_ABORTED, SDU_ERRORS and SDUS_DISCARDED against the model, one `Ev_ImageError` per image with an error; every correct image after an error equals the reference | CH-FN-02, CH-FN-03, CH-IF-03, IA-ER-01, IA-ER-02, CO-FR-03, CO-FR-04, CO-FR-08 |
| `test_ecc` (TC-CH-03) | A single bit error injected through `ErrInj_*` into two memories of the core: ECC_CORRECTED counts, ECC_UNCORRECTABLE stays zero, the image equals the reference; a double bit error: ECC_UNCORRECTABLE counts, the image counts in IMAGES_DONE and its packet has no `Out_Error`, IMAGES_ECC stays zero | CH-IF-05, CH-FN-03, CH-FN-05 |
| `test_ecc` c37_eccimg, r24_count_eccimg (TC-CH-10) | `EccImageError_g` true, with the end mark and with the framing by the sample count: as TC-CH-03, but the packet of the image with the double bit error carries `Out_Error` and the image counts in IMAGES_ABORTED and IMAGES_ECC, not in IMAGES_DONE; the image with the single bit error equals the reference without `Out_Error`. `test_golden` in the same configurations: no packet carries `Out_Error`, IMAGES_ECC stays zero | CH-FN-03, CH-FN-05 |
| `test_reset` r09, r24 (TC-CH-04) | A reset in the middle of an image, without (r09) and with the output converter (r24): the packet of the image has begun before the reset; a beat taken at the first clock edge of the reset has no `Out_Last`, `Out_Valid` is '0' from the second edge on, and no beat arrives after the reset until the next image, so the packet ends without `Out_Last`; the counters are cleared; the next image equals the reference and is counted. Every test checks `Out_Valid` '0' from the second clock edge of every reset | CH-RS-01, CH-RS-02 |
| TC-CH-05 (`lint/synth_check.py`) | GHDL synthesis of the channel with every configuration of section 2; `OutStreamWidth_g` = 24 stops the elaboration with its message | CH-CF-01 |
| TC-CH-06 (every test) | With `OutStreamWidth_g` at least `OutWidth_g`, the throughput of the core is kept: the channel takes part in the image period checks of `ocp_core` through the same core; the output adapter takes a word in every cycle while the sink is ready (no output stall in the configurations without back pressure, checked by the packet timing of the sink) | CH-TP-01 |
| `test_runtime` rc04 (TC-CH-07) | `RuntimeConfig_g` true through the AXI4-Lite VVC: configuration A committed, its image sent as SDUs; configuration B committed while the image of A is compressed, applies to the next image; an invalid configuration C is rejected (CFG_ERROR), the next image uses B; every packet equals `ocp_model` for its configuration; after every image the active registers show its configuration, CFG_PENDING is set after the image of A (B waits) and clear after the others | CH-RC-01, CH-IF-04 |
| `test_count` (TC-CH-09) | `UseEndMark_g` false: six images with SDUs across the image boundaries; a fault bit (Data Loss Indicator, buffer error) on an SDU of images 2 and 5 and an SDU of image 3 one byte short: every image is complete and in place (images 2 and 5 equal the reference, image 3 is not compared), no packet carries `Out_Error`, SDU_ERRORS = 3, SDUS_DISCARDED and IMAGES_ABORTED zero, no `Ev_ImageError`. Then four images with an SDU of image 2 lost: the complete images leave (image 1 equals the reference, the shifted ones are counted in IMAGES_DONE), the last one stays incomplete; after a reset two images equal the reference | CH-FN-04, CH-FN-03, CH-RS-01 |
| `test_runtime` rp01 (TC-CH-08) | `RuntimeParams_g` true: the sequence of TC-CH-07 with configurations that also differ in the runtime parameters (user-defined data, M, the weight update and the coder parameters), committed through the AXI4-Lite VVC; every packet equals `ocp_model` for the dimensions, limits and parameters of its image, and after every image the parameter fields of SAMPLES to ADAPTIVE show those of the image | CH-RP-01 |

## 4. Requirement coverage

| Requirement | Test cases |
| --- | --- |
| CH-IF-01 to CH-IF-04 | TC-CH-01, TC-CH-02 |
| CH-IF-05 | TC-CH-01 (error limits), TC-CH-03 (error injection, memory errors), TC-CH-02 (`Ev_ImageError`) |
| CH-FN-01 | TC-CH-01, TC-CH-02 |
| CH-FN-02 | TC-CH-02 |
| CH-FN-03 | TC-CH-01, TC-CH-02, TC-CH-03, TC-CH-09 |
| CH-FN-04 | TC-CH-01, TC-CH-09 (configurations with `UseEndMark_g` false), TC-CH-10 |
| CH-FN-05 | TC-CH-03 (without `EccImageError_g`), TC-CH-10 |
| CH-TP-01 | TC-CH-06 |
| CH-RS-01 | TC-CH-04 |
| CH-RS-02 | TC-CH-04 |
| CH-CF-01 | TC-CH-05 |
| CH-RC-01 | TC-CH-07 |
| CH-RP-01 | TC-CH-08 |
