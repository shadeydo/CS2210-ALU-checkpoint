"""
Integration tests for the CPU
Includes complete fetch-decode-execute

CS 2210 Computer Organization
Clayton Cafiero <cbcafier@uvm.edu>
"""

import pytest

from alu import N_FLAG, Z_FLAG, Alu
from assembler import assemble
from constants import STACK_TOP
from cpu import Cpu, make_cpu
from instruction_set import Instruction
from memory import DataMemory, InstructionMemory
from register_file import RegisterFile


def test_instantiation_without_prog():
    """
    Ensure constructor works as intended
    """
    alu = Alu()
    d_mem = DataMemory()
    i_mem = InstructionMemory()
    regs = RegisterFile()
    c = Cpu(alu=alu, d_mem=d_mem, i_mem=i_mem, regs=regs)
    assert c.running
    assert c.ir == 0
    assert c.sp == STACK_TOP
    assert c.pc == 0
    assert c.decoded == Instruction()


def test_load_program_after_instantiation():
    """
    Ensure we can load a program (once) after instantiation
    """
    alu = Alu()
    d_mem = DataMemory()
    i_mem = InstructionMemory()
    regs = RegisterFile()
    c = Cpu(alu=alu, d_mem=d_mem, i_mem=i_mem, regs=regs)
    prog = [0x1202, 0x1404, 0x6650, 0x68C8, 0x5B0A, 0x0000]
    c.load_program(prog)
    for i in prog:
        c.tick()
        assert int(c.decoded.raw_hex, 16) == i


def test_make_cpu():
    """
    Ensure `make_cpu` helper correctly constructs CPU
    """
    c = make_cpu()
    assert c.running
    assert c.ir == 0
    assert c.sp == STACK_TOP
    assert c.pc == 0
    assert c.decoded == Instruction()


def test_linear_fetch():
    """
    Ensure fetch correctly increments PC and gets correct instructions
    (this without branching / jumps)
    """
    # From linear.asm (no branches, no jumps)
    prog = [0x1202, 0x1404, 0x6650, 0x68C8, 0x5B0A, 0x0000]
    c = make_cpu(prog)
    assert c.pc == 0
    for i, instruction in enumerate(prog, 1):
        c._fetch()  # OK to access in tests
        assert c.ir == instruction
        assert c.pc == i


def test_decode():
    """
    Ensure correct decoding on fetch
    """
    # From linear.asm (no branches, no jumps)
    prog = [0x1202, 0x1404, 0x6650, 0x68C8, 0x5B0A, 0x0000]
    mnems = ["LOADI", "LOADI", "ADD", "ADD", "ADDI", "HALT"]
    c = make_cpu(prog)
    for i, _ in enumerate(prog):
        c._fetch()  # OK to access in tests
        c._decode()  # OK to access in tests
        assert isinstance(c.decoded, Instruction)
        assert c.decoded.mnem == mnems[i]


def test_bne_forward_label():
    """
    Ensure BNE branches correctly on forward label
    """
    prog = assemble(
        [
            "BNE SKIP",  # should branch if Z==0
            "LOADI R0, #99",  # this should be skipped
            "SKIP:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c._alu._flags = 0b0000  # simulate ALU flags from prior op
    c.tick()  # execute branch
    old_flags = c._alu._flags  # OK to access in tests
    assert c.pc == 2  # PC jumped past LOADI to HALT
    assert old_flags == c._alu._flags  # flags unchanged on branch
    c.tick()
    assert c.decoded.mnem == "HALT"


def test_bne_backward_label():
    """
    Ensure BNE branches correctly on backward label
    """
    prog = assemble(
        [
            "LOADI R1 #2",
            "LOADI R2 #1",
            "LOOP:",
            "SUB R1, R2, R1",
            "BNE LOOP",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # SUB
    old_flags = c._alu._flags  # OK to access in tests
    c.tick()
    assert c.pc == 2  # PC jumped back to LOOP
    assert old_flags == c._alu._flags  # flags unchanged on branch
    c.tick()
    assert c.decoded.mnem == "SUB"


def test_beq_forward_label():
    """
    Ensure BEQ branches correctly on forward label
    """
    prog = assemble(
        [
            "BEQ SKIP",  # should branch if Z==1
            "LOADI R0, #99",  # this should be skipped
            "SKIP:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c._alu._flags = 0b0000 | Z_FLAG  # simulate ALU flags from prior op
    old_flags = c._alu._flags  # OK to access in tests
    c.tick()  # execute branch
    assert c.pc == 2  # PC jumped past LOADI to HALT
    assert old_flags == c._alu._flags  # flags unchanged on branch
    c.tick()
    assert c.decoded.mnem == "HALT"


def test_beq_backward_label():
    """
    Ensure BEQ branches correctly on backward label
    """
    prog = assemble(
        [
            "LOADI R1 #3",
            "LOADI R2 #3",
            "LOOP:",
            "SUB R1, R1, R2",
            "BEQ LOOP",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # SUB
    # Now step BEQ and confirm it branches correctly
    old_flags = c._alu._flags  # OK to access in tests
    c.tick()
    assert c.decoded.mnem == "BEQ"
    assert c.pc == 2  # PC jumped back to LOOP
    assert old_flags == c._alu._flags  # flags unchanged on branch
    # One more tick should decode the target instruction
    c.tick()
    assert c.decoded.mnem == "SUB"


def test_blt_forward_label():
    """
    Ensure BLT branches correctly when N==1
    """
    prog = assemble(
        [
            "BLT SKIP",  # should branch if N==1
            "LOADI R0, #99",  # this should be skipped
            "SKIP:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c._alu._flags = N_FLAG  # simulate negative result
    c.tick()  # execute branch
    assert c.pc == 2  # jumped past LOADI
    c.tick()
    assert c.decoded.mnem == "HALT"


def test_blt_not_taken():
    """
    Ensure BLT does not branch when N==0
    """
    prog = assemble(["BLT SKIP", "LOADI R0, #99", "SKIP:", "HALT"])
    c = make_cpu(prog)
    c._alu._flags = 0b0000  # N=0
    c.tick()  # BLT not taken
    assert c.pc == 1  # sequential execution
    c.tick()
    assert c.decoded.mnem == "LOADI"


def test_bge_forward_label():
    """
    Ensure BGE branches correctly when N==0
    """
    prog = assemble(
        [
            "BGE SKIP",  # should branch if N==0
            "LOADI R0, #99",  # this should be skipped
            "SKIP:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c._alu._flags = 0b0000  # N=0
    c.tick()  # execute branch
    assert c.pc == 2  # jumped past LOADI
    c.tick()
    assert c.decoded.mnem == "HALT"


def test_bge_not_taken():
    """
    Ensure BGE does not branch when N==1
    """
    prog = assemble(["BGE SKIP", "LOADI R0, #99", "SKIP:", "HALT"])
    c = make_cpu(prog)
    c._alu._flags = N_FLAG  # N=1
    c.tick()  # BGE not taken
    assert c.pc == 1
    c.tick()
    assert c.decoded.mnem == "LOADI"


def test_beq_not_taken():
    """
    Ensure BEQ does not branch when Z==0
    """
    prog = assemble(["BEQ SKIP", "LOADI R0, #42", "SKIP:", "HALT"])
    c = make_cpu(prog)
    c._alu._flags = 0b0000  # Z=0
    c.tick()  # BEQ not taken
    assert c.pc == 1
    c.tick()
    assert c.decoded.mnem == "LOADI"


def test_bne_not_taken():
    """
    Ensure BNE does not branch when Z==1
    """
    prog = assemble(["BNE SKIP", "LOADI R0, #42", "SKIP:", "HALT"])
    c = make_cpu(prog)
    c._alu._flags = Z_FLAG  # Z=1
    c.tick()  # BNE not taken
    assert c.pc == 1
    c.tick()
    assert c.decoded.mnem == "LOADI"


def test_blt_backward_label():
    """
    Ensure BLT branches correctly on backward label (N==1 from SUB)
    """
    prog = assemble(
        [
            "LOADI R1, #5",
            "LOADI R2, #10",
            "LOOP:",
            "SUB R0, R1, R2",  # 5 - 10 = -5, sets N=1
            "BLT LOOP",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LOADI R2
    c.tick()  # SUB --> N=1
    old_flags = c._alu._flags
    c.tick()  # BLT LOOP --> N=1, branch taken
    assert c.pc == 2  # jumped back to LOOP
    assert old_flags == c._alu._flags  # flags unchanged on branch
    c.tick()
    assert c.decoded.mnem == "SUB"


def test_bge_backward_label():
    """
    Ensure BGE branches correctly on backward label (N==0 from SUB)
    """
    prog = assemble(
        [
            "LOADI R1, #10",
            "LOADI R2, #5",
            "LOOP:",
            "SUB R0, R1, R2",  # 10 - 5 = 5, sets N=0
            "BGE LOOP",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LOADI R2
    c.tick()  # SUB --> N=0
    old_flags = c._alu._flags
    c.tick()  # BGE LOOP --> N=0, branch taken
    assert c.pc == 2  # jumped back to LOOP
    assert old_flags == c._alu._flags  # flags unchanged on branch
    c.tick()
    assert c.decoded.mnem == "SUB"


def test_blt_integration():
    """
    BLT taken: SUB naturally sets N=1, branch skips an instruction
    """
    prog = assemble(
        [
            "LOADI R1, #3",
            "LOADI R2, #7",
            "SUB R0, R1, R2",  # 3 - 7 = -4, N=1
            "BLT DONE",
            "LOADI R5, #0xFF",  # should be skipped
            "DONE:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LOADI R2
    c.tick()  # SUB --> N=1
    c.tick()  # BLT DONE --> taken
    assert c.pc == 5  # skipped LOADI R5
    c.tick()
    assert c.decoded.mnem == "HALT"
    assert c.get_reg(5) == 0  # LOADI R5 was skipped


def test_bge_integration():
    """
    BGE taken: SUB naturally sets N=0, branch skips an instruction
    """
    prog = assemble(
        [
            "LOADI R1, #7",
            "LOADI R2, #3",
            "SUB R0, R1, R2",  # 7 - 3 = 4, N=0
            "BGE DONE",
            "LOADI R5, #0xFF",  # should be skipped
            "DONE:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LOADI R2
    c.tick()  # SUB --> N=0
    c.tick()  # BGE DONE --> taken
    assert c.pc == 5  # skipped LOADI R5
    c.tick()
    assert c.decoded.mnem == "HALT"
    assert c.get_reg(5) == 0  # LOADI R5 was skipped


def _poke(c, addr, value):
    """Test helper: write a data memory cell."""
    c._d_mem.write_enable(True)
    c._d_mem.write(addr, value)


@pytest.mark.parametrize(
    "setup,offset,addr",
    [
        # base register holds -1 (== 0xFFFF)
        (["LOADI R1, #0", "ADDI R1, R1, #-1"], 0, 0xFFFF),
        # 0xFFFF + 1 wraps to 0x0000
        (["LOADI R1, #255", "LUI R1, #255"], 1, 0x0000),
        # 0x0000 - 1 wraps to 0xFFFF
        (["LOADI R1, #0"], -1, 0xFFFF),
        # -1 + 3 = 2, no wrap needed
        (["LOADI R1, #0", "ADDI R1, R1, #-1"], 3, 0x0002),
    ],
)
def test_load_effective_address_wraps(setup, offset, addr):
    """
    Effective addresses are computed modulo 2**16, so a negative base
    register is the same address as its unsigned 16-bit value.
    """
    prog = assemble(setup + [f"LOAD R2, [R1 + #{offset}]"])
    c = make_cpu(prog)
    _poke(c, addr, 0x1234)
    for _ in range(len(setup) + 1):
        c.tick()
    assert c.get_reg(2) == 0x1234


def test_store_effective_address_wraps():
    """
    STORE with base 0xFFFF and offset +1 writes to 0x0000, not 0x10000.
    """
    prog = assemble(
        ["LOADI R1, #255", "LUI R1, #255", "LOADI R2, #42", "STORE R2, [R1 + #1]"]
    )
    c = make_cpu(prog)
    for _ in range(4):
        c.tick()
    assert c._d_mem.read(0x0000) == 42


def test_branch_back_past_zero_wraps_pc():
    """
    B -3 at address 0: PC after fetch is 1, 1 + (-3) wraps to 0xFFFE.
    """
    c = make_cpu([0xD0FD])  # B, imm8 = 0xFD (-3)
    c.tick()
    assert c.pc == 0xFFFE


def test_fetch_wraps_pc_from_top_of_memory():
    """
    Fetching at 0xFFFF leaves PC at 0x0000, not 0x10000.
    """
    c = make_cpu()
    c._i_mem.load_program([0x1000], start_addr=0xFFFF)  # LOADI R0, #0
    c._i_mem.load_program([0x0000], start_addr=0x0000)  # HALT
    c._pc = 0xFFFF  # OK to set in tests
    c.tick()
    assert c.pc == 0x0000
    c.tick()
    assert c.decoded.mnem == "HALT"


@pytest.mark.parametrize(
    "between,taken",
    [
        ([], True),                      # compare, branch: Z=1, taken
        (["MOV R4, R1"], False),         # MOV is ADDI: overwrites flags
        (["ADDI R4, R1, #0"], False),
        (["LOADI R4, #9"], True),        # non-ALU instructions leave flags
        (["LUI R4, #9"], True),
        (["MOV R4, #9"], True),          # MOV Rd, #imm is LOADI: no flags
        (["MOV R4, #0x1234"], True),     # LOADI + LUI: no flags
        (["LOAD R4, [R0 + #0]"], True),
        (["STORE R1, [R0 + #0]"], True),
    ],
)
def test_flags_persist_until_next_alu_instruction(between, taken):
    """
    Flags are implicit state: only ALU instructions (including MOV, which
    is ADDI) change them, so an instruction between a compare and its
    branch can change the outcome.
    """
    prog = assemble(
        ["LOADI R1, #3", "LOADI R2, #3", "SUB R3, R1, R2"]  # Z=1
        + between
        + ["BEQ TAKEN", "LOADI R5, #1", "TAKEN:", "HALT"]
    )
    c = make_cpu(prog)
    while c.running:
        c.tick()
    assert (c.get_reg(5) == 0) == taken


@pytest.mark.parametrize(
    "a,b",
    [
        (1, 2),
        (2, 1),
        (3, 3),
        (-1, 1),
        (1, -1),
        (-5, -3),
        (0x7FFF, -1),       # SUB overflows: result 0x8000, N=1, V=1
        (-0x8000, 1),       # SUB overflows: result 0x7FFF, N=0, V=1
        (-0x8000, 0x7FFF),  # overflows
        (0x7FFF, -0x8000),  # overflows
    ],
)
@pytest.mark.parametrize("branch", ["BLT", "BGE"])
def test_signed_compare_branches(branch, a, b):
    """
    BLT / BGE implement signed comparison (N != V / N == V) after SUB,
    including when the subtraction overflows and N alone would mislead.
    """
    def load(reg, v):
        v &= 0xFFFF
        return [f"LOADI R{reg}, #{v & 0xFF}", f"LUI R{reg}, #{v >> 8}"]

    prog = assemble(
        load(1, a)
        + load(2, b)
        + [
            "SUB R3, R1, R2",
            f"{branch} TAKEN",
            "LOADI R4, #1",  # skipped if branch taken
            "TAKEN:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    while c.running:
        c.tick()
    expect_taken = (a < b) if branch == "BLT" else (a >= b)
    assert (c.get_reg(4) == 0) == expect_taken


@pytest.mark.parametrize(
    "imm,expected",
    [
        ("#0",    0),
        ("#1",    1),
        ("#3",    3),
        ("#127",  127),
        ("#128",  128),   # high bit set: zero-extended, not sign-extended
        ("#200",  200),
        ("#255",  255),   # max 8-bit immediate; 0x00FF, not 0xFFFF
    ],
)
def test_loadi(imm, expected):
    """
    Ensure LOADI zero-extends the immediate and writes to the correct register.
    """
    prog = assemble([f"LOADI R1, {imm}"])
    c = make_cpu(prog)
    c.tick()
    assert c.get_reg(1) == expected


def test_loadi_writes_to_correct_register():
    """
    LOADI must write to rd (from the instruction), not sext(imm).
    imm=#10 zero-extends to 10, which is out of register range — the rd/imm
    swap bug raises IndexError; correct behavior writes 10 to R5 only.
    """
    prog = assemble(["LOADI R5, #10"])
    c = make_cpu(prog)
    c.tick()
    assert c.get_reg(5) == 10
    assert c.get_reg(1) == 0


def test_loadi_overwrites_upper_byte():
    """
    LOADI zero-extends, so it replaces the whole register, including any
    upper byte set earlier by LUI.
    """
    c = make_cpu(assemble(["LUI R2, #0xAB", "LOADI R2, #0xCD"]))
    c.tick()
    c.tick()
    assert c.get_reg(2) == 0x00CD


def test_loadi_lui_builds_negative_constant():
    """
    Idiom for a 16-bit constant: LOADI for the low byte, LUI for the high.
    """
    c = make_cpu(assemble(["LOADI R1, #0xFB", "LUI R1, #0xFF"]))
    c.tick()
    c.tick()
    assert c.get_reg(1) & 0xFFFF == 0xFFFB  # -5 in 16-bit two's complement


def test_loadi_does_not_change_flags():
    """
    LOADI doesn't use the ALU, so a preceding compare's flags survive it.
    """
    c = make_cpu(
        assemble(["LOADI R1, #1", "SUB R2, R1, R1", "LOADI R3, #200", "HALT"])
    )
    c.tick()
    c.tick()  # SUB sets Z
    c.tick()  # LOADI
    assert c._alu.zero
    assert not c._alu.negative


@pytest.mark.parametrize(
    "prog,reg,expected",
    [
        (["LOADI R1, #0", "LUI R1, 128"], 1, 0x8000),
        (["LOADI R1, #0xAB", "LUI R1, #0xCD"], 1, 0xCDAB),
    ],
)
def test_lui(prog, reg, expected):
    """
    Ensure LUI writes correctly to upper byte of specified register, and
    combined result (upper and lower bytes) is correct.
    """
    prog = assemble(prog)
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LUI
    # Interpret as unsigned
    assert c._regs.execute(ra=reg) == (expected, None)



def test_add():
    """
    Ensure ADD writes correct result to specified register
    """
    prog = assemble(["LOADI R1, #3", "LOADI R2, #2", "ADD R3, R1, R2"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # ADD
    assert c._regs.execute(ra=3) == (5, None)  # OK to access in tests


@pytest.mark.parametrize(
    "a,imm,expected",
    [
        (3,   4,    7),   # positive + positive
        (3,  -1,    2),   # decrement -- catches missing sext
        (0,  -1,   -1),   # zero base with negative immediate
        (5,  -5,    0),   # sum to zero
        (3, -32,  -29),   # min 6-bit signed immediate
        (0,  31,   31),   # max 6-bit signed immediate
    ],
)
def test_addi(a, imm, expected):
    """
    Ensure ADDI sign-extends the immediate and writes the correct result.
    """
    prog = assemble([f"LOADI R1, #{a}", f"ADDI R5, R1, #{imm}"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # ADDI
    assert c.get_reg(5) == expected


def test_addi_writes_to_correct_register():
    """
    ADDI must write to rd (from the instruction), not sext(imm).
    imm=#2 sign-extends to 2 — the rd/imm swap would write to R2 instead of R5.
    """
    prog = assemble(["LOADI R1, #10", "ADDI R5, R1, #2"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # ADDI
    assert c.get_reg(5) == 12
    assert c.get_reg(2) == 0


def test_and():
    """
    Ensure AND writes correct result to specified register
    """
    prog = assemble(["LOADI R1, #5", "LOADI R2, #10", "AND R3, R1, R2"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # AND
    assert c._regs.execute(ra=3) == (0, None)  # OK to access in tests


def test_or():
    """
    Ensure OR writes correct result to specified register
    """
    prog = assemble(["LOADI R1, #5", "LOADI R2, #10", "OR R3, R1, R2"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # OR
    assert c._regs.execute(ra=3) == (15, None)  # OK to access in tests


def test_xor():
    """
    Ensure XOR writes correct result to specified register and sets no flags
    for a positive, non-zero result.
    """
    prog = assemble(
        ["LOADI R1, #0b10101010", "LOADI R2, #0b11001100", "XOR R3, R1, R2"]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # XOR
    assert c._regs.execute(ra=3) == (0b01100110, None)
    assert not c._alu.zero
    assert not c._alu.negative
    assert not c._alu.carry  # logic ops never touch carry


def test_xor_self_clears():
    """
    XOR of a register with itself should produce zero and set Z flag.
    """
    prog = assemble(["LOADI R1, #0xFF", "XOR R2, R1, R1"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # XOR
    assert c._regs.execute(ra=2) == (0, None)
    assert c._alu.zero
    assert not c._alu.negative
    assert not c._alu.carry


def test_xor_sets_negative_flag():
    """
    XOR result with MSB set should set N flag.
    """
    # 0xAAAA ^ 0x5555 = 0xFFFF --> -1, N=1
    prog = assemble(
        [
            "LOADI R1, #0xAA",
            "LUI R1, #0xAA",
            "LOADI R2, #0x55",
            "LUI R2, #0x55",
            "XOR R3, R1, R2",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LUI R1 --> R1 = 0xAAAA
    c.tick()  # LOADI R2
    c.tick()  # LUI R2 --> R2 = 0x5555
    c.tick()  # XOR
    assert c._regs.execute(ra=3) == (-1, None)  # 0xFFFF as signed
    assert c._alu.negative
    assert not c._alu.zero
    assert not c._alu.carry


def test_shift_left():
    """
    Ensure SHFT (left) writes correct result to specified register
    """
    prog = assemble(["LOADI R1, #5", "LOADI R2, #4", "SHFT R3, R1, R2"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # SHFT
    # 0b0101 << 4 = 0b1010000
    assert c._regs.execute(ra=3) == (0b1010000, None)  # OK to access in tests


def test_shift_right():
    """
    Ensure SHFT (right) writes correct result to specified register
    """
    prog = assemble(
        ["LOADI R1, #128", "LUI R1, #0", "LOADI R2, #5", "LUI R2, #128", "SHFT R3, R1, R2"]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI R1
    c.tick()  # LUI R1, #0  -- zero-extend: R1 = 0x0080 = 128
    c.tick()  # LOADI R2
    c.tick()  # LUI R2
    c.tick()  # SHFT
    assert c._regs.execute(ra=3) == (4, None)  # OK to access in tests


def test_store_with_nonzero_offset():
    """
    Ensure STORE correctly uses a non-zero address offset.
    """
    prog = assemble(
        [
            "LOADI R1, #0x2A",      # data (0x2A = 42, no sign-extension issue)
            "LOADI R2, #0x0",       # base addr
            "STORE R1, [R2 + #5]",  # store to [R2 + 5] = address 5
            "LOAD R3, [R2 + #5]",   # load from address 5 into R3
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI (data)
    c.tick()  # LOADI (base)
    c.tick()  # STORE
    assert c._d_mem.read(5) == 0x2A
    c.tick()  # LOAD
    assert c._regs.execute(ra=3) == (0x2A, None)


def test_load_uninitialized():
    """
    Ensure load from uninitialized address loads zero (default)
    """
    prog = assemble(["LOADI R1, #0x0", "LOAD R2, [R1 + #0]"])
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOAD
    assert c._regs.execute(ra=2) == (0x0, None)  # OK to access in tests


def test_load_store():
    """
    Ensure load / store round-trip
    """
    prog = assemble(
        [
            "LOADI R1, #0x2A     ; data (0x2A = 42, no sign-extension issue)",
            "LOADI R2, #0x0      ; base addr",
            "STORE R1, [R2 + #0]  ; store data in R1 to [R2 + #0]",
            "LOAD R3, [R2 + #0]   ; load from [R2 + #0] into R3",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI (data)
    assert c._regs.execute(ra=1) == (0x2A, None)  # OK to access in tests
    c.tick()  # LOADI (target adddress)
    assert c._regs.execute(ra=2) == (0x0, None)  # OK to access in tests
    c.tick()  # STORE
    assert c._d_mem.read(0x0) == 0x2A  # OK to access in tests
    c.tick()  # LOAD (check round trip)
    assert c._regs.execute(ra=3) == (0x2A, None)  # OK to access in tests


@pytest.mark.parametrize(
    "instr",
    [
        0x0000,  # HALT
        0x1000,  # LOADI
        0x2120,  # LUI
        0x3545,  # LOAD  (rd=2, ra=5, offset=5; offset fits in 6-bit signed)
        0x4A16,  # STORE
        0x5B3E,  # ADDI
        0x6640,  # ADD
        0x78B8,  # SUB
        0x8CC0,  # AND
        0x9098,  # OR
        0xA298,  # XOR
        0xB550,  # SHFT
        0xC040,  # BEQ (Bcond cc=0b00, imm=4)
        0xC044,  # BNE (Bcond cc=0b01, imm=4)
        0xC048,  # BLT (Bcond cc=0b10, imm=4)
        0xC04C,  # BGE (Bcond cc=0b11, imm=4)
        0xD0F6,  # B
        0xE380,  # CALL
        # RET omitted: raises RuntimeError on empty stack (see test_ret_without_call_raises)
    ],
)
def test_opcode_smoke(instr):
    """
    Test representatives of each opcode
    """
    prog = [instr]
    c = make_cpu(prog)
    c.tick()  # [instr]


def test_call_ret():
    """
    Test RET after CALL
    """
    prog = assemble(["CALL FOO", "HALT", "FOO:", "RET"])
    c = make_cpu(prog)
    assert c.pc == 0
    assert c.sp == STACK_TOP
    initial_flags = c._alu._flags  # OK to access in tests
    c.tick()  # CALL FOO
    assert c.decoded.mnem == "CALL"
    assert c.pc == 2
    assert c.sp == STACK_TOP - 1
    assert c._d_mem.read(STACK_TOP - 1) == 1
    # assert c._d_mem.read(STACK_TOP) == 0  # PC was stored (return addr)
    assert c._alu._flags == initial_flags  # OK to access in tests
    c.tick()  # RET
    assert c.decoded.mnem == "RET"
    assert c.pc == 1
    assert c.sp == STACK_TOP  # SP restored
    assert c._alu._flags == initial_flags  # OK to access in tests
    c.tick()  # HALT
    assert not c.running
    assert c.pc == 2
    assert c.sp == STACK_TOP  # SP restored


def test_nested_call_ret():
    """
    Ensure nested calls work correctly
    """
    prog = assemble(
        [
            "CALL F",
            "HALT",
            "F:",
            "CALL G",
            "RET",
            "G:",
            "RET",
        ]
    )

    c = make_cpu(prog)
    TOP = STACK_TOP

    c.tick()
    assert c.decoded.mnem == "CALL"
    assert c.pc == 2  # jumps to F
    assert c.sp == TOP - 1
    assert c._d_mem.read(TOP - 1) == 1  # OK to access in tests

    c.tick()
    assert c.decoded.mnem == "CALL"
    assert c.pc == 4  # jumps to G
    assert c.sp == TOP - 2
    assert c._d_mem.read(TOP - 2) == 3  # OK to access in tests

    c.tick()
    assert c.decoded.mnem == "RET"  # OK to access in tests
    assert c.pc == 3  # return from G
    assert c.sp == TOP - 1

    c.tick()
    assert c.decoded.mnem == "RET"  # OK to access in tests
    assert c.pc == 1  # return from F
    assert c.sp == TOP

    c.tick()
    assert c.decoded.mnem == "HALT"  # OK to access in tests
    assert not c.running


def test_ret_without_call_raises():
    """
    RET with empty stack (no prior CALL) should raise RuntimeError.
    """
    prog = assemble(["RET"])
    c = make_cpu(prog)
    with pytest.raises(RuntimeError, match="Stack underflow"):
        c.tick()


def test_ret_after_stack_exhausted_raises():
    """
    RET after matching CALL/RET pair leaves stack empty;
    a second RET should raise RuntimeError.
    """
    prog = assemble(["CALL FOO", "RET", "FOO:", "RET"])
    c = make_cpu(prog)
    c.tick()  # CALL FOO -- pushes return address, jumps to FOO
    c.tick()  # RET at FOO -- returns to second instruction, stack now empty
    assert c.sp == STACK_TOP
    with pytest.raises(RuntimeError, match="Stack underflow"):
        c.tick()  # RET with empty stack


def test_sp_is_r7_initialized_to_stack_top():
    """
    The stack pointer is architectural: R7, initialized to STACK_TOP.
    """
    c = make_cpu(assemble(["HALT"]))
    assert c.get_reg(7) == STACK_TOP
    assert c.sp == STACK_TOP


def test_call_and_ret_update_r7():
    """
    CALL decrements R7 and RET increments it; .sp is just a view of R7.
    """
    c = make_cpu(assemble(["CALL F", "HALT", "F:", "RET"]))
    c.tick()  # CALL
    assert c.get_reg(7) == STACK_TOP - 1
    assert c.sp == STACK_TOP - 1
    assert c._d_mem.read(STACK_TOP - 1) == 1  # return address
    c.tick()  # RET
    assert c.get_reg(7) == STACK_TOP


def test_call_and_ret_do_not_touch_flags():
    """
    CALL and RET adjust R7 without the ALU, so flags survive them.
    """
    c = make_cpu(
        assemble(
            [
                "LOADI R1, #3",
                "SUB R2, R1, R1",  # Z=1
                "CALL F",
                "BEQ DONE",  # still Z=1 after CALL and RET
                "LOADI R5, #1",  # skipped if branch taken
                "DONE:",
                "HALT",
                "F:",
                "RET",
            ]
        )
    )
    while c.running:
        c.tick()
    assert c.get_reg(5) == 0


def test_call_overflows_stack():
    """
    The stack holds 255 words (0xFF00 to 0xFFFE). The 256th CALL raises.
    """
    c = make_cpu(assemble(["F:", "CALL F"]))
    for _ in range(255):
        c.tick()
    assert c.sp == 0xFF00
    with pytest.raises(RuntimeError, match="Stack overflow"):
        c.tick()
    assert c.sp == 0xFF00  # SP unchanged by the failed CALL


def test_store_and_load_in_stack_region():
    """
    The stack region is ordinary data memory: STORE and LOAD through R7
    work, so frames can hold saved registers and locals.
    """
    c = make_cpu(
        assemble(
            [
                "LOADI R1, #42",
                "ADDI R7, R7, #-2",  # allocate a two-word frame
                "STORE R1, [R7 + #1]",
                "LOADI R1, #0",
                "LOAD R2, [R7 + #1]",
                "ADDI R7, R7, #2",  # free the frame
                "HALT",
            ]
        )
    )
    while c.running:
        c.tick()
    assert c.get_reg(2) == 42
    assert c.sp == STACK_TOP


def test_ret_pops_from_adjusted_sp():
    """
    RET uses whatever R7 holds: a program that pushes its own word with
    ADDI/STORE and pops it again before RET returns correctly.
    """
    c = make_cpu(
        assemble(
            [
                "CALL F",
                "HALT",
                "F:",
                "ADDI R7, R7, #-1",
                "STORE R1, [R7 + #0]",  # scratch word above the return address
                "ADDI R7, R7, #1",
                "RET",
            ]
        )
    )
    while c.running:
        c.tick()
    assert c.sp == STACK_TOP
    assert c.pc == 2  # halted at the HALT after CALL


@pytest.mark.parametrize(
    "value,bits,expected",
    [
        # boundaries
        (0x0000, 16, 0),      # 0
        (0x7FFF, 16, 32767),  # max positive
        (0x8000, 16, -32768), # min negative
        (0xFFFF, 16, -1),     # -1
        (0x00, 8, 0),         # 0 (8-bit)
        (0x7F, 8, 127),       # max positive (8-bit)
        (0x80, 8, -128),      # min negative (8-bit)
        (0xFF, 8, -1),        # -1 (8-bit)
        # positive range
        (0x0001, 16, 1),
        (0x4000, 16, 16384),
        (0x3FFF, 16, 16383),
        (0x01, 8, 1),
        (0x40, 8, 64),
        # negative range
        (0x8001, 16, -32767),
        (0x8002, 16, -32766),
        (0xFFFE, 16, -2),
        (0x81, 8, -127),
        (0x82, 8, -126),
    ],
)
def test_sext(value, bits, expected):
    """
    Ensure sext() behaves correctly across boundaries, positive, and negative ranges
    """
    assert Cpu.sext(value, bits) == expected



def test_branch_forward_plus_one():
    """
    Ensure correct branch forward by one
    """
    prog = assemble(
        [
            "B SKIP",  # offset + 1
            "LOADI R1, #99",
            "SKIP:",
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()
    assert c.pc == 2


def test_branch_backward_minus_one():
    """
    Ensure correct branch backward by one
    """
    prog = assemble(
        [
            "LOADI R1, #0",
            "LOOP:",
            "B LOOP",  # offset = -1
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # B LOOP
    assert c.pc == 1


def test_branch_max_forward():
    """
    Our ISA limits the size of jumps.
    Jump from instruction 0 to instruction 32 (max).
    """
    asm = ["B FAR"]
    asm += ["LOADI R0, #0"] * 31  # fill
    asm += ["FAR:", "HALT"]
    prog = assemble(asm)

    c = make_cpu(prog)
    c.tick()  # B FAR

    assert c.pc == 32
    c.tick()
    assert c.decoded.mnem == "HALT"


def test_branch_max_backward():
    """
    Our ISA limits the size of jumps.
    Jump from instruction 0 to instruction -31 (max).
    """
    asm = (
        [
            "ADDI R0, R0, #0",  # because we don't have a NOP
            "LOOP:",
        ]
        + ["ADDI R0, R0, #0"] * 30
        + [
            "B LOOP",  # With PC = 32, offset must be -31
            "HALT",
        ]
    )

    prog = assemble(asm)
    c = make_cpu(prog)
    for _ in range(32):
        c.tick()
    c.tick()

    assert c.pc == 2  # backward target


def test_branch_self_loop():
    """
    Ensure infinite loop is infinite!
    """
    prog = assemble(
        [
            "LOOP:",
            "B LOOP",
        ]
    )
    c = make_cpu(prog)
    c.tick()
    c.tick()

    # It should loop forever at PC = 0
    assert c.pc == 0


def test_sub_logic():
    prog = assemble(
        [
            "LOADI R5, #32",  # a
            "LOADI R6, #16",  # b
            "SUB R7, R5, R6",  # a - b
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()  # LOADI
    c.tick()  # LOADI
    c.tick()  # SUB
    assert c.get_reg(7) == 16  # a - b = 16


def test_subtract_mutation_order():
    prog = assemble(
        [
            "LOADI R5, #32",  # a = 32
            "LOADI R6, #16",  # b = 16
            "SUB R6, R6, R5",  # b = b - a => should be -16 (0xFFF0)
            "HALT",
        ]
    )
    c = make_cpu(prog)
    c.tick()
    c.tick()
    c.tick()
    assert c.get_reg(6) == -16


def test_and_resets_negative_flag():
    prog = assemble(
        [
            "LOADI R1, #0",
            "LOADI R2, #0",
            "SUB R3, R1, R2",  # zero result, flags: Z=1, N=0
            "LOADI R1, #1",
            "SUB R3, R2, R1",  # negative result, flags: N=1, Z=0
            "AND R4, R2, R2",  # 0 & 0 --> should set Z=1, N=0
            "HALT",
        ]
    )
    c = make_cpu(prog)
    assert not c._alu.zero
    assert not c._alu.negative
    assert not c._alu.carry
    assert not c._alu.overflow
    c.tick()
    c.tick()
    c.tick()
    assert c._alu.zero
    assert not c._alu.negative
    assert c._alu.carry
    assert not c._alu.overflow
    c.tick()
    c.tick()
    assert not c._alu.zero
    assert c._alu.negative
    assert not c._alu.carry
    assert not c._alu.overflow
    c.tick()
    assert c._alu.zero
    assert not c._alu.negative
    assert not c._alu.carry
    assert not c._alu.overflow
