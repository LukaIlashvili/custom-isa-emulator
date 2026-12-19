from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, Optional, Union

Operand = Union[str, int]


class ParseError(SyntaxError):
    """Raised when an assembly line fails lexical, syntax, or operand validation."""

    def __init__(self, line_number: int, message: str, line: str = "") -> None:
        self.line_number = line_number
        self.raw_line = line.rstrip("\r\n")
        super().__init__(f"Line {line_number}: {message}")


@dataclass(frozen=True)
class ParsedInstruction:
    """Immutable representation of a single validated assembly instruction."""

    line_number: int
    label: Optional[str]
    mnemonic: str
    operands: tuple[Operand, ...]


ISA_ARITY: dict[str, tuple[int, ...]] = {
    "NOP": (0,),
    "HALT": (0,),
    "JMP": (1,),
    "JEQ": (1,),
    "JNE": (1,),
    "LOADI": (2,),
    "MOV": (2,),
    "CMP": (2,),
    "LOAD": (2,),
    "STORE": (2,),
    "ADDI": (2,),
    "ADD": (3,),
    "SUB": (3,),
    "AND": (3,),
    "OR": (3,),
}

COMMENT_MARKERS: tuple[str, ...] = (";", "#")
REGISTER_RE = re.compile(r"^R([0-7])$", re.IGNORECASE)
LABEL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MEM_REG_RE = re.compile(r"^\[\s*R([0-7])\s*\]$", re.IGNORECASE)
MEM_ADDR_RE = re.compile(r"^\[\s*([+-]?(?:0x[0-9a-fA-F]+|0b[01]+|[0-9]+))\s*\]$", re.IGNORECASE)
INT_LITERAL_RE = re.compile(r"^[+-]?(?:0x[0-9a-fA-F]+|0b[01]+|[0-9]+)$", re.IGNORECASE)


def _strip_comment(line: str, markers: Iterable[str] = COMMENT_MARKERS) -> str:
    earliest: Optional[int] = None
    for marker in markers:
        idx = line.find(marker)
        if idx != -1 and (earliest is None or idx < earliest):
            earliest = idx
    if earliest is not None:
        line = line[:earliest]
    return line.strip()


def _parse_int(token: str, line_number: int, raw_line: str) -> int:
    cleaned = token.strip()
    if not INT_LITERAL_RE.match(cleaned):
        raise ParseError(line_number, f"Invalid integer literal '{token}'", raw_line)

    sign = -1 if cleaned.startswith("-") else 1
    unsigned = cleaned[1:] if cleaned[0] in "+-" else cleaned
    lower = unsigned.lower()

    try:
        if lower.startswith("0x"):
            value = int(lower[2:], 16)
        elif lower.startswith("0b"):
            value = int(lower[2:], 2)
        else:
            value = int(lower, 10)
    except ValueError as exc:
        raise ParseError(line_number, f"Invalid integer literal '{token}'", raw_line) from exc

    return sign * value


def _validate_label_name(
    name: str,
    line_number: int,
    raw_line: str,
    isa_arity: dict[str, tuple[int, ...]] = ISA_ARITY,
) -> str:
    if not LABEL_RE.match(name):
        raise ParseError(line_number, f"Invalid label name '{name}'", raw_line)
    if REGISTER_RE.match(name):
        raise ParseError(line_number, f"Label '{name}' collides with register name", raw_line)
    if name.upper() in isa_arity:
        raise ParseError(line_number, f"Label '{name}' collides with instruction mnemonic", raw_line)
    return name


def _parse_operand(
    token: str,
    line_number: int,
    raw_line: str,
    imm_bounds: Optional[tuple[int, int]] = None,
    isa_arity: dict[str, tuple[int, ...]] = ISA_ARITY,
) -> Operand:
    cleaned = token.strip()
    if not cleaned:
        raise ParseError(line_number, "Empty operand", raw_line)

    reg_match = REGISTER_RE.match(cleaned)
    if reg_match:
        return f"R{reg_match.group(1)}"

    mem_reg_match = MEM_REG_RE.match(cleaned)
    if mem_reg_match:
        return f"[R{mem_reg_match.group(1)}]"

    mem_addr_match = MEM_ADDR_RE.match(cleaned)
    if mem_addr_match:
        addr = _parse_int(mem_addr_match.group(1), line_number, raw_line)
        if imm_bounds is not None:
            low, high = imm_bounds
            if not (low <= addr <= high):
                raise ParseError(
                    line_number,
                    f"Immediate {addr} out of range [{low}, {high}]",
                    raw_line,
                )
        return f"[{addr}]"

    if LABEL_RE.match(cleaned):
        if cleaned.upper() in isa_arity:
            raise ParseError(
                line_number,
                f"Operand '{cleaned}' cannot be an instruction mnemonic",
                raw_line,
            )
        return cleaned

    return _parse_int(cleaned, line_number, raw_line)


def parse_lines(
    source: str,
    *,
    isa_arity: dict[str, tuple[int, ...]] = ISA_ARITY,
    imm_bounds: Optional[tuple[int, int]] = None,
) -> list[ParsedInstruction]:
    """Parse assembly source text into immutable, validated instruction records."""
    isa_arity = {mnemonic.upper(): arities for mnemonic, arities in isa_arity.items()}
    instructions: list[ParsedInstruction] = []
    pending_label: Optional[str] = None
    pending_label_line: Optional[int] = None
    pending_label_raw_line: Optional[str] = None
    seen_labels: set[str] = set()

    lines = source.splitlines()
    for line_no, raw_line in enumerate(lines, start=1):
        cleaned = _strip_comment(raw_line)
        if not cleaned:
            continue

        label: Optional[str] = None
        if ":" in cleaned:
            if cleaned.count(":") > 1:
                raise ParseError(line_no, "Multiple colons on a single line", raw_line)
            label_part, rest = cleaned.split(":", 1)
            label_candidate = _validate_label_name(
                label_part.strip(),
                line_no,
                raw_line,
                isa_arity,
            )

            if pending_label is not None:
                raise ParseError(
                    line_no,
                    f"Consecutive labels ('{pending_label}' and '{label_candidate}') are not supported",
                    raw_line,
                )

            label = label_candidate
            if label in seen_labels:
                raise ParseError(line_no, f"Duplicate label '{label}'", raw_line)
            seen_labels.add(label)
            cleaned = rest.strip()
            if not cleaned:
                pending_label = label
                pending_label_line = line_no
                pending_label_raw_line = raw_line
                continue

        if pending_label is not None:
            label = pending_label
            pending_label = None
            pending_label_line = None
            pending_label_raw_line = None

        parts = cleaned.split(None, 1)
        mnemonic = parts[0].upper()
        if mnemonic not in isa_arity:
            raise ParseError(line_no, f"Unknown instruction '{mnemonic}'", raw_line)

        operands: list[Operand] = []
        if len(parts) == 2:
            raw_operand_str = parts[1].strip()
            if raw_operand_str.startswith(","):
                raise ParseError(line_no, "Leading comma in operand list", raw_line)
            if raw_operand_str.endswith(","):
                raise ParseError(line_no, "Trailing comma in operand list", raw_line)
            if raw_operand_str:
                raw_ops = raw_operand_str.split(",")
                parsed_ops: list[Operand] = []
                for raw_op in raw_ops:
                    op = _parse_operand(
                        raw_op,
                        line_no,
                        raw_line,
                        imm_bounds,
                        isa_arity,
                    )
                    if isinstance(op, int) and imm_bounds is not None:
                        low, high = imm_bounds
                        if not (low <= op <= high):
                            raise ParseError(
                                line_no,
                                f"Immediate {op} out of range [{low}, {high}]",
                                raw_line,
                            )
                    parsed_ops.append(op)
                operands = parsed_ops

        allowed_arities = isa_arity[mnemonic]
        if len(operands) not in allowed_arities:
            expected = " or ".join(str(n) for n in allowed_arities)
            raise ParseError(
                line_no,
                f"{mnemonic} expects {expected} operand(s), got {len(operands)}",
                raw_line,
            )

        instructions.append(
            ParsedInstruction(
                line_number=line_no,
                label=label,
                mnemonic=mnemonic,
                operands=tuple(operands),
            )
        )

    if pending_label is not None:
        raise ParseError(
            pending_label_line or len(lines) or 1,
            f"Trailing label '{pending_label}' with no instruction",
            pending_label_raw_line or "",
        )

    return instructions


def parse(source: str) -> list[ParsedInstruction]:
    """Convenience alias for callers expecting `parser.parse(source)`."""
    return parse_lines(source)