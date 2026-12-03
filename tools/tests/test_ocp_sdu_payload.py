# ---------------------------------------------------------------------------------------------------
# Copyright (c) 2026 by Julian Schneider
# Authors: Julian Schneider
# ---------------------------------------------------------------------------------------------------
"""Tests of the SDU byte stream of the reference model (ocp_model.sdu_payload), the input format of ocp_channel.

- A container has ceil(D/8) bytes; the value is in its D least significant bits, two's complement for signed samples.
- Big-endian containers (the default) put the most significant byte first, little-endian containers
  (little_endian=True, LittleEndian_g) the least significant byte first.

Run: python -m pytest tools/tests
"""

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import ocp_model  # noqa: E402


@pytest.mark.parametrize("d, samples, big, little", [
    (8, [0x12, 0xFF], "12ff", "12ff"),
    (12, [0xABC, 0x001], "0abc0001", "bc0a0100"),
    (16, [0x1234], "1234", "3412"),
    (20, [0xABCDE], "0abcde", "debc0a"),
    (24, [0x123456], "123456", "563412"),
    (32, [0x89ABCDEF], "89abcdef", "efcdab89"),
])
def test_byte_order(d, samples, big, little):
    cfg = {"large_d": d}
    assert ocp_model.sdu_payload(cfg, samples).hex() == big
    assert ocp_model.sdu_payload(cfg, samples, little_endian=False).hex() == big
    assert ocp_model.sdu_payload(cfg, samples, little_endian=True).hex() == little


def test_signed_samples():
    # Two's complement in the D least significant bits, the bits above D zero
    cfg = {"large_d": 12}
    assert ocp_model.sdu_payload(cfg, [-1, -2048]).hex() == "0fff0800"
    assert ocp_model.sdu_payload(cfg, [-1, -2048], little_endian=True).hex() == "ff0f0008"
