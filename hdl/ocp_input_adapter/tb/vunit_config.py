# ---------------------------------------------------------------------------------------------------
# Copyright (c) 2026 by Julian Schneider
# Authors: Julian Schneider
# ---------------------------------------------------------------------------------------------------
"""VUnit configurations of ocp_input_adapter_tb.

Every width of the SDU stream (8 to 128 bits) with containers of 1 to 4 bytes (D = 8, 12, 16, 20, 24, 32): the
converter at integer and non-integer ratios, up- and downsizing, and the configurations without converter (one
container per beat). Two configurations use the default masks (UserWidth_g = 1). Five configurations use
little-endian containers (LittleEndian_g, suffix _le): containers of 2 to 4 bytes with and without converter, at
integer and non-integer ratios, up- and downsizing. test_samples, test_faults and test_reset run every configuration,
every second one with input gaps and output stalls; test_rate runs without back pressure.
"""

# (InWidth_g, DynamicRange_g, UserWidth_g, LittleEndian_g)
CONFIGS = [
    (128, 8, 22, False), (128, 12, 22, False), (128, 16, 22, False), (128, 20, 22, False), (128, 32, 22, False),
    (64, 16, 22, False), (64, 20, 22, False),
    (32, 32, 22, False), (32, 20, 22, False), (32, 12, 22, False),
    (16, 16, 22, False), (16, 12, 22, False), (16, 24, 22, False),
    (8, 8, 22, False), (8, 20, 22, False), (8, 32, 22, False),
    (128, 16, 1, False), (16, 16, 1, False),
    (128, 16, 22, True), (64, 20, 22, True), (32, 32, 22, True), (16, 24, 22, True), (8, 12, 22, True),
]


def configure(lib):
    tb = lib.test_bench("ocp_input_adapter_tb")
    for n, (width, d, user, le) in enumerate(CONFIGS):
        name = "w{}_d{}_u{}".format(width, d, user) + ("_le" if le else "")
        gen = {"InWidth_g": width, "DynamicRange_g": d, "UserWidth_g": user, "LittleEndian_g": le}
        bp = dict(gen, InGapPct_g=30, OutStallPct_g=40) if n % 2 else gen
        for test in ("test_samples", "test_faults", "test_reset"):
            tb.test(test).add_config(name=name + ("_bp" if n % 2 else ""), generics=bp)
        tb.test("test_rate").add_config(name=name, generics=gen)
