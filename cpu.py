"""
Catamount Processing Unit
A toy 16-bit Harvard architecture CPU.

CS 2210 Computer Organization
Clayton Cafiero <cbcafier@uvm.edu>

Deirdre Kaniewski, Shade Rothkopf
"""

from alu import Alu
from constants import SP_REG, STACK_BASE, STACK_TOP, WORD_MASK
from instruction_set import Instruction
from memory import DataMemory, InstructionMemory
from register_file import RegisterFile


class Cpu:
    """
    Catamount Processing Unit
    """

    def __init__(self, *, alu, regs, d_mem, i_mem):
        """
        Initializer called by constructor
        """
        self._i_mem = i_mem
        self._d_mem = d_mem
        self._regs = regs
        self._alu = alu
        self._pc = 0  # program counter
        self._ir = 0  # instruction register
        self._decoded = Instruction()
        self._halt = False
        # The stack pointer is architectural: R7 (SP_REG). CALL and RET use
        # it implicitly; programs may read and adjust it like any register.
        self._regs.execute(rd=SP_REG, data=STACK_TOP, write_enable=True)

    @property
    def running(self):
        return not self._halt

    @property
    def pc(self):
        return self._pc

    @property
    def sp(self):
        """
        Stack pointer: the value of R7, as an unsigned 16-bit address.
        """
        return self.get_reg(SP_REG) & WORD_MASK

    @property
    def ir(self):
        return self._ir

    @property
    def decoded(self):
        return self._decoded

    def get_reg(self, r):
        """
        Public accessor (getter) for single register value.
        """
        return self._regs.execute(ra=r)[0]

    def tick(self):
        """
        Fetch-decode-execute
        """
        if not self._halt:
            self._fetch()
            self._decode()

            # execute...
            match self._decoded.mnem:
                case "LOADI":
                    rd = self._decoded.rd
                    data = self._decoded.imm & 0x00FF
                    self._regs.execute(rd=rd, data=data, write_enable=True)
                case "LUI":
                    # Load upper immediate (shifted left by 8 bits)
                    rd = self._decoded.rd
                    upper = self._decoded.imm << 8
                    lower, _ = self._regs.execute(ra=rd)
                    lower &= 0x00FF  # clear upper bits
                    data = upper | lower
                    self._regs.execute(rd=rd, data=data, write_enable=True)
                case "LOAD":
                    # Rd <-- MEM[(Ra + signextend(addr6)) mod 2^16]
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    offset = self.sext(self._decoded.addr, 6)
                    address, _ = self._regs.execute(ra=ra)
                    data = self._d_mem.read((address+offset) % 0x10000)
                    self._regs.execute(rd=rd,data=data, write_enable=True)
                case "STORE":
                    # MEM[(Rb + signextend(addr6)) mod 2^16] <-- Ra
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    offset = self.sext(self._decoded.addr, 6)
                    data, address = self._regs.execute(ra=ra,rb=rb)
                    self._d_mem.write_enable(True)
                    self._d_mem.write((address+offset) % 0x10000, data)
                case "ADDI":
                    self._alu.set_op("ADD")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    imm = self.sext(self._decoded.imm,6)
                    ra_val, _ = self._regs.execute(ra=ra)
                    result = self._alu.execute(ra_val, imm)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "ADD":
                    self._alu.set_op("ADD")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "SUB":
                    self._alu.set_op("SUB")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "AND":
                    self._alu.set_op("AND")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "OR":
                    self._alu.set_op("OR")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "XOR":
                    self._alu.set_op("XOR")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "SHFT":
                    self._alu.set_op("SHFT")
                    rd = self._decoded.rd
                    ra = self._decoded.ra
                    rb = self._decoded.rb
                    op_a, op_b = self._regs.execute(ra=ra, rb=rb)
                    result = self._alu.execute(op_a, op_b)
                    self._regs.execute(rd=rd, data=result, write_enable=True)
                case "BEQ":
                    if self._alu.zero:
                        offset = self.sext(self._decoded.imm, 8)
                        self._pc += offset  # take branch
                case "BNE":
                    if self._alu.zero == 0:
                        self._pc += self.sext(self._decoded.imm, 8)
                case "BLT":
                    if self._alu.negative != self._alu.overflow:
                        self._pc += self.sext(self._decoded.imm, 8)
                case "BGE":
                    if self._alu.negative == self._alu.overflow:
                        self._pc += self.sext(self._decoded.imm, 8)
                case "B":
                    self._pc += self.sext(self._decoded.imm, 8)
                    self._pc %= 0x10000
                case "CALL":
                    # Grow stack downward: SP <-- SP - 1 (SP is R7)
                    sp = (self.sp - 1) & WORD_MASK
                    if sp < STACK_BASE:
                        raise RuntimeError("Stack overflow on CALL")
                    self._set_sp(sp)
                    # PC is incremented immediately upon fetch so already
                    # pointing to next instruction, which is return address.
                    ret_addr = self._pc  # explicit
                    self._d_mem.write_enable(True)
                    # push return address...
                    self._d_mem.write(sp, ret_addr)
                    offset = self._decoded.imm
                    self._pc += self.sext(offset, 8)  # jump to target
                case "RET":
                    # Raise RuntimeError("Stack underflow on RET") if the
                    # stack is empty (SP >= STACK_TOP)
                    # Get return address from memory via SP (R7)
                    # Increment SP (use self._set_sp)
                    # Update PC
                    if self.sp >= STACK_TOP:
                        raise RuntimeError("Stack underflow on RET")
                    ret_addr = self._d_mem.read(self.sp)
                    self._set_sp(self.sp + 1)
                    self._pc = ret_addr
                case "HALT":
                    self._halt = True
                case _:  # default
                    raise ValueError(
                        "Unknown mnemonic: " + str(self._decoded) + "\n" + str(self._ir)
                    )

            return True
        return False

    def _set_sp(self, value):
        """
        Write the stack pointer (R7). Not an ALU operation, so the
        flags are untouched.
        """
        self._regs.execute(rd=SP_REG, data=value & WORD_MASK, write_enable=True)

    def _decode(self):
        """
        We're effectively delegating decoding to the Instruction class.
        """
        self._decoded = Instruction(raw=self._ir)

    def _fetch(self):
        self._ir = self._i_mem.read(self._pc)
        self._pc += 1
        # wrap around!
        self._pc %= 0x10000 

        
    def load_program(self, prog):
        self._i_mem.load_program(prog)

    @staticmethod
    def sext(value, bits=16):
        mask = (1 << bits) - 1
        value &= mask
        sign_bit = 1 << (bits - 1)
        return (value ^ sign_bit) - sign_bit


# Helper function
def make_cpu(prog=None):
    alu = Alu()
    d_mem = DataMemory()
    i_mem = InstructionMemory()
    if prog:
        i_mem.load_program(prog)
    regs = RegisterFile()
    return Cpu(alu=alu, d_mem=d_mem, i_mem=i_mem, regs=regs)
