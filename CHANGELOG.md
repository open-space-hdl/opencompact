# Changelog

The notable changes of OpenCompact. The versions follow semantic versioning: the versions 0.y.z were verified by
simulation (TRL 3), and 1.0.0 is the first release at TRL 4 (tested on hardware in a reference system; the roadmap
states the scope). A major version marks an incompatible change of ports, stream formats, generics or register map, a
minor version a feature and a patch version a fix. A release that adds tools without changing the HDL, the
testbenches or the interfaces is a patch release.

## [Unreleased]

### Fixed

- `lint/memory_check.py` recognises the memories in the netlists of GHDL 6.1.0, which names the array type of a
  memory `mem_type` instead of `mem_v_type`; it finds a memory by its variable `mem_v`. A netlist without any memory
  now stops the check with an error instead of being reported as a difference of 0 bits.

## [1.1.0] - 2026-12-08

Options for the integration of the channel and the core, each verified by simulation (TRL 3): little-endian sample
containers, the image framing by the sample count, and the image flag of double memory errors; the error injection
flips data bits; a configuration with 512 bands in the tests of every release. The weight update scaling exponent of
the predictor has the range of its values (c11 on PolarFire: 27902 instead of 38695 LUTs). The four configurations at
TRL 4 with 1.0.0 change in the predictor (the range of the weight update scaling exponent); version 1.1.0 is at TRL 3
for them until the hardware test of the reference system is repeated (roadmap).

### Added

- Little-endian sample containers: generic `LittleEndian_g` (default false) of `ocp_input_adapter` and `ocp_channel`
  for sources that deliver the samples least significant byte first (requirement IA-FN-06); `sdu_payload` of
  `tools/ocp_model.py` with the argument `little_endian`.
- Image framing by the sample count in `ocp_channel`: generic `UseEndMark_g` (default true); with false every image
  ends after its NX NY NZ samples, the SDUs need no end mark and may cross the image boundaries, nothing is discarded,
  and faulty SDUs are counted without changing the framing (requirement CH-FN-04, user guide section 4.3). It replaces
  the assembly of the blocks of the channel that the user guide described for such sources.
- Image flag of double memory errors: generic `EccImageError_g` (default false) of `ocp_core` and `ocp_channel`; with
  true a detected double error sets `Out_Error` and the new output `Out_EccError` of `ocp_core` on the last word of
  every image in the core at that time, so that the system can discard the images that the error may have falsified
  (requirements CO-EF-01 to CO-EF-03, CH-FN-05, user guide section 4.1). The new counter IMAGES_ECC of `ocp_mib`
  (0x058, only with `EccImageError_g`) counts these images.
- GENERICS.LITTLE_ENDIAN, GENERICS.COUNT_FRAMING and GENERICS.ECC_IMAGE_ERROR of `ocp_mib` report the options; they
  read '0' with the defaults.
- The new options are verified by simulation (TRL 3); the configurations at TRL 4 with version 1.0.0 use their
  defaults.
- A configuration with large image dimensions in the tests of every release: 512 bands in BSQ order (`l01_bsq_nz512`,
  8 x 8 x 512 samples), compared with the CNES reference software (TC-CO-69). The CI job `ghdl-large` runs it on pull
  requests to `main`, on `main` and on a manual run (`OCP_LARGE`); the user guide states the verified image dimensions
  (sections 2.5 and 7).

### Changed

- Register map version 4: the register ID reads 0x4F435004 (0x4F435003 up to 1.0.0). Software that compares the ID
  with the value of version 3 updates it; every other register keeps its offset, fields and values with the default
  generics.
- Error injection (`ErrInj_*` of `ocp_core` and `ocp_channel`): a single error now flips the data bit at Hamming
  position 3 of the SECDED codeword and a double error the data bits at positions 3 and 5, instead of the parity bits
  0 and 1. A corrected single error thereby proves that the core uses the corrected data, and a double error falsifies
  the data read. The pattern acts only with `ErrInj_Valid` = '1'; with the injection inputs at '0', as in operation,
  the memories behave as before.
- `ocp_predictor`: the weight update scaling exponent rho(t) + D - Omega has the range of its values, from
  vmin + D - Omega to vmax + D - Omega (with `RuntimeParams_g` from -6 + D - Omega to 9 + D - Omega), instead of
  -64 to 63 (architecture section 6). Its register and the shifters of the weight increments have the width of the
  values that occur: c11 on PolarFire needs 27902 LUTs in synthesis instead of 38695, and its logic no longer
  depends on whether the synthesis tool proves the sign bit constant (with the error injection into data bits and
  the full range it doubled to 81192 LUTs). The compressed images are unchanged. With `RuntimeParams_g` the inputs
  `Cfg_WeightVmin` and `Cfg_WeightVmax` of `ocp_predictor` keep -6 <= vmin <= vmax <= 9, as their description
  states; `ocp_core` limits them (CO-RP-02).
- User guide section 4.5 and the register map: what happens to vmin and vmax from -16 to -7 and from 10 to 15 (at
  the ports of `ocp_core` they are taken as the nearest valid value; a COMMIT of `ocp_mib` with them sets
  STATUS.CFG_ERROR and changes nothing, as for log2 t_inc from 0 to 3 and from 12 to 15). The range tests drive
  -16 and 15 in addition (TC-CO-60, TC-MB-08).

### Fixed

- User guide section 4.4: an image with the error limit value 0 has the body of the same configuration in lossless
  mode also with damping and offsets; the compressed images differ only in the header and the fill bits. The earlier
  text took the fill bits of a longer header for a difference of the body.

## [1.0.0] - 2026-12-01

First release at TRL 4: the core was tested on hardware in the laboratory, in the four configurations of the
reference system spfi_compress. The HDL, the testbenches, the interfaces and the Open Logic pin (4.8.0-ft.2) are those
of 0.3.2; the major version marks TRL 4, not an incompatible change. The verification of 0.3.2 therefore applies: 622
of 622 tests in GHDL and in QuestaSim with code coverage, the selection of 1275 vectors of the CCSDS test data set,
the AMD Vivado simulator on every top level of the synthesis check, and the code coverage of `docs/coverage.md`.

### Changed

- Technology readiness level 4 for the four configurations of the reference system spfi_compress (lossless with the
  sample-adaptive coder in BIP and BSQ order, lossless with the block-adaptive coder, near-lossless with an absolute
  error limit and the hybrid coder): hardware test on the AMD VCK190 evaluation kit, 23 of 23 test cases passed, 352
  compressed images decoded by the reference model, timing met. README badge and status, and the section Technology
  readiness of the roadmap with the scope, what TRL 4 does not cover and the steps to TRL 5.

## [0.3.2] - 2026-11-19

### Added

- User guide: the verified image sizes as an integration constraint (section 7), TMR with a synthesis tool that has
  no built-in TMR (section 6), lossless images in a near-lossless configuration with the runtime configuration
  (section 4.4), and the blocks of `ocp_channel` for a source without an image end mark (section 4.3).
- The output at a reset during an image (`ocp_channel` requirement CH-RS-02, user guide sections 3 and 7): from the
  first rising edge of `Clk` with `Rst` = '1', `Out_Valid` and `Out_Last` are '0' and the words of the image that the
  output stream has not taken are discarded, so its packet ends without `Out_Last`; a block that frames the
  compressed image stream is reset in the same clock cycle as the core. `test_reset` of `ocp_channel` checks it with
  and without the output converter.

### Changed

- User guide section 8.2, the calibration data and the resource models (`tools/estimate/ocp_models.mjs`): c11
  measured with the RTL of this version, 38695 LUT and 79 MHz (with version 0.3.0: 81160 LUT and 75 MHz); the
  errors of the estimate change by 0.1 % at most.
- Open Logic 4.8.0-ft.2 (from 4.7.0-ft.9), the fault-tolerant fork based on Open Logic 4.8.0. The Open Logic
  sources that OpenCompact uses are identical in both tags, so no port, generic or behaviour of OpenCompact
  changes.
- `python tools/compliance.py --check` also fails when `docs/compliance.md` is not the matrix the script generates
  (tests in `tools/tests/test_compliance.py`).
- The CI runs the GHDL regression in three parallel shards of about the same simulation time (`tools/ci_shard.py`)
  and the memory check as a separate job; a guard checks that every test is in exactly one shard, and the job
  `simulation-ghdl` succeeds only when all of them succeed.
- The documentation site builds with Markdown 3.11.3: the heading anchor function of `tools/docs/hooks.py` accepts
  the new optional argument of the toc extension, and Markdown is pinned in `tools/docs/requirements.txt`.

### Fixed

- The predictor gives its registers of the runtime configuration and of the runtime parameters, and the fields of
  the pipeline items they feed, constant values when `RuntimeConfig_g` and `RuntimeParams_g` disable them. Before,
  they had no reset and no next-state assignment; synthesis removed them, but Libero mapped the predictor of the
  widest configuration (c11) to 81160 instead of 39059 LUTs (version 0.3.0). The logic function and the registers of
  every configuration are unchanged. User guide section 8.2 and the resource models (`tools/estimate/ocp_models.mjs`)
  use the new c11 run; the rule is in the conventions (every register has a defined value in every configuration of
  the generics).
- Before the first image after a reset the sample-adaptive and the hybrid coder read their statistics memory, and
  the predictor in BI order its weight memory, at an undefined address, so a simulation with the warnings of the
  IEEE packages reported a metavalue warning in every clock cycle. These addresses are defined from the reset
  (`ocp_core` requirement CO-RS-02: from the release of `Rst` on every memory address, control signal and output
  port is defined, except the data of a stream whose valid is '0'). `test_idle` runs the core without an image in
  eight configurations, checks every output at the ports and fails on a warning of the IEEE packages once the
  datapath without reset has passed the pipeline of the predictor (user guide section 3). The data read at these
  addresses were never used, so the compressed images and the hardware behaviour are unchanged.

## [0.3.1] - 2026-11-03

### Added

- Resource and throughput estimate of a configuration (`tools/estimate/`, MIT licence): the browser modules
  `ocp_throughput.mjs` (header length, image period in clock cycles, maximum length of a compressed image) and
  `ocp_resources.mjs` (the memories of `ocp_core` with their depths and widths, data bits and bits stored with ECC;
  LUT, flip-flops and clock frequency for PolarFire), with the Python counterpart `tools/ocp_estimate.py`. The stable
  functions are `headerBytes`, `imagePeriod`, `maxImageBytes` and `estimateResources`; they take the generics in the
  form of the Composer (VHDL literals). The memory estimate equals the memories of the GHDL netlist of 126
  configurations (`lint/memory_check.py`, in the CI). LUT, flip-flops and clock frequency come from linear models
  fitted to 61 Libero synthesis runs and 16 place and route runs (`tools/ocp_estimate_fit.py`, calibration data in
  `tools/tests/calibration_polarfire.json`, models in the generated module `tools/estimate/ocp_models.mjs`); their
  errors are in user guide section 8.2. The JavaScript modules are checked against golden data of the Python models
  (`tools/ocp_estimate_golden.py --check`, `node --test`, TypeScript check of the JSDoc types, in the CI).

### Changed

- User guide section 8.2: the resources and clock frequencies measured with the RTL of version 0.3.0, the estimate of
  a configuration. Roadmap: the predictor at the widest generic corner (c11) replaces the products of wide operands,
  and the runtime parameters are no longer listed as in progress.
- The scripts take the tool paths from the environment or the `PATH` only: `run.py --questa` takes QuestaSim from
  `VUNIT_MODELSIM_PATH` or from `vsim` on the `PATH`, `tools/synth_libero.py` takes Libero from `--libero`,
  `OCP_LIBERO` or the `PATH`, and `lint/vivado_ooc.py` takes its output directory from `--out` or `OCP_OOC_OUT`. Each
  stops with a message when the tool or the directory is not given.

## [0.3.0] - 2026-10-27

### Added

- Runtime parameters (`RuntimeParams_g`, default false, only with `RuntimeConfig_g`): every image takes its own
  user-defined data, sub-frame interleaving depth M (BI order), weight update parameters (log2 t_inc, vmin, vmax) and
  entropy coder parameters (Umax, gamma0, gamma\* and K of the sample-adaptive coder, Umax, gamma0 and gamma\* of the
  hybrid coder, r of the block-adaptive coder) from new ports of `ocp_core` (`Cfg_UserData` to `Cfg_RefInterval`,
  `Act_UserData` to `Act_RefInterval`) or, in `ocp_channel`, from new AXI4-Lite registers of `ocp_mib` (NEXT_SAMPLES,
  NEXT_ORDER, NEXT_WEIGHTS, NEXT_ADAPTIVE, NEXT_BLOCK) committed with the dimensions. Values outside their ranges are
  taken as the nearest valid values, the dependent ranges after the values they depend on (gamma\* after gamma0, vmax
  after vmin, M after NZ); with the hybrid coder gamma0 starts at the smallest value for which every initial
  accumulator is below 2^(D + gamma0). The header of every image carries its parameters. The core holds them for up
  to 16 images in the encoding of their header fields (31 to 51 bits per image). With the generic false the
  compressed images, the throughput and the registers of the GHDL netlist are those of version 0.2.0.
- Register map version 3 (ID 0x4F435003): NEXT_SAMPLES to NEXT_BLOCK, GENERICS.RUNTIME_PARAMS; with the runtime
  parameters the parameter fields of SAMPLES, ORDER, WEIGHTS, ADAPTIVE and BLOCK show the values of the last image.
- `lint/xsim_smoke.py` also elaborates and simulates the runtime parameter configurations (167 top levels).
- Decoder of the reference model (`ocp_model.decompress`, `tools/ocp_decompress.py`, user guide section 11): decodes
  a compressed image of any configuration of CCSDS 123.0-B-2 in Python, without other software, to the clipped
  quantizer bin centers, as the CNES reference decoder does, with the maximum error of every sample; the command
  compares the decoded image with the original. Tests in `tools/tests` (pytest, in the CI) against the golden data
  and against images decoded by the CNES decoder (`tools/golden.py --decoded`);
  `tools/check_model_testvectors.py --decode` decodes the CCSDS test data set.
- Tests from the code coverage review of the runtime parameters: the queue full behind the tail pointer of the hybrid
  coder (rp04, TC-CO-61), the end of a segment of 64 blocks within the reference sample interval (rp05, blocks of 8
  samples, TC-CO-59), band-varying accumulator initialisation values (rp06, TC-CO-59), and the unused addresses of the
  register map with the runtime parameters (TC-MB-08).

## [0.2.0] - 2026-10-25

### Added

- Runtime configuration (`RuntimeConfig_g`, default false): the image dimensions NX, NY, NZ (up to the maxima of the
  generics) and the band-independent error limit values of every image from new configuration ports of `ocp_core`
  (`Cfg_*`, `Cfg_Taken`, `Act_*`) or, in `ocp_channel`, from new AXI4-Lite registers of `ocp_mib` (CONTROL, STATUS,
  NEXT_X, NEXT_Y, NEXT_Z, NEXT_LIMITS). Values outside their ranges are taken as the nearest valid values. With the
  generic false the compressed images and the throughput are unchanged, and the logic added for the runtime
  configuration has no loads.
- LIMITS register: the band-independent error limit values (of the generics, or of the last image with the runtime
  configuration); GENERICS.RUNTIME_CONFIG.
- `lint/xsim_smoke.py` also elaborates and simulates the runtime configurations (161 top levels).

### Fixed

- Throughput model (`tools/ocp_throughput.py`, user guide section 8.1): with the hybrid coder the tail of every image
  (19 + NZ clock cycles without an item) holds back the next image once the output FIFO of the predictor is full; the
  model took the samples of consecutive images in the cycles of the predictor alone, too early for sequences of small
  images or of images at one sample per cycle. The compressed images are not affected; the core is unchanged.

### Changed

- Verification: the test end compares the alert counters of every level itself and ends the simulation with a
  failure, whatever the stop limits of the test.
- Open Logic 4.7.0-ft.9 (from 4.7.0-ft.6); no port or generic of OpenCompact changes.
- Register map version 2 (ID 0x4F435002): the registers above are added, the existing ones keep their offsets and
  fields.

## [0.1.1] - 2026-10-19

### Fixed

- The AMD Vivado simulator (xsim) stopped at time 0 with "Index 2 out of bound 1 downto 0" in `ocp_predictor`. The
  array fields of the predictor items now use fully constrained array types; xsim gave the element of an
  index-constrained field the constraint of another field when the record was accessed through an alias. The
  behaviour is unchanged in every simulator.

### Changed

- QuestaSim runs with a time resolution of 1 fs, as GHDL (`run.py`).

### Added

- `lint/xsim_smoke.py`: elaborates and simulates every top level of the synthesis check in xsim.

## [0.1.0] - 2026-10-18

First release. The CCSDS 123.0-B-2 compressor `ocp_core` with all options of the standard, the image framing with
deterministic aborted images, and the compression channel `ocp_channel` with the input adapter for an
AXI4-Stream of samples and the status registers on AXI4-Lite. Verified by simulation (TRL 3) in GHDL and QuestaSim.

Known issue: the AMD Vivado simulator (xsim) stops at time 0 in `ocp_predictor` (fixed in 0.1.1).
