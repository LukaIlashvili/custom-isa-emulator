# Custom 16-Bit ISA Assembler, Emulator & Visualizer

A miniature 16-bit computer system built in Python from scratch, featuring a custom Instruction Set Architecture (ISA), a two-pass binary assembler, a step-by-step emulator, a disassembler, and a live browser-based visualizer. Zero external dependencies required (Python standard library only).

## Features
- **Custom 16-bit ISA:** 8 general-purpose registers (`R0`–`R7`), `PC`, `ZF`/`NF` flags, 256 words of RAM, and 13 core instructions (see [`SPEC.md`](SPEC.md)).
- **Assembler:** Converts human-readable `.asm` source code into 16-bit binary machine code with two-pass label resolution, comments, and decimal/hex/binary literals.
- **Emulator & Debugger:** Executes machine code via a Fetch-Decode-Execute loop with a 16-bit ALU, bounds-checked 256-word RAM with change tracking, and a breakpoint/step/run debugger.
- **Disassembler:** Translates 16-bit binary instructions back into readable assembly.
- **Web Visualizer:** Dark-mode local dashboard displaying live registers (Hex / Dec / Bin), flags, disassembly highlighting the active `PC`, runtime error banner, and a 16×16 memory grid with `Step`, `Run`/`Pause`, `Reset`, and delay controls.

## Quick Start

### 1. Assemble and run a program in the live visualizer
```bash
python3 main.py                        # loads examples/fibonacci.asm by default
python3 main.py examples/add_loop.asm
```

### 2. Assemble and run in the terminal (prints the binary listing and final registers)
```bash
python3 main.py examples/fibonacci.asm --headless
python3 main.py examples/fibonacci.asm --headless --bin fibonacci.bin
```

### 3. Run the tests
```bash
python3 -m unittest discover -v
```

## Project Structure
```text
├── isa.py                 # Shared ISA constants, opcodes, and bit decoder
├── disassembler.py        # 16-bit machine word disassembler
├── main.py                # CLI entry point (assemble -> emulate -> visualize)
├── assembler/
│   ├── parser.py          # Comment/label stripping, syntax & arity checks
│   └── encoder.py         # Two-pass label table & 16-bit bit-packing
├── emulator/
│   ├── alu.py             # 16-bit ALU ops and ZF/NF flag computation
│   ├── cpu.py             # Registers, PC, flags, Fetch-Decode-Execute loop
│   ├── memory.py          # 256-word RAM with bounds/type checks & change tracking
│   └── debugger.py        # Step/run execution controller & breakpoints
├── ui/
│   ├── visualizer.py      # Local HTTP server & CPUBackend adapter
│   └── index.html         # Dark-mode live visualizer UI
├── examples/
│   ├── add_loop.asm       # Loop summing 1 five times (R1 = 5)
│   └── fibonacci.asm      # Fibonacci sequence (R1 = 8, R2 = 13)
└── tests/                 # Unit and end-to-end tests
```
