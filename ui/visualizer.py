"""
Local HTTP server and CPU backend adapter for the Custom 16-Bit ISA Visualizer.
Uses Python stdlib only — no external dependencies required.
"""

from __future__ import annotations

import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Protocol

from disassembler import disassemble
from emulator.cpu import CPU

UI_DIR = Path(__file__).resolve().parent
INDEX_HTML = UI_DIR / "index.html"


class SimulatorBackend(Protocol):
    """Contract expected by the visualizer server."""

    def get_state(self) -> Dict[str, Any]: ...
    def step(self) -> Dict[str, Any]: ...
    def reset(self) -> Dict[str, Any]: ...
    def get_program(self) -> List[int]: ...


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
        in_range = 0 <= state["pc"] < len(self._disassembly)
        state["current_text"] = disassemble(state["current_instr"]) if in_range else "—"
        return state

    def get_state(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.get_state())

    def step(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.step())

    def reset(self) -> Dict[str, Any]:
        return self._with_disassembly(self.cpu.reset())

    def get_program(self) -> List[int]:
        return self.cpu.get_program()


def make_handler(backend: SimulatorBackend):
    class VisualizerHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                if not INDEX_HTML.exists():
                    self.send_error(404, "ui/index.html not found")
                    return
                html = INDEX_HTML.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            if self.path == "/api/state":
                self._send_json(backend.get_state())
                return

            self.send_error(404, "Not found")

        def do_POST(self) -> None:
            if self.path == "/api/step":
                self._send_json(backend.step())
                return

            if self.path == "/api/reset":
                self._send_json(backend.reset())
                return

            self.send_error(404, "Not found")

        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal output quiet unless debugging
            if os.environ.get("ISA_DEBUG") == "1":
                super().log_message(format, *args)

    return VisualizerHandler


def serve(backend: SimulatorBackend, host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    server = HTTPServer((host, port), make_handler(backend))
    url = f"http://{host}:{port}"
    print(f"ISA Visualizer running at {url}  (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down visualizer...")
    finally:
        server.server_close()


if __name__ == "__main__":
    from assembler.encoder import assemble
    from emulator.memory import Memory

    demo_path = Path(__file__).resolve().parents[1] / "examples" / "fibonacci.asm"
    program = assemble(demo_path.read_text(encoding="utf-8"))
    serve(CPUBackend(CPU(memory=Memory(), program=program)))
