"""
Tests for max of three values via subroutine call (call_with_args.asm)

CS 2210 Computer Organization
Clayton Cafiero <cbcafier@uvm.edu>
"""

import os
import sys

import pytest

module_dir = os.path.abspath(".")
sys.path.insert(0, module_dir)

from assembler import assemble  # noqa: E402
from asm_util import patch_inputs  # noqa: E402
from constants import STACK_TOP  # noqa: E402
from cpu import make_cpu  # noqa: E402

with open("asm/call_with_args.asm") as fh:
    prog = fh.readlines()

cases = [
    pytest.param(3, 7, 5, 7, id="3, 7, 5 --> 7"),
    pytest.param(7, 3, 5, 7, id="7, 3, 5 --> 7"),
    pytest.param(5, 5, 5, 5, id="5, 5, 5 --> 5"),
    pytest.param(1, 2, 3, 3, id="1, 2, 3 --> 3"),
    pytest.param(3, 2, 1, 3, id="3, 2, 1 --> 3"),
    pytest.param(-1, -2, -3, -1, id="-1, -2, -3 --> -1"),
    pytest.param(-5, 0, 5, 5, id="-5, 0, 5 --> 5"),
]


@pytest.mark.parametrize("immed_a,immed_b,immed_c,expected", cases)
def test_max3(immed_a, immed_b, immed_c, expected):
    this_prog = patch_inputs(prog, {1: immed_a, 2: immed_b, 5: immed_c})
    c = make_cpu(assemble(this_prog))
    while c.running:
        c.tick()
    assert c.get_reg(3) == expected
    assert c.sp == STACK_TOP  # stack balanced after two calls
