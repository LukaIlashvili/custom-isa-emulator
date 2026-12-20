# Custom 16-Bit ISA Assembler, Emulator & Visualizer

A miniature 16-bit computer system built in Python from scratch, featuring a custom Instruction Set Architecture (ISA), a two-pass binary assembler, a step-by-step emulator, a disassembler, and a live browser-based visualizer. Zero external dependencies required (Python standard library only).

## Features
- **Custom 16-bit ISA:** 8 general-purpose registers (`R0`–`R7`), `PC`, `ZF`/`NF` flags, 256 words of RAM, and 13 core instructions (see [`SPEC.md`](SPEC.md)).
- **Assembler:** Converts human-readable `.asm` source code into 16-bit binary machine code with label support.
- **Emulator:** Executes machine code via a Fetch-Decode-Execute loop with memory bounds checking and change tracking.
- **Disassembler:** Translates 16-bit binary instructions back into readable assembly.
- **Web Visualizer:** Dark-mode local dashboard displaying live registers (Hex / Dec / Bin), flags, disassembly highlighting the active `PC`, and a 16×16 memory grid with `Step`, `Run`/`Pause`, `Reset`, and delay controls.

## Quick Start

### 1. Assemble and run a program in the live visualizer
```bash
python3 main.py examples/fibonacci.asm
```

### 2. Assemble and run in the terminal (prints the binary listing and final registers)
```bash
python3 main.py examples/fibonacci.asm --headless
python3 main.py examples/fibonacci.asm --headless --bin fibonacci.bin
```

### 3. Run the tests
```bash
python3 -m unittest discover -s tests -v
```

### 4. Visualizer with built-in mock frames
```bash
python3 main.py --mock