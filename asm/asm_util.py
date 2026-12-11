"""
Helpers for the asm/*_test.py files.

LOADI zero-extends an 8-bit immediate, so test inputs outside 0..255
need a LOADI/LUI pair. `patch_inputs` rewrites the input-loading lines
of a program accordingly.

Programs mark their input-loading lines with a trailing `; @input Rn`
comment. A program may mark one line (LOADI only) or two (a LOADI/LUI
pair) for the same register.

CS 2210 Computer Organization
Clayton Cafiero <cbcafier@uvm.edu>
"""

import re

_MARKER = re.compile(r";.*@input\s+R([0-7])\b")


def patch_inputs(prog, inputs):
    """
    Return a copy of `prog` (list of source lines) in which the lines
    marked `@input Rn` are replaced by a LOADI/LUI pair that loads the
    16-bit value (signed or unsigned) given by `inputs[n]`.

    `inputs` maps register number --> value. Raises KeyError if a
    requested register has no `@input` marker in the program.
    """
    out = []
    done = set()
    for line in prog:
        m = _MARKER.search(line)
        reg = int(m.group(1)) if m else None
        if reg is None or reg not in inputs:
            out.append(line)
            continue
        if reg not in done:  # replace first marked line; drop the rest
            value = inputs[reg] & 0xFFFF
            out.append(f"    LOADI R{reg}, #{value & 0xFF}\n")
            out.append(f"    LUI   R{reg}, #{value >> 8}\n")
            done.add(reg)
    missing = set(inputs) - done
    if missing:
        raise KeyError(f"No @input marker for R{sorted(missing)}")
    return out
