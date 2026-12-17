"""
Disassembler: converts 16-bit machine code words back into readable assembly.
"""

from isa import decode_instruction


def disassemble(instr: int) -> str:
    """Return a human-readable assembly string for a 16-bit instruction."""
    d = decode_instruction(instr)
    op = d["mnemonic"]
    rd = f"R{d['rd']}"
    rs1 = f"R{d['rs1']}"
    rs2 = f"R{d['rs2']}"
    imm = d["imm9"]

    if op in ("NOP", "HALT"):
        return op
    if op == "MOV":
        return f"MOV {rd}, {rs1}"
    if op in ("ADD", "SUB", "AND", "OR"):
        return f"{op} {rd}, {rs1}, {rs2}"
    if op == "CMP":
        return f"CMP {rs1}, {rs2}"
    if op == "LDI":
        return f"LDI {rd}, {imm}"
    if op in ("LOAD", "STORE"):
        return f"{op} {rd}, {imm}"
    if op in ("JMP", "JZ"):
        return f"{op} {imm}"

    return f"UNKNOWN (0x{d['raw']:04X})"


if __name__ == "__main__":
    # Quick sanity check
    samples = [0x120A, 0x3488, 0xF000]
    for s in samples:
        print(f"0x{s:04X} -> {disassemble(s)}")