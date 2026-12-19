"""
Entry point for the Custom 16-Bit ISA Assembler, Emulator & Visualizer.
Run with: python3 main.py --mock   (until assembler/ and emulator/ are merged)
"""

import argparse
from pathlib import Path

from ui.visualizer import MockBackend, serve


def main() -> None:
    parser = argparse.ArgumentParser(description="Custom 16-Bit ISA Emulator & Visualizer")
    parser.add_argument("program", nargs="?", help="Path to .asm source file")
    parser.add_argument("--mock", action="store_true", help="Run visualizer with built-in mock frames")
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

    # Real pipeline hookup (once teammates merge their modules)
    raise NotImplementedError(
        "Real assembler/emulator integration is pending teammate PRs. "
        "Run `python3 main.py --mock` to launch the visualizer now."
    )


if __name__ == "__main__":
    main()