# ---------------------------------------------------------------------------------------------------
# Copyright (c) 2026 by Julian Schneider
# Authors: Julian Schneider
# ---------------------------------------------------------------------------------------------------
"""Synthesis check of OpenCompact with GHDL (TC-CO-48).

Synthesises ocp_core with the generics of every configuration of tools/ocp_configs.py, each with the interface width
of the core testbench; synthesises the bounds of the generic ranges that no configuration of the regression reaches
(BOUNDS); and checks that every configuration outside the ranges of the standard stops the elaboration with its
message (NEGATIVE).

Usage: python lint/synth_check.py [--in-last] [name ...]
Without names all configurations of ALL, BOUNDS and NEGATIVE are checked; names select some of them. With --in-last
the configurations of ALL and BOUNDS are elaborated with the image framing (UseInLast_g).
Uses the libraries compiled by the regression runner (run `python run.py --compile` first).
Exit code 0 when every configuration synthesizes without error and without inferred latch, and every configuration of
NEGATIVE stops with its message.
This is a technology-independent check of synthesizability; resources and timing need the FPGA tools.
"""

import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBS = ROOT / "vunit_out" / "ghdl" / "libraries"
sys.path.insert(0, str(ROOT / "tools"))
import ocp_configs  # noqa: E402
import ocp_wrapper  # noqa: E402
from ocp_configs import cfg  # noqa: E402



def _vunit_config(module):
    spec = importlib.util.spec_from_file_location(f"{module}_vunit_config", ROOT / f"hdl/{module}/tb/vunit_config.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Interface widths of the core testbench (in turn over the configurations, 32 bits for the throughput configurations)
_core_tb = _vunit_config("ocp_core")

# The configurations of the testbenches of ocp_input_adapter and ocp_channel (TC-IA-05, TC-CH-05)
ADAPTER = {"ia_w{}_d{}_u{}{}".format(w, d, u, "_le" if le else ""): (w, d, u, le)
           for w, d, u, le in _vunit_config("ocp_input_adapter").CONFIGS}
_channel_tb = _vunit_config("ocp_channel")
CHANNEL = {"ch_" + n: (ocp_configs.ALL[n],) + v[:3] + ({},) for n, v in _channel_tb.CONFIGS.items()}
CHANNEL.update({"ch_" + n: (ocp_configs.ALL[v[0]],) + v[1:4] + (v[5],) for n, v in _channel_tb.OPTIONS.items()})

# Bounds of the generic ranges that no configuration of the regression reaches: configuration, interface width and
# further generics of ocp_core. Image dimensions of 65536 with the other dimensions at 1 keep the memories small.
BOUNDS = {
    "b01_x_65536": (cfg(large_n_x=65536, large_n_y=2, large_n_z=1, large_m=1, large_d=8, large_p=0), 8, {}),
    "b02_y_65536": (cfg(large_n_x=1, large_n_y=65536, large_n_z=1, large_m=1, large_d=8, large_p=0,
                        prediction_mode=1, local_sum_type=2), 16, {}),
    "b03_z_m_65536": (cfg(large_n_x=1, large_n_y=1, large_n_z=65536, large_m=65536, large_d=8, large_p=3,
                          prediction_mode=1, local_sum_type=2), 64, {}),
    "b04_bsq_z_65536": (cfg(large_n_x=1, large_n_y=2, large_n_z=65536, sample_encoding_order=1, large_m=0,
                            large_d=8, large_p=3, prediction_mode=1, local_sum_type=2), 8, {}),
    "b05_no_speculation": (ocp_configs.ALL["c25_tp_bsq_lossless"], 32, {"Speculation_g": False}),
    "b06_ram_style_block": (ocp_configs.ALL["c01_lossless_bip"], 16, {"RamStyle_g": "block"}),
    # Image flag of double memory errors without and with the image framing
    "b09_ecc_image_error": (ocp_configs.ALL["c34_small_bsq_lossless"], 64, {"EccImageError_g": True}),
    "b10_ecc_image_error_framing": (ocp_configs.ALL["c33_small_bip_stride_block"], 16,
                                    {"EccImageError_g": True, "UseInLast_g": True}),
}

# Configurations outside the ranges of the standard: configuration, interface width, further generics and the message
# that stops the elaboration
_BLOCK = ocp_configs.ALL["c36_block_j64_spikes"]
_SAMPLE = ocp_configs.ALL["c01_lossless_bip"]
NEGATIVE = {
    "n01_block_size_12": (dict(_BLOCK, large_j=12), 32, {}, "BlockSize_g must be 8, 16, 32 or 64"),
    "n02_sub_frame_depth": (dict(_SAMPLE, large_m=_SAMPLE["large_n_z"] + 1), 32, {},
                            "SubFrameDepth_g must be 1 to ZSize_g"),
    "n03_restricted_d5": (dict(_BLOCK, large_d=5, restricted_code_options_flag=1), 32, {},
                          "RestrictedCodes_g requires DynamicRange_g <= 4"),
    "n04_rescale_counter": (dict(_SAMPLE, gamma_0=4, gamma_star=4), 32, {},
                            "RescaleCounterSize_g must be max(4, InitialCountExp_g + 1) to 11"),
    "n05_accu_init": (dict(_SAMPLE, large_d=8, large_r=32, large_omega=16, k_prime_prime_vector=[7]), 32, {},
                      "AccuInit_g values must be 0 to min(DynamicRange_g - 2, 14)"),
    # Band-varying values with fewer values than bands (the last one repeats, as in c02_lossless_bil_column)
    "n11_accu_init_bands": (dict(_SAMPLE, large_d=8, large_r=32, large_omega=16, band_varying_k_flag=1,
                                 k_prime_prime_vector=[3, 7]), 32, {},
                            "AccuInit_g values must be 0 to min(DynamicRange_g - 2, 14)"),
    "n06_out_width_12": (_SAMPLE, 12, {}, "OutWidth_g must be 8, 16, 32 or 64"),
    "n07_width_1_full": (dict(_SAMPLE, large_n_x=1), 32, {}, "images of width 1 need reduced prediction"),
    "n08_register_size": (dict(_SAMPLE, large_omega=19, large_r=36), 32, {}, "RegisterSize_g must be at least"),
    "n09_vmin_vmax": (dict(_SAMPLE, v_min=4, v_max=3), 32, {}, "WeightUpdateVmin_g must not exceed"),
    "n10_periodic_bsq": (dict(ocp_configs.ALL["c28_tp_bsq_near_abs"], periodic_updating_flag=1), 32, {},
                         "periodic error limit updating is not allowed with BSQ order"),
}

# Runtime configuration (TC-CO-56): the runtime configurations at their maxima, the bounds of the image dimensions
# with the runtime configuration, and the configurations that it excludes (CO-CF-04)
_RT = {"RuntimeConfig_g": True}
RUNTIME = {name: (c, 32, _RT) for name, c in ocp_configs.RUNTIME.items()}
RUNTIME.update({
    "b07_runtime_x_65536": (BOUNDS["b01_x_65536"][0], 8, _RT),
    "b08_runtime_z_m_65536": (BOUNDS["b03_z_m_65536"][0], 64, _RT),
})
# Runtime parameters (TC-CO-64): the runtime parameter configurations; RuntimeParams_g without RuntimeConfig_g and a
# hybrid configuration without a valid gamma0 stop the elaboration (CO-CF-05, CO-RP-02)
_RP = {"RuntimeConfig_g": True, "RuntimeParams_g": True}
RUNTIME.update({name: (c, 32, _RP) for name, c in ocp_configs.RUNTIME_PARAMS.items()})
_RP02 = ocp_configs.RUNTIME_PARAMS["rp02_bi_mnz_hybrid"]
NEGATIVE.update({
    "n24_params_without_runtime": (ocp_configs.RUNTIME_PARAMS["rp01_bi_m4_sample"], 32,
                                   {"RuntimeConfig_g": False, "RuntimeParams_g": True},
                                   "RuntimeParams_g requires RuntimeConfig_g"),
    "n25_params_hybrid_no_gamma0": (dict(_RP02, hybrid_initial_accumulator=[5000000] * 10), 32, _RP,
                                    "no gamma0 up to min(8, RescaleCounterSize_g - 1)"),
})
_RT01 = ocp_configs.RUNTIME["rc01_bi_m1_sample"]
_RT02 = ocp_configs.RUNTIME["rc02_bi_mnz_hybrid_abs"]
_RT04 = ocp_configs.RUNTIME["rc04_bi_m4_sample_both"]
NEGATIVE.update({
    "n15_runtime_periodic": (dict(_RT04, periodic_updating_flag=1, u=1), 32, _RT,
                             "RuntimeConfig_g excludes periodic error limit updating"),
    "n16_runtime_abs_bands": (dict(_RT04, absolute_error_limit_assignment_method=1, a_vector=[1, 2, 3]), 32, _RT,
                              "RuntimeConfig_g excludes band-dependent error limits"),
    "n17_runtime_rel_bands": (dict(_RT04, relative_error_limit_assignment_method=1, r_vector=[5, 6, 7]), 32, _RT,
                              "RuntimeConfig_g excludes band-dependent error limits"),
    "n18_runtime_weight_table": (dict(_RT01, weight_initialization_method=1, weight_initialization_table_flag=1,
                                      large_q=8, large_lambda_vector=ocp_configs.lambda_table(8, 3, True)), 32, _RT,
                                 "RuntimeConfig_g excludes header tables whose length depends on NZ"),
    "n19_runtime_offset_table": (dict(_RT01, weight_exponent_offset_flag=1, weight_exponent_offset_table_flag=1,
                                      zeta_vector=ocp_configs.zeta_table(8, 3, True, 19)), 32, _RT,
                                 "RuntimeConfig_g excludes header tables whose length depends on NZ"),
    "n20_runtime_damping_table": (dict(_RT02, band_varying_damping_flag=1, damping_table_flag=1,
                                       phi_vector=[1, 2, 3, 0]), 32, _RT,
                                  "RuntimeConfig_g excludes header tables whose length depends on NZ"),
    "n21_runtime_rep_offset_table": (dict(_RT02, band_varying_offset_flag=1, offset_table_flag=1,
                                          psi_vector=[0, 1, 2, 3]), 32, _RT,
                                     "RuntimeConfig_g excludes header tables whose length depends on NZ"),
    "n22_runtime_accu_table": (dict(_RT01, band_varying_k_flag=1, accumulator_initialization_table_flag=1,
                                    k_prime_prime_vector=[2, 3, 4]), 32, _RT,
                               "RuntimeConfig_g excludes header tables whose length depends on NZ"),
    "n23_runtime_sup_tables": (_RT01, 32, dict(_RT, SupTableCount_g=1, SupTableData_g="0000"),
                               "RuntimeConfig_g excludes supplementary information tables"),
})

# ocp_input_adapter and ocp_channel outside their ranges: wrapper text and the message that stops the elaboration
NEGATIVE_TOP = {
    "n12_adapter_width_24": (lambda: ocp_wrapper.adapter_wrapper(24, 16, 22),
                             "InWidth_g must be 8, 16, 32, 64 or 128"),
    "n13_end_mark_outside_mask": (lambda: ocp_wrapper.adapter_wrapper(128, 16, 22, last_mask=0x3FC000,
                                                                      last_value=0x004001),
                                  "UserLastValue_g must lie within UserLastMask_g"),
    "n14_stream_width_24": (lambda: ocp_wrapper.channel_wrapper(ocp_configs.ALL["r09_random"], 128, 8, 24),
                            "OutStreamWidth_g must be 8, 16, 32, 64 or 128"),
}


def out_width(name):
    if name in _core_tb.THROUGHPUT:
        return 32
    return _core_tb.WIDTHS[list(ocp_configs.ALL).index(name) % len(_core_tb.WIDTHS)]


def synth(name, config, width, extra, out_dir, use_in_last=False, expect=None, text=None):
    """Synthesises one configuration (or the top level text); with expect, the elaboration must stop with that
    message."""
    work = out_dir / name
    work.mkdir()
    top = work / "ocp_synth_top.vhd"
    if text is None:
        text = ocp_wrapper.wrapper(config, out_width=width, use_in_last=use_in_last, extra=extra)
    top.write_text(text, encoding="utf-8")
    common = ["--std=08", "-frelaxed", f"-P{LIBS / 'olo'}", f"-P{LIBS / 'opencompact'}", f"--workdir={work}"]
    res = subprocess.run(["ghdl", "-a"] + common + [str(top)], capture_output=True, text=True)
    log = res.stdout + res.stderr
    if res.returncode == 0:
        with open(work / "netlist.vhd", "w") as netlist:
            res = subprocess.run(["ghdl", "--synth"] + common + ["ocp_synth_top"], stdout=netlist,
                                 stderr=subprocess.PIPE, text=True)
        log += res.stderr
    (work / "netlist.vhd").unlink(missing_ok=True)
    if expect:
        ok = res.returncode != 0 and expect in log
        print(f"{name}: {'stops as expected' if ok else 'FAILED (expected: ' + expect + ')'}", flush=True)
        return ok
    # Inferred latches are reported as "latch" warnings
    latches = [line for line in log.splitlines() if re.search(r"\blatch\b", line, re.IGNORECASE)]
    errors = [line for line in log.splitlines() if re.search(r":error:|GHDL Bug|[Ee]xception", line)]
    ok = res.returncode == 0 and not latches and not errors
    print(f"{name} ({width} bit): {'OK' if ok else 'FAILED'}", flush=True)
    for line in (errors + latches)[:20]:
        print("  " + line)
    return ok


def main():
    if not LIBS.exists():
        raise SystemExit("compiled libraries not found, run: python run.py --compile")
    args = sys.argv[1:]
    in_last = "--in-last" in args
    names = [a for a in args if a != "--in-last"] or (list(ocp_configs.ALL) + list(BOUNDS) + list(RUNTIME) +
                                                      list(NEGATIVE) + list(ADAPTER) + list(CHANNEL) +
                                                      list(NEGATIVE_TOP))
    results = []
    with tempfile.TemporaryDirectory(dir=LIBS.parent.parent) as tmp:
        for n in names:
            if n in ocp_configs.ALL:
                results.append(synth(n, ocp_configs.ALL[n], out_width(n), {}, Path(tmp), in_last))
            elif n in BOUNDS or n in RUNTIME:
                config, width, extra = BOUNDS[n] if n in BOUNDS else RUNTIME[n]
                results.append(synth(n, config, width, extra, Path(tmp), in_last))
            elif n in NEGATIVE and not in_last:
                config, width, extra, message = NEGATIVE[n]
                results.append(synth(n, config, width, extra, Path(tmp), expect=message))
            elif n in ADAPTER and not in_last:
                w, d, u, le = ADAPTER[n]
                masks = {"last_mask": 0x3FC000, "last_value": 0x004000, "error_mask": 0x003000} if u == 22 else {}
                results.append(synth(n, None, w, None, Path(tmp),
                                     text=ocp_wrapper.adapter_wrapper(w, d, u, little_endian=le, **masks)))
            elif n in CHANNEL and not in_last:
                config, in_w, out_w, stream_w, options = CHANNEL[n]
                results.append(synth(n, None, stream_w, None, Path(tmp),
                                     text=ocp_wrapper.channel_wrapper(config, in_w, out_w, stream_w, extra=options)))
            elif n in NEGATIVE_TOP and not in_last:
                make, message = NEGATIVE_TOP[n]
                results.append(synth(n, None, 0, None, Path(tmp), expect=message, text=make()))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
