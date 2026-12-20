"""
ALU: 16-bit arithmetic/logic operations and ZF/NF flag computation.
Source of truth: SPEC.md
"""

from dataclasses import dataclass
from typing import Callable, Dict, Tuple

from isa import WORD_MASK

SIGN_BIT: int = 0x8000


@dataclass(frozen=True)
class ALUResult:
    """Outcome of one ALU operation: 16-bit result plus the flags it produces."""

    value: int
    zf: int
    nf: int


_OPERATIONS: Dict[str, Callable[[int, int], int]] = {
    "ADD": lambda a, b: a + b,
    "SUB": lambda a, b: a - b,
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "CMP": lambda a, b: a - b,
}


def compute_flags(value: int) -> Tuple[int, int]:
    """Return (ZF, NF) for a 16-bit value."""
    word = value & WORD_MASK
    return int(word == 0), int(bool(word & SIGN_BIT))


def execute(op: str, a: int, b: int) -> ALUResult:
    """Run an ALU operation on two 16-bit operands. CMP returns a - b; the CPU discards the value."""
    try:
        operation = _OPERATIONS[op]
    except KeyError:
        raise ValueError(f"Unsupported ALU operation: {op}") from None

    value = operation(a & WORD_MASK, b & WORD_MASK) & WORD_MASK
    zf, nf = compute_flags(value)
    return ALUResult(value=value, zf=zf, nf=nf)
