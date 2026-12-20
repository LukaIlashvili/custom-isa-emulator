# Custom 16-Bit ISA Specification (`SPEC.md`)

Single source of truth for all modules. **Do not change opcodes or bit layouts without notifying the team.**

## 1. Architecture Overview
- **Word Size:** 16-bit (`0x0000` – `0xFFFF`, masked with `& 0xFFFF`)
- **Registers:** 8 general-purpose 16-bit registers: `R0`–`R7`
- **Special Registers:**
  - `PC` (Program Counter): index of the next instruction (starts at `0`)
  - `FLAGS`: `ZF` (Zero Flag, `1` if last ALU/CMP result == `0`), `NF` (Negative Flag, `1` if result MSB is `1`)
- **Memory:** 256 words of 16-bit RAM (`addresses 0–255`), initialized to `0`.
- **Program Memory:** Separate instruction array indexed by `PC`, up to 512 words (`0–511`).

## 2. Instruction Encoding (16-bit Fixed Width)

Two formats are used:

### R-Type (Register / ALU)
`[ 4-bit opcode | 3-bit Rd | 3-bit Rs1 | 3-bit Rs2 | 3-bit unused (000) ]`

### I-Type (Immediate / Memory / Jump)
`[ 4-bit opcode | 3-bit Rd | 9-bit imm/addr (unsigned 0–511 or 8-bit RAM addr) ]`

*Bit positions:*
- `opcode`: `(instr >> 12) & 0xF`
- `rd`: `(instr >> 9) & 0x7`
- `rs1`: `(instr >> 6) & 0x7`
- `rs2`: `(instr >> 3) & 0x7`
- `imm9`: `instr & 0x1FF`

## 3. Instruction Set (13 Instructions)

| Opcode | Mnemonic | Format | Assembly Syntax | Operation |
| :---: | :--- | :---: | :--- | :--- |
| `0x0` | `NOP` | R | `NOP` | Do nothing |
| `0x1` | `LDI` | I | `LDI Rd, imm` | `Rd = imm` (`0–255`) |
| `0x2` | `MOV` | R | `MOV Rd, Rs1` | `Rd = Rs1` |
| `0x3` | `ADD` | R | `ADD Rd, Rs1, Rs2` | `Rd = (Rs1 + Rs2) & 0xFFFF`, update flags |
| `0x4` | `SUB` | R | `SUB Rd, Rs1, Rs2` | `Rd = (Rs1 - Rs2) & 0xFFFF`, update flags |
| `0x5` | `AND` | R | `AND Rd, Rs1, Rs2` | `Rd = Rs1 & Rs2`, update flags |
| `0x6` | `OR` | R | `OR Rd, Rs1, Rs2` | `Rd = Rs1 | Rs2`, update flags |
| `0x7` | `CMP` | R | `CMP Rs1, Rs2` | Compute `Rs1 - Rs2` and update `ZF`/`NF` only (`rd = 0`) |
| `0x8` | `LOAD` | I | `LOAD Rd, addr` | `Rd = RAM[addr]` (`0–255`) |
| `0x9` | `STORE` | I | `STORE Rd, addr` | `RAM[addr] = Rd` (`0–255`) |
| `0xA` | `JMP` | I | `JMP label/addr` | `PC = addr` (`0–511`) |
| `0xB` | `JZ` | I | `JZ label/addr` | If `ZF == 1`, `PC = addr` (`0–511`) |
| `0xF` | `HALT` | R | `HALT` | Stop execution |

## 4. Module Data Contracts (Interfaces)

All modules communicate using these Python structures:

### 1) `assembler/parser.py` → `assembler/encoder.py`
`parser.parse(source)` returns a list of immutable `ParsedInstruction` records:
```python
[
    ParsedInstruction(line_number=1, label="START", mnemonic="LDI", operands=("R1", 10)),
    ParsedInstruction(line_number=2, label=None,    mnemonic="ADD", operands=("R2", "R2", "R1")),
    ParsedInstruction(line_number=3, label=None,    mnemonic="HALT", operands=()),
]
```

### 2) `assembler/encoder.py` → `emulator/cpu.py`
- `build_label_table(instructions) -> dict[str, int]` (Pass 1, case-insensitive, rejects duplicates)
- `encode(instructions) -> list[int]` (Pass 2, 16-bit machine words where index = instruction address)
- `assemble(source) -> list[int]` (convenience wrapper: `encode(parse(source))`)
- `to_bytes(words) -> bytes` (big-endian binary image, 2 bytes per instruction)

### 3) `emulator/memory.py` ↔ `emulator/cpu.py`
`Memory` implements:
- `read(addr: int) -> int` (raises `TypeError` for non-int/bool, `IndexError` outside `0–255`)
- `write(addr: int, val: int) -> None` (masks `& 0xFFFF`, records `last_written` and `changed_addrs`)
- `dump() -> list[int]`
- `clear_changes() -> None`
- `changes() -> dict`
- `reset() -> None`

### 4) `emulator/cpu.py` → `ui/visualizer.py` (`CPUBackend`)
```python
{
    "pc": 0,
    "current_instr": 0x120A,
    "regs": [0, 0, 0, 0, 0, 0, 0, 0],
    "flags": {"ZF": 0, "NF": 0},
    "memory": [0] * 256,
    "last_changed_reg": None,
    "last_changed_mem": None,
    "halted": False,
    "error": None,
}
```
`CPUBackend` adds `disassembly` (`[{"addr", "raw", "text"}, ...]`) and `current_text` for the browser UI (`"—"` when `pc` is out of program bounds).
