"""
Tests for recursive factorial (factorial.asm)

CS 2210 Computer Organization
Clayton Cafiero <cbcafier@uvm.edu>
"""

import math
import os
import sys

import pytest

module_dir = os.path.abspath(".")
sys.path.insert(0, module_dir)

from asm_util import patch_inputs  # noqa: E402
from assembler import assemble  # noqa: E402
from constants import STACK_TOP  # noqa: E402
from cpu import make_cpu  # noqa: E402

with open("asm/factorial.asm") as fh:
    prog = fh.readlines()


def run(n):
    c = make_cpu(assemble(patch_inputs(prog, {1: n})))
    while c.running:
        c.tick()
    return c


@pytest.mark.parametrize("n", range(9))
def test_factorial(n):
    c = run(n)
    assert c.get_reg(2) & 0xFFFF == math.factorial(n)


def test_stack_balanced():
    c = run(8)
    assert c.sp == STACK_TOP
