"""
Local HTTP server and backend adapter for the Custom 16-Bit ISA Visualizer.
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

UI_DIR = Path(__file__).resolve().parent
INDEX_HTML = UI_DIR / "index.html"


class SimulatorBackend(Protocol):
    """Contract expected by the visualizer server."""

    def get_state(self) -> Dict[str, Any]: ...
    def step(self) -> Dict[str, Any]: ...
    def reset(self) -> Dict[str, Any]: ...
    def get_program(self) -> List[int]: ...


class MockBackend:
    """
    Standalone mock sequence matching SPEC.md so the UI can be built and
    tested before emulator/ is merged.
    """

    def __init__(self) -> None:
        self._program: List[int] = [
            0x120A,  # 0: LDI R1, 10
            0x1405,  # 1: LDI R2, 5
            0x3488,  # 2: ADD R2, R2, R1   (R2 = 15)
            0x9405,  # 3: STORE R2, 5      (RAM[5] = 15)
            0x4690,  # 4: SUB R3, R2, R2   (R3 = 0, ZF=1)
            0xF000,  # 5: HALT
        ]
        self._frames: List[Dict[str, Any]] = self._build_frames()
        self._index: int = 0

    def _build_frames(self) -> List[Dict[str, Any]]:
        mem_after_store = [0] * 256
        mem_after_store[5] = 15

        return [
            {
                "pc": 0,
                "current_instr": self._program[0],
                "regs": [0, 0, 0, 0, 0, 0, 0, 0],
                "flags": {"ZF": 0, "NF": 0},
                "memory": [0] * 256,
                "last_changed_reg": None,
                "last_changed_mem": None,
                "halted": False,
            },
            {
                "pc": 1,
                "current_instr": self._program[1],
                "regs": [0, 10, 0, 0, 0, 0, 0, 0],
                "flags": {"ZF": 0, "NF": 0},
                "memory": [0] * 256,
                "last_changed_reg": 1,
                "last_changed_mem": None,
                "halted": False,
            },
            {
                "pc": 2,
                "current_instr": self._program[2],
                "regs": [0, 10, 5, 0, 0, 0, 0, 0],
                "flags": {"ZF": 0, "NF": 0},
                "memory": [0] * 256,
                "last_changed_reg": 2,
                "last_changed_mem": None,
                "halted": False,
            },
            {
                "pc": 3,
                "current_instr": self._program[3],
                "regs": [0, 10, 15, 0, 0, 0, 0, 0],
                "flags": {"ZF": 0, "NF": 0},
                "memory": [0] * 256,
                "last_changed_reg": 2,
                "last_changed_mem": None,
                "halted": False,
            },
            {
                "pc": 4,
                "current_instr": self._program[4],
                "regs": [0, 10, 15, 0, 0, 0, 0, 0],
                "flags": {"ZF": 0, "NF": 0},
                "memory": mem_after_store,
                "last_changed_reg": None,
                "last_changed_mem": 5,
                "halted": False,
            },
            {
                "pc": 5,
                "current_instr": self._program[5],
                "regs": [0, 10, 15, 0, 0, 0, 0, 0],
                "flags": {"ZF": 1, "NF": 0},
                "memory": mem_after_store,
                "last_changed_reg": 3,
                "last_changed_mem": None,
                "halted": False,
            },
            {
                "pc": 5,
                "current_instr": self._program[5],
                "regs": [0, 10, 15, 0, 0, 0, 0, 0],
                "flags": {"ZF": 1, "NF": 0},
                "memory": mem_after_store,
                "last_changed_reg": None,
                "last_changed_mem": None,
                "halted": True,
            },
        ]

    def get_program(self) -> List[int]:
        return list(self._program)

    def get_state(self) -> Dict[str, Any]:
        frame = dict(self._frames[self._index])
        frame["disassembly"] = [
            {"addr": i, "raw": f"0x{word:04X}", "text": disassemble(word)}
            for i, word in enumerate(self._program)
        ]
        frame["current_text"] = disassemble(frame["current_instr"])
        return frame

    def step(self) -> Dict[str, Any]:
        if self._index < len(self._frames) - 1:
            self._index += 1
        return self.get_state()

    def reset(self) -> Dict[str, Any]:
        self._index = 0
        return self.get_state()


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
    serve(MockBackend())