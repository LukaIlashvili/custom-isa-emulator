"""
CPU: registers (R0-R7), PC, FLAGS, and the Fetch-Decode-Execute loop.
Source of truth: SPEC.md
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol

from emulator import alu
from isa import MEMORY_SIZE, NUM_REGS, WORD_MASK, decode_instruction

ALU_WRITE_OPS = {"ADD", "SUB", "AND", "OR"}
DEFAULT_MAX_STEPS = 10_000


class MemoryLike(Protocol):
    """Contract for emulator/memory.py. Out-of-range addresses must raise IndexError."""

    def read(self, addr: int) -> int: ...
    def write(self, addr: int, value: int) -> None: ...
    def dump(self) -> List[int]: ...
    def reset(self) -> None: ...


class CPUError(Exception):
    """Runtime fault (bad opcode, PC out of program). Surfaced via state['error']."""


class _FallbackMemory:
    """Minimal RAM used when no memory module is injected."""

    def __init__(self, size: int = MEMORY_SIZE) -> None:
        self._cells: List[int] = [0] * size

    def _check(self, addr: int) -> None:
        if not 0 <= addr < len(self._cells):
            raise IndexError(f"Memory address {addr} out of range 0-{len(self._cells) - 1}")

    def read(self, addr: int) -> int:
        self._check(addr)
        return self._cells[addr]

    def write(self, addr: int, value: int) -> None:
        self._check(addr)
        self._cells[addr] = value & WORD_MASK

    def dump(self) -> List[int]:
        return list(self._cells)

    def reset(self) -> None:
        self._cells = [0] * len(self._cells)


class CPU:
    """16-bit CPU. Program words live in their own instruction memory, indexed by PC."""

    def __init__(self, memory: Optional[MemoryLike] = None, program: Optional[List[int]] = None) -> None:
        self.memory: MemoryLike = memory if memory is not None else _FallbackMemory()
        self.program: List[int] = []
        self.regs: List[int] = [0] * NUM_REGS
        self.pc: int = 0
        self.flags: Dict[str, int] = {"ZF": 0, "NF": 0}
        self.halted: bool = False
        self.error: Optional[str] = None
        self.last_changed_reg: Optional[int] = None
        self.last_changed_mem: Optional[int] = None
        self.load_program(program or [])

    def load_program(self, words: List[int]) -> Dict[str, Any]:
        self.program = [word & WORD_MASK for word in words]
        return self.reset()

    def reset(self) -> Dict[str, Any]:
        self.regs = [0] * NUM_REGS
        self.pc = 0
        self.flags = {"ZF": 0, "NF": 0}
        self.halted = False
        self.error = None
        self.last_changed_reg = None
        self.last_changed_mem = None
        self.memory.reset()
        return self.get_state()

    def get_program(self) -> List[int]:
        return list(self.program)

    def get_state(self) -> Dict[str, Any]:
        in_program = 0 <= self.pc < len(self.program)
        return {
            "pc": self.pc,
            "current_instr": self.program[self.pc] if in_program else 0,
            "regs": list(self.regs),
            "flags": dict(self.flags),
            "memory": self.memory.dump(),
            "last_changed_reg": self.last_changed_reg,
            "last_changed_mem": self.last_changed_mem,
            "halted": self.halted,
            "error": self.error,
        }

    def step(self) -> Dict[str, Any]:
        """Run one Fetch-Decode-Execute cycle. Faults halt the CPU instead of raising."""
        if self.halted:
            return self.get_state()

        self.last_changed_reg = None
        self.last_changed_mem = None
        try:
            instr = self._fetch()
            self._execute(decode_instruction(instr))
        except (CPUError, IndexError, ValueError) as exc:
            self.halted = True
            self.error = str(exc)
        return self.get_state()

    def run(self, max_steps: int = DEFAULT_MAX_STEPS) -> Dict[str, Any]:
        for _ in range(max_steps):
            if self.halted:
                break
            self.step()
        if not self.halted:
            self.halted = True
            self.error = f"Step limit ({max_steps}) reached; possible infinite loop"
        return self.get_state()

    def _fetch(self) -> int:
        if not 0 <= self.pc < len(self.program):
            raise CPUError(f"PC={self.pc} is outside the program (length {len(self.program)}); missing HALT?")
        return self.program[self.pc]

    def _execute(self, d: Dict[str, Any]) -> None:
        op = d["mnemonic"]
        rd, rs1, rs2, imm = d["rd"], d["rs1"], d["rs2"], d["imm9"]
        next_pc = self.pc + 1

        if op == "NOP":
            pass
        elif op == "LDI":
            self._write_reg(rd, imm)
        elif op == "MOV":
            self._write_reg(rd, self.regs[rs1])
        elif op in ALU_WRITE_OPS:
            result = alu.execute(op, self.regs[rs1], self.regs[rs2])
            self._set_flags(result)
            self._write_reg(rd, result.value)
        elif op == "CMP":
            self._set_flags(alu.execute("CMP", self.regs[rs1], self.regs[rs2]))
        elif op == "LOAD":
            self._write_reg(rd, self.memory.read(imm))
        elif op == "STORE":
            self.memory.write(imm, self.regs[rd])
            self.last_changed_mem = imm
        elif op == "JMP":
            next_pc = imm
        elif op == "JZ":
            if self.flags["ZF"]:
                next_pc = imm
        elif op == "HALT":
            self.halted = True
            next_pc = self.pc
        else:
            raise CPUError(f"Unknown opcode 0x{d['opcode']:X} at PC={self.pc}")

        self.pc = next_pc

    def _write_reg(self, index: int, value: int) -> None:
        self.regs[index] = value & WORD_MASK
        self.last_changed_reg = index

    def _set_flags(self, result: alu.ALUResult) -> None:
        self.flags = {"ZF": result.zf, "NF": result.nf}


if __name__ == "__main__":
    demo = [
        0x120A,  # LDI R1, 10
        0x1405,  # LDI R2, 5
        0x3488,  # ADD R2, R2, R1
        0x9405,  # STORE R2, 5
        0x4690,  # SUB R3, R2, R2
        0xF000,  # HALT
    ]
    from disassembler import disassemble

    cpu = CPU(program=demo)
    while not cpu.halted:
        text = disassemble(cpu.program[cpu.pc])
        state = cpu.step()
        print(f"{text:<18} PC={state['pc']}  regs={state['regs']}  flags={state['flags']}")
    print(f"RAM[5] = {cpu.get_state()['memory'][5]}, error = {cpu.error}")
