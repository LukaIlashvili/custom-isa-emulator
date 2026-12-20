"""
Entry point for the Custom 16-Bit ISA Assembler, Emulator & Visualizer.

    python3 main.py                                     # opens visualizer with examples/fibonacci.asm
    python3 main.py examples/add_loop.asm               # assemble + open live visualizer
    python3 main.py examples/fibonacci.asm --headless   # assemble + run in the terminal
    python3 main.py examples/fibonacci.asm --bin out.bin
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

from assembler.encoder import EncodeError, assemble, to_bytes
from assembler.parser import ParseError
from disassembler import disassemble
from emulator.cpu import CPU
from emulator.memory import Memory
from ui.visualizer import CPUBackend, serve

DEFAULT_PROGRAM = Path(__file__).resolve().parent / "examples" / "fibonacci.asm"


def print_listing(words: List[int]) -> None:
    print("Addr  Hex     Binary            Assembly")
    for addr, word in enumerate(words):
        print(f"{addr:>4}  0x{word:04X}  {word:016b}  {disassemble(word)}")


def print_final_state(state: Dict[str, Any]) -> None:
    status = f"ERROR: {state['error']}" if state["error"] else "HALT"
    print(f"\nStopped at PC={state['pc']} ({status})")
    print(f"Flags: ZF={state['flags']['ZF']} NF={state['flags']['NF']}")
    for i, value in enumerate(state["regs"]):
        print(f"  R{i} = {value}")
    used = {addr: value for addr, value in enumerate(state["memory"]) if value}
    print(f"Non-zero RAM: {used if used else 'none'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Custom 16-Bit ISA Emulator & Visualizer")
    parser.add_argument("program", nargs="?", help="Path to .asm source file (default: examples/fibonacci.asm)")
    parser.add_argument("--headless", action="store_true", help="Run in the terminal instead of the browser")
    parser.add_argument("--bin", metavar="PATH", help="Also write the machine code to a binary file")
    parser.add_argument("--port", type=int, default=8000, help="Local server port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser tab")
    args = parser.parse_args()

    asm_path = Path(args.program) if args.program else DEFAULT_PROGRAM
    if not args.program:
        print(f"No .asm file provided — loading {asm_path.name}.")
    if not asm_path.is_file():
        raise SystemExit(f"File not found: {asm_path}")

    try:
        words = assemble(asm_path.read_text(encoding="utf-8"))
    except (ParseError, EncodeError) as exc:
        print(f"Assembly failed in {asm_path}: {exc}", file=sys.stderr)
        raise SystemExit(1)

    print(f"Assembled {asm_path} into {len(words)} instructions.\n")
    print_listing(words)

    if args.bin:
        Path(args.bin).write_bytes(to_bytes(words))
        print(f"\nWrote {len(words) * 2} bytes to {args.bin}")

    cpu = CPU(memory=Memory(), program=words)
    if args.headless:
        state = cpu.run()
        print_final_state(state)
        raise SystemExit(1 if state["error"] else 0)

    print()
    serve(CPUBackend(cpu), port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
