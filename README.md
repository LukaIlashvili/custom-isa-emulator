# Custom 16-Bit ISA Assembler, Emulator & Visualizer

A miniature 16-bit computer system built in Python from scratch, featuring a custom Instruction Set Architecture (ISA), a two-pass binary assembler, a step-by-step emulator, a disassembler, and a live browser-based visualizer. Zero external dependencies required (Python standard library only).

## Features
- **Custom 16-bit ISA:** 8 general-purpose registers (`R0`–`R7`), `PC`, `ZF`/`NF` flags, 256 words of RAM, and 13 core instructions (see [`SPEC.md`](SPEC.md)).
- **Assembler:** Converts human-readable `.asm` source code into 16-bit binary machine code with label support.
- **Emulator:** Executes machine code via a Fetch-Decode-Execute loop with memory bounds checking and change tracking.
- **Disassembler:** Translates 16-bit binary instructions back into readable assembly.
- **Web Visualizer:** Dark-mode local dashboard displaying live registers (Hex / Dec / Bin), flags, disassembly highlighting the active `PC`, and a 16×16 memory grid with `Step`, `Run`/`Pause`, `Reset`, and delay controls.

## Quick Start

### 1. Run the Visualizer (Mock Mode)
Until the assembler and emulator modules are merged, run the UI with built-in mock frames:

```bash
python3 main.py --mock