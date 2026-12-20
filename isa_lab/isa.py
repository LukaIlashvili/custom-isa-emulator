"""The instruction set shared by the assembler and the CPU."""

WORD_MASK = 0xFFFF
RAM_SIZE = 256
PROGRAM_SIZE = 512

# r = register, i = immediate value, a = RAM address, j = jump target
# Example: ADD requires three registers; STORE needs a register and address.
INSTRUCTIONS = {
    "NOP":   (0x0, ""),
    "LDI":   (0x1, "ri"),
    "MOV":   (0x2, "rr"),
    "ADD":   (0x3, "rrr"),
    "SUB":   (0x4, "rrr"),
    "AND":   (0x5, "rrr"),
    "OR":    (0x6, "rrr"),
    "CMP":   (0x7, "rr"),
    "LOAD":  (0x8, "ra"),
    "STORE": (0x9, "ra"),
    "JMP":   (0xA, "j"),
    "JZ":    (0xB, "j"),
    "HALT":  (0xF, ""),
}

NAMES = {opcode: name for name, (opcode, _) in INSTRUCTIONS.items()}
