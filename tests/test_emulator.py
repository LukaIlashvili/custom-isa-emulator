"""Unit tests for the emulator using already-encoded machine code.

The assembler is not on main yet, so these tests feed 16-bit words
directly into the CPU. After the assembler lands, the same programs
can be assembled from examples/*.asm.
"""

import unittest
from pathlib import Path

from assembler.encoder import assemble
from emulator.cpu import CPU
from emulator.debugger import Debugger
from emulator.memory import Memory
from isa import OPCODES

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def r_type(op, rd=0, rs1=0, rs2=0):
    return (OPCODES[op] << 12) | (rd << 9) | (rs1 << 6) | (rs2 << 3)


def i_type(op, rd=0, imm=0):
    return (OPCODES[op] << 12) | (rd << 9) | (imm & 0x1FF)


HALT = r_type("HALT")


def run_program(words):
    cpu = CPU(program=words)
    return cpu.run()


class TestExampleFiles(unittest.TestCase):
    def test_add_loop_example_exists_and_ends_with_halt(self):
        text = (EXAMPLES / "add_loop.asm").read_text(encoding="utf-8")
        self.assertTrue(text.strip())
        self.assertIn("HALT", text)
        self.assertIn("LOOP:", text)

    def test_fibonacci_example_exists_and_ends_with_halt(self):
        text = (EXAMPLES / "fibonacci.asm").read_text(encoding="utf-8")
        self.assertTrue(text.strip())
        self.assertIn("HALT", text)
        self.assertIn("LOOP:", text)


class TestMemoryAndJumps(unittest.TestCase):
    def test_store_then_load(self):
        state = run_program([
            i_type("LDI", rd=1, imm=42),
            i_type("STORE", rd=1, imm=7),
            i_type("LOAD", rd=2, imm=7),
            HALT,
        ])
        self.assertIsNone(state["error"])
        self.assertEqual(state["regs"][2], 42)
        self.assertEqual(state["memory"][7], 42)

    def test_jmp_skips_instruction(self):
        state = run_program([
            i_type("LDI", rd=1, imm=1),
            i_type("JMP", imm=3),
            i_type("LDI", rd=1, imm=99),
            HALT,
        ])
        self.assertIsNone(state["error"])
        self.assertEqual(state["regs"][1], 1)

    def test_jz_taken_when_zero(self):
        state = run_program([
            i_type("LDI", rd=1, imm=5),
            i_type("LDI", rd=2, imm=5),
            r_type("CMP", rs1=1, rs2=2),
            i_type("JZ", imm=5),
            i_type("LDI", rd=3, imm=99),
            HALT,
        ])
        self.assertIsNone(state["error"])
        self.assertEqual(state["flags"]["ZF"], 1)
        self.assertEqual(state["regs"][3], 0)

    def test_jz_not_taken_when_not_zero(self):
        state = run_program([
            i_type("LDI", rd=1, imm=5),
            i_type("LDI", rd=2, imm=4),
            r_type("CMP", rs1=1, rs2=2),
            i_type("JZ", imm=5),
            i_type("LDI", rd=3, imm=99),
            HALT,
        ])
        self.assertIsNone(state["error"])
        self.assertEqual(state["flags"]["ZF"], 0)
        self.assertEqual(state["regs"][3], 99)

    def test_out_of_range_load_sets_error(self):
        state = run_program([
            i_type("LOAD", rd=1, imm=300),
            HALT,
        ])
        self.assertTrue(state["halted"])
        self.assertIsNotNone(state["error"])


class TestDemoPrograms(unittest.TestCase):
    def test_add_loop_machine_code(self):
        # Same program as examples/add_loop.asm
        program = [
            i_type("LDI", rd=1, imm=0),
            i_type("LDI", rd=2, imm=1),
            i_type("LDI", rd=3, imm=5),
            r_type("ADD", rd=1, rs1=1, rs2=2),
            r_type("SUB", rd=3, rs1=3, rs2=2),
            i_type("LDI", rd=4, imm=0),
            r_type("CMP", rs1=3, rs2=4),
            i_type("JZ", imm=9),
            i_type("JMP", imm=3),
            HALT,
        ]
        state = run_program(program)
        self.assertIsNone(state["error"])
        self.assertTrue(state["halted"])
        self.assertEqual(state["regs"][1], 5)

    def test_fibonacci_machine_code(self):
        # Same program as examples/fibonacci.asm
        program = [
            i_type("LDI", rd=1, imm=0),
            i_type("LDI", rd=2, imm=1),
            i_type("LDI", rd=3, imm=6),
            i_type("LDI", rd=4, imm=1),
            r_type("ADD", rd=5, rs1=1, rs2=2),
            r_type("MOV", rd=1, rs1=2),
            r_type("MOV", rd=2, rs1=5),
            r_type("SUB", rd=3, rs1=3, rs2=4),
            i_type("LDI", rd=6, imm=0),
            r_type("CMP", rs1=3, rs2=6),
            i_type("JZ", imm=12),
            i_type("JMP", imm=4),
            HALT,
        ]
        state = run_program(program)
        self.assertIsNone(state["error"])
        self.assertTrue(state["halted"])
        self.assertEqual(state["regs"][1], 8)
        self.assertEqual(state["regs"][2], 13)


class TestMemoryAndDebugger(unittest.TestCase):
    def test_memory_bounds_type_and_changes(self):
        mem = Memory()
        mem.write(4, 0x1_002A)
        self.assertEqual(mem.read(4), 0x002A)
        self.assertEqual(mem.changes(), {"last_written": 4, "changed_addrs": [4]})
        mem.clear_changes()
        self.assertEqual(mem.changes(), {"last_written": None, "changed_addrs": []})
        with self.assertRaises(IndexError):
            mem.read(-1)
        with self.assertRaises(IndexError):
            mem.write(256, 1)
        with self.assertRaises(TypeError):
            mem.read(True)
        with self.assertRaises(TypeError):
            mem.write(0, "bad")
        mem.reset()
        self.assertEqual(mem.read(4), 0)

    def test_debugger_breakpoints_resume_and_reset(self):
        words = assemble("LDI R1, 1\nLDI R2, 2\nSTORE R2, 5\nHALT\n")
        mem = Memory()
        cpu = CPU(memory=mem, program=words)
        dbg = Debugger(cpu, mem)

        dbg.add_breakpoint(2)
        snap = dbg.run()
        self.assertEqual(snap["reason"], "breakpoint")
        self.assertEqual(snap["pc"], 2)
        self.assertEqual(mem.read(5), 0)

        snap = dbg.run()
        self.assertEqual(snap["reason"], "halted")
        self.assertEqual(mem.read(5), 2)

        dbg.reset()
        self.assertEqual(dbg.step_count, 0)
        self.assertFalse(dbg.halted)
        self.assertEqual(mem.read(5), 0)

    def test_debugger_step_syncs_externally_halted_cpu(self):
        cpu = CPU(program=[HALT])
        dbg = Debugger(cpu, cpu.memory)
        cpu.run()
        snap = dbg.step()
        self.assertTrue(snap["halted"])
        self.assertEqual(snap["reason"], "halted")
        self.assertEqual(dbg.step_count, 0)


if __name__ == "__main__":
    unittest.main()