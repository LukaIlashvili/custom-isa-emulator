# Project Progress & Devlog

Quick status board so everyone knows what's done, in progress, or blocked.
Update your row whenever you open a PR or finish a milestone.

## Module Status

| Member | Branch | Status | Notes / Blockers |
| :--- | :--- | :--- | :--- |
| **Luka Ilashvili** | `feat/core-ui` | Done | `isa.py`, `disassembler.py`, `ui/visualizer.py` (`CPUBackend`), `ui/index.html`, and `main.py` wired end-to-end (live visualizer, `--headless`, `--bin`). |
| **Ilia Dokhnadze** | `feat/parser` | Done | `assembler/parser.py` + `tests/test_parser.py` done. Handles `;`/`#` comments, labels, hex/bin/dec literals, arity checks, and line-numbered `ParseError`s. |
| **Luka Asabashvili** | `feat/encoder` | Done | `assembler/encoder.py` + `tests/test_encoder.py` done. Two-pass case-insensitive label resolution (with duplicate check), 16-bit packing for all 13 opcodes, range/type checks, and `to_bytes()` big-endian export. |
| **Anri Vachnadze** | `feat/cpu-alu` | Done | `alu.py` + `cpu.py` with unit tests for all 13 opcodes and ZF/NF flags. Wired directly to `emulator.memory.Memory` now that `memory.py` is in. |
| **Nika Kononovi** | `feat/mem-debug` | Done | `emulator/memory.py`, `emulator/debugger.py`, and `.gitignore` merged. 256-word RAM with type/bounds checks and change tracking; debugger handles breakpoints, step/run, reset, and halt syncing. |
| **Giorgi Svanidze** | `feat/tests-examples` | Done | `examples/add_loop.asm`, `examples/fibonacci.asm`, and full test coverage across assembler, ALU, CPU, memory, debugger, and `CPUBackend` (94 tests passing). |

## Change Log
- **2026-12-19 — Luka Ilashvili:** Added `isa.py`, `disassembler.py`, web visualizer (`ui/visualizer.py`, `ui/index.html`), and `main.py` entry point.
- **2026-12-20 — Anri Vachnadze:** Added ALU (`ADD`/`SUB`/`AND`/`OR`/`CMP`, ZF/NF flags) and CPU Fetch-Decode-Execute loop for all 13 opcodes, with tests.
- **2026-12-20 — Ilia Dokhnadze:** Added assembly parser (`assembler/parser.py`) matching `SPEC.md` mnemonics and unit tests in `tests/test_parser.py`.
- **2026-12-20 — Giorgi Svanidze:** Added example programs (`examples/add_loop.asm`, `examples/fibonacci.asm`) and assembler/emulator tests.
- **2026-12-20 — Nika Kononovi:** Implemented 256-word RAM (`emulator/memory.py`), breakpoint/step debugger (`emulator/debugger.py`), and `.gitignore`.
- **2026-12-20 — Luka Asabashvili:** Implemented two-pass encoder (`assembler/encoder.py`) with label resolution, bounds/duplicate checks, `to_bytes()`, and unit tests in `tests/test_encoder.py`.
- **2026-12-20 — Luka Ilashvili:** Integrated `CPUBackend` with the live `CPU` and `Memory`, added UI error banner, cleaned up out-of-range `PC` display and `Debugger` halt sync, updated `SPEC.md`/`README.md`, and verified all 94 tests pass.
