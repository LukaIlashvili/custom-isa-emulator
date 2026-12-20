"""
Encoder: two-pass label resolution and bit-packing of parsed instructions
into 16-bit machine words.
Source of truth: SPEC.md
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence

from assembler.parser import ParsedInstruction, parse
from isa import IMM9_MASK, MEMORY_SIZE, OPCODES, REGISTERS

MAX_IMMEDIATE: int = 255
MAX_PROGRAM_SIZE: int = IMM9_MASK + 1

# Operand kinds: r = register, i = immediate (0-255), a = RAM address, j = jump target
OPERAND_KINDS: Dict[str, str] = {
    "NOP": "",
    "LDI": "ri",
    "MOV": "rr",
    "ADD": "rrr",
    "SUB": "rrr",
    "AND": "rrr",
    "OR": "rrr",
    "CMP": "rr",
    "LOAD": "ra",
    "STORE": "ra",
    "JMP": "j",
    "JZ": "j",
    "HALT": "",
}

LABEL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class EncodeError(ValueError):
    """Raised when a parsed instruction cannot be packed into a 16-bit word."""

    def __init__(self, message: str, line_number: Optional[int] = None) -> None:
        self.line_number = line_number
        super().__init__(f"Line {line_number}: {message}" if line_number is not None else message)


def build_label_table(instructions: Sequence[ParsedInstruction]) -> Dict[str, int]:
    """Pass 1: map each label (case-insensitive) to its instruction address."""
    labels: Dict[str, int] = {}
    for address, instr in enumerate(instructions):
        if instr.label is None:
            continue
        key = instr.label.upper()
        if key in labels:
            raise EncodeError(f"Duplicate label '{instr.label}'", instr.line_number)
        labels[key] = address
    return labels


def _register(operand: object) -> int:
    if isinstance(operand, str) and operand.upper() in REGISTERS:
        return REGISTERS[operand.upper()]
    raise EncodeError(f"Expected a register (R0-R7), got {operand!r}")


def _number(operand: object, limit: int, what: str) -> int:
    if isinstance(operand, bool) or not isinstance(operand, int):
        raise EncodeError(f"Expected {what} (0-{limit - 1}), got {operand!r}")
    if not 0 <= operand < limit:
        raise EncodeError(f"{what.capitalize()} {operand} out of range 0-{limit - 1}")
    return operand


def _jump_target(operand: object, labels: Dict[str, int], program_size: int) -> int:
    if isinstance(operand, str) and LABEL_RE.match(operand):
        try:
            return labels[operand.upper()]
        except KeyError:
            raise EncodeError(f"Undefined label '{operand}'") from None
    if not isinstance(operand, bool) and isinstance(operand, int) and not 0 <= operand < program_size:
        raise EncodeError(f"Jump target {operand} is outside the program (0-{program_size - 1})")
    return _number(operand, program_size, "a jump target")


def encode_instruction(instr: ParsedInstruction, labels: Dict[str, int], program_size: int) -> int:
    """Pack one parsed instruction into a 16-bit word."""
    op = instr.mnemonic
    kinds = OPERAND_KINDS[op]
    if len(instr.operands) != len(kinds):
        raise EncodeError(f"{op} expects {len(kinds)} operand(s), got {len(instr.operands)}")

    values: List[int] = []
    for kind, operand in zip(kinds, instr.operands):
        if kind == "r":
            values.append(_register(operand))
        elif kind == "i":
            values.append(_number(operand, MAX_IMMEDIATE + 1, "an immediate"))
        elif kind == "a":
            values.append(_number(operand, MEMORY_SIZE, "a memory address"))
        else:
            values.append(_jump_target(operand, labels, program_size))

    word = OPCODES[op] << 12
    if kinds == "j":
        return word | values[0]
    if kinds in ("ri", "ra"):
        return word | (values[0] << 9) | values[1]
    # R-type: CMP has no destination, so its registers sit in the Rs1/Rs2 fields.
    shifts = (6, 3) if op == "CMP" else (9, 6, 3)
    for value, shift in zip(values, shifts):
        word |= value << shift
    return word


def encode(instructions: Sequence[ParsedInstruction]) -> List[int]:
    """Pass 2: encode parser output into a list of 16-bit words (index = address)."""
    if not instructions:
        raise EncodeError("No instructions found")
    if len(instructions) > MAX_PROGRAM_SIZE:
        raise EncodeError(f"Program has {len(instructions)} instructions; the limit is {MAX_PROGRAM_SIZE}")

    labels = build_label_table(instructions)
    words: List[int] = []
    for instr in instructions:
        try:
            words.append(encode_instruction(instr, labels, len(instructions)))
        except EncodeError as exc:
            raise EncodeError(str(exc), instr.line_number) from None
    return words


def assemble(source: str) -> List[int]:
    """Assembly source text -> 16-bit machine words. Raises ParseError or EncodeError."""
    return encode(parse(source))


def to_bytes(words: Sequence[int]) -> bytes:
    """Serialize words as a binary image: two bytes per instruction, big-endian."""
    return b"".join((word & 0xFFFF).to_bytes(2, "big") for word in words)
