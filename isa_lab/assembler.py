"""Two-pass assembler: source text -> a list of 16-bit machine words."""

import re
from dataclasses import dataclass

from isa import INSTRUCTIONS, PROGRAM_SIZE, RAM_SIZE


@dataclass(frozen=True)
class Instruction:
    line: int
    text: str
    word: int


def number(token, limit):
    base = 16 if token.startswith("0X") else 2 if token.startswith("0B") else 10
    try:
        value = int(token, base)
    except ValueError:
        raise ValueError(f"Expected a number, got {token!r}") from None
    if not 0 <= value < limit:
        raise ValueError(f"{token} is outside 0..{limit - 1}")
    return value


def encode(text, labels, size):
    parts = text.upper().split(maxsplit=1)
    name = parts[0]
    if name not in INSTRUCTIONS:
        raise ValueError(f"Unknown instruction: {name}")
    opcode, pattern = INSTRUCTIONS[name]
    args = [a.strip() for a in parts[1].split(",")] if len(parts) > 1 else []
    if len(args) != len(pattern) or "" in args:
        raise ValueError(f"{name} needs {len(pattern)} operand(s)")

    values = []
    for kind, arg in zip(pattern, args):
        if kind == "r":
            if not re.fullmatch(r"R[0-7]", arg):
                raise ValueError(f"Expected R0..R7, got {arg!r}")
            value = int(arg[1])
        elif kind == "j":
            if re.fullmatch(r"[A-Z_][A-Z0-9_]*", arg):
                if arg not in labels:
                    raise ValueError(f"Unknown label: {arg}")
                value = labels[arg]
            else:
                value = number(arg, size)
        else:
            value = number(arg, RAM_SIZE if kind == "a" else 256)
        values.append(value)

    # R format: opcode | destination | source 1 | source 2 | 000
    # I format: opcode | register    | immediate or address
    word = opcode << 12
    if pattern == "j":
        return word | values[0]
    if pattern in ("ri", "ra"):
        return word | (values[0] << 9) | values[1]
    shifts = (6, 3) if name == "CMP" else (9, 6, 3)
    for register, shift in zip(values, shifts):
        word |= register << shift
    return word


def assemble(source):
    # Pass 1: labels point to instruction indices, not text line numbers.
    labels = {}
    rows = []
    for line, raw in enumerate(source.splitlines(), 1):
        text = re.split(r"[;#]", raw, maxsplit=1)[0].strip()
        if ":" in text:
            label, text = (s.strip() for s in text.split(":", 1))
            label = label.upper()
            if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", label):
                raise ValueError(f"Line {line}: invalid label {label!r}")
            if label in labels:
                raise ValueError(f"Line {line}: duplicate label {label}")
            labels[label] = len(rows)
        if text:
            if len(rows) >= PROGRAM_SIZE:
                raise ValueError(f"Line {line}: at most {PROGRAM_SIZE} instructions")
            rows.append((line, text))
    if not rows:
        raise ValueError("No instructions found")
    for label, address in labels.items():
        if address == len(rows):
            raise ValueError(f"Label {label} has no instruction")

    # Pass 2: every jump target is now known, including forward references.
    program = []
    for line, text in rows:
        try:
            word = encode(text, labels, len(rows))
        except ValueError as exc:
            raise ValueError(f"Line {line}: {exc}") from None
        program.append(Instruction(line, text, word))
    return program


def binary(program):
    """Two bytes per instruction, most significant byte first."""
    return b"".join(item.word.to_bytes(2, "big") for item in program)
