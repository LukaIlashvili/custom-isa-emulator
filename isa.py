"""
Shared constants and bit-field helpers for the Custom 16-Bit ISA.
Source of truth: SPEC.md
"""

from typing import Dict, Set

# Architecture limits
WORD_MASK: int = 0xFFFF
NUM_REGS: int = 8
MEMORY_SIZE: int = 256
IMM9_MASK: int = 0x1FF

# Opcodes (4-bit: 0x0 - 0xF)
OPCODES: Dict[str, int] = {
    "NOP": 0x0,
    "LDI": 0x1,
    "MOV": 0x2,
    "ADD": 0x3,
    "SUB": 0x4,
    "AND": 0x5,
    "OR": 0x6,
    "CMP": 0x7,
    "LOAD": 0x8,
    "STORE": 0x9,
    "JMP": 0xA,
    "JZ": 0xB,
    "HALT": 0xF,
}

# Reverse lookup: opcode int -> mnemonic string
MNEMONICS: Dict[int, str] = {code: name for name, code in OPCODES.items()}

# Register map: name -> index (0..7)
REGISTERS: Dict[str, int] = {f"R{i}": i for i in range(NUM_REGS)}

# Instruction format groups
R_TYPE_OPS: Set[str] = {"NOP", "MOV", "ADD", "SUB", "AND", "OR", "CMP", "HALT"}
I_TYPE_OPS: Set[str] = {"LDI", "LOAD", "STORE", "JMP", "JZ"}


def decode_instruction(instr: int) -> Dict[str, int | str]:
    """Decode a 16-bit instruction word into its bit fields."""
    word = instr & WORD_MASK
    opcode = (word >> 12) & 0xF
    rd = (word >> 9) & 0x7
    rs1 = (word >> 6) & 0x7
    rs2 = (word >> 3) & 0x7
    imm9 = word & IMM9_MASK

    return {
        "raw": word,
        "opcode": opcode,
        "mnemonic": MNEMONICS.get(opcode, "UNKNOWN"),
        "rd": rd,
        "rs1": rs1,
        "rs2": rs2,
        "imm9": imm9,
    }