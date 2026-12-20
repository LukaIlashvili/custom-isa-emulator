"""
Entry point for the Custom 16-Bit ISA Assembler, Emulator & Visualizer.

    python3 main.py examples/fibonacci.asm              # assemble + open live visualizer
    python3 main.py examples/fibonacci.asm --headless   # assemble + run in the terminal
    python3 main.py examples/fibonacci.asm --bin out.bin
    python3 main.py --mock                              # visualizer with built-in mock frames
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
from ui.visualizer import MockBackend, serve


class CPUBackend:
    """Adapts the CPU to the visualizer's SimulatorBackend contract."""

    def __init__(self, cpu: CPU) -> None:
        self.cpu = cpu
        self._disassembly = [
            {"addr": i, "raw": f"0x{word:04X}", "text": disassemble(word)}
            for i, word in enumerate(cpu.get_program())
        ]

    def _with_disassembly(self, state: Dict[str, Any]) -> Dict[str, Any]:
        state["disassembly"] = self._disassembly
        state["current_text"] = disassemble(state["current_instr"])
        return state

    def get_state(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.get_state())

    def step(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.step())

    def reset(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.reset())

    def get_program(self) -> List[int]:
        return self.cpu.get_program()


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
    parser.add_argument("program", nargs="?", help="Path to .asm source file")
    parser.add_argument("--mock", action="store_true", help="Run visualizer with built-in mock frames")
    parser.add_argument("--headless", action="store_true", help="Run in the terminal instead of the browser")
    parser.add_argument("--bin", metavar="PATH", help="Also write the machine code to a binary file")
    parser.add_argument("--port", type=int, default=8000, help="Local server port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser tab")
    args = parser.parse_args()

    if args.mock or not args.program:
        if not args.program and not args.mock:
            print("No .asm file provided — launching with mock backend.")
        serve(MockBackend(), port=args.port, open_browser=not args.no_browser)
        return

    asm_path = Path(args.program)
    if not asm_path.exists():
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
