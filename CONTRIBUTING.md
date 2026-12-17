# Team Roles & Workflow

## Ownership Map

| Member | Branch | Files Owned | Responsibility |
| :--- | :--- | :--- | :--- |
| **Luka Ilashvili** | `feat/core-ui` | `isa.py`, `disassembler.py`, `ui/visualizer.py`, `main.py` | Shared ISA constants, binary disassembler, live register/memory UI, and app integration. |
| **Ilia Dokhnadze** | `feat/parser` | `assembler/parser.py` | Strip comments/whitespace, parse `.asm` lines, validate operand count/format, raise line-numbered syntax errors. |
| **Luka Asabashvili** | `feat/encoder` | `assembler/encoder.py` | 2-pass label table (`LOOP: -> address`) and bitwise packing into 16-bit integers. |
| **Anri Vachnadze** | `feat/cpu-alu` | `emulator/alu.py`, `emulator/cpu.py` | Registers (`R0`–`R7`), `PC`, `FLAGS`, ALU ops (`ADD`, `SUB`, `AND`, `OR`, `CMP`), and Fetch-Decode-Execute loop. |
| **Nika Kononovi** | `feat/mem-debug` | `emulator/memory.py`, `emulator/debugger.py` | 256-word RAM (`LOAD`/`STORE`, bounds checks, change tracking), jump/halt control flow, and step/run/breakpoint logic. |
| **Giorgi Svanidze** | `feat/tests-examples` | `tests/*`, `examples/*` | Unit tests for assembler/emulator and sample `.asm` demo programs (`add_loop.asm`, `fibonacci.asm`). |

## Git Workflow
1. Always branch off `main`: `git checkout -b feat/your-feature`
2. Only edit files you own (ask before touching `isa.py` or `SPEC.md`).
3. Test your module against the data contracts in `SPEC.md`.
4. Open a Pull Request into `main`—do not push directly to `main`.
