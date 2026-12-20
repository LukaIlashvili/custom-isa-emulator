"""Unit tests for emulator/cpu.py."""

import unittest

from emulator.cpu import CPU
from isa import OPCODES
from ui.visualizer import CPUBackend


def r_type(op, rd=0, rs1=0, rs2=0):
    return (OPCODES[op] << 12) | (rd << 9) | (rs1 << 6) | (rs2 << 3)


def i_type(op, rd=0, imm=0):
    return (OPCODES[op] << 12) | (rd << 9) | (imm & 0x1FF)


HALT = r_type("HALT")


class RecordingMemory:
    """Fake injected memory that records writes."""

    def __init__(self):
        self.cells = [0] * 256
        self.writes = []

    def read(self, addr):
        return self.cells[addr]

    def write(self, addr, value):
        self.writes.append((addr, value))
        self.cells[addr] = value

    def dump(self):
        return list(self.cells)

    def reset(self):
        self.cells = [0] * 256


def run_steps(program, steps):
    cpu = CPU(program=program)
    for _ in range(steps):
        cpu.step()
    return cpu


class TestInitialState(unittest.TestCase):
    def test_state_shape_matches_visualizer_contract(self):
        state = CPU(program=[HALT]).get_state()
        self.assertEqual(state["pc"], 0)
        self.assertEqual(state["current_instr"], HALT)
        self.assertEqual(state["regs"], [0] * 8)
        self.assertEqual(state["flags"], {"ZF": 0, "NF": 0})
        self.assertEqual(state["memory"], [0] * 256)
        self.assertIsNone(state["last_changed_reg"])
        self.assertIsNone(state["last_changed_mem"])
        self.assertFalse(state["halted"])
        self.assertIsNone(state["error"])

    def test_get_program_returns_copy(self):
        cpu = CPU(program=[HALT])
        cpu.get_program().append(0)
        self.assertEqual(cpu.get_program(), [HALT])


class TestDataInstructions(unittest.TestCase):
    def test_nop_only_advances_pc(self):
        cpu = run_steps([r_type("NOP"), HALT], 1)
        self.assertEqual(cpu.pc, 1)
        self.assertEqual(cpu.regs, [0] * 8)

    def test_ldi(self):
        cpu = run_steps([i_type("LDI", rd=1, imm=10), HALT], 1)
        self.assertEqual(cpu.regs[1], 10)
        self.assertEqual(cpu.pc, 1)
        self.assertEqual(cpu.last_changed_reg, 1)

    def test_r0_is_writable(self):
        cpu = run_steps([i_type("LDI", rd=0, imm=42), HALT], 1)
        self.assertEqual(cpu.regs[0], 42)

    def test_mov(self):
        cpu = run_steps([i_type("LDI", rd=1, imm=7), r_type("MOV", rd=4, rs1=1), HALT], 2)
        self.assertEqual(cpu.regs[4], 7)
        self.assertEqual(cpu.last_changed_reg, 4)

    def test_ldi_and_mov_do_not_touch_flags(self):
        program = [
            r_type("CMP", rs1=0, rs2=0),  # ZF = 1
            i_type("LDI", rd=1, imm=5),
            r_type("MOV", rd=2, rs1=1),
            HALT,
        ]
        cpu = run_steps(program, 3)
        self.assertEqual(cpu.flags, {"ZF": 1, "NF": 0})


class TestALUInstructions(unittest.TestCase):
    def setUp(self):
        self.prefix = [i_type("LDI", rd=1, imm=12), i_type("LDI", rd=2, imm=10)]

    def test_add(self):
        cpu = run_steps(self.prefix + [r_type("ADD", rd=3, rs1=1, rs2=2), HALT], 3)
        self.assertEqual(cpu.regs[3], 22)
        self.assertEqual(cpu.flags, {"ZF": 0, "NF": 0})
        self.assertEqual(cpu.last_changed_reg, 3)

    def test_sub_negative_sets_nf(self):
        cpu = run_steps(self.prefix + [r_type("SUB", rd=3, rs1=2, rs2=1), HALT], 3)
        self.assertEqual(cpu.regs[3], 0xFFFE)
        self.assertEqual(cpu.flags, {"ZF": 0, "NF": 1})

    def test_and(self):
        cpu = run_steps(self.prefix + [r_type("AND", rd=3, rs1=1, rs2=2), HALT], 3)
        self.assertEqual(cpu.regs[3], 12 & 10)

    def test_or(self):
        cpu = run_steps(self.prefix + [r_type("OR", rd=3, rs1=1, rs2=2), HALT], 3)
        self.assertEqual(cpu.regs[3], 12 | 10)

    def test_add_wraps_at_16_bits(self):
        program = [
            i_type("LDI", rd=1, imm=0),
            i_type("LDI", rd=2, imm=1),
            r_type("SUB", rd=1, rs1=1, rs2=2),  # R1 = 0xFFFF
            r_type("ADD", rd=3, rs1=1, rs2=2),  # R3 = 0x10000 -> 0
            HALT,
        ]
        cpu = run_steps(program, 4)
        self.assertEqual(cpu.regs[3], 0)
        self.assertEqual(cpu.flags["ZF"], 1)

    def test_cmp_sets_flags_without_writing_registers(self):
        cpu = run_steps(self.prefix + [r_type("CMP", rs1=1, rs2=1), HALT], 3)
        self.assertEqual(cpu.regs, [0, 12, 10, 0, 0, 0, 0, 0])
        self.assertEqual(cpu.flags, {"ZF": 1, "NF": 0})
        self.assertIsNone(cpu.last_changed_reg)


class TestMemoryInstructions(unittest.TestCase):
    def test_store_then_load(self):
        program = [
            i_type("LDI", rd=1, imm=99),
            i_type("STORE", rd=1, imm=200),
            i_type("LOAD", rd=2, imm=200),
            HALT,
        ]
        cpu = run_steps(program, 2)
        self.assertEqual(cpu.get_state()["memory"][200], 99)
        self.assertEqual(cpu.last_changed_mem, 200)
        self.assertIsNone(cpu.last_changed_reg)
        cpu.step()
        self.assertEqual(cpu.regs[2], 99)
        self.assertIsNone(cpu.last_changed_mem)

    def test_uses_injected_memory(self):
        memory = RecordingMemory()
        cpu = CPU(memory=memory, program=[i_type("LDI", rd=1, imm=3), i_type("STORE", rd=1, imm=8), HALT])
        cpu.run()
        self.assertEqual(memory.writes, [(8, 3)])

    def test_store_out_of_bounds_halts_with_error(self):
        cpu = run_steps([i_type("STORE", rd=1, imm=300), HALT], 1)
        self.assertTrue(cpu.halted)
        self.assertIn("300", cpu.error)
        self.assertEqual(cpu.pc, 0)

    def test_load_out_of_bounds_halts_with_error(self):
        cpu = run_steps([i_type("LOAD", rd=1, imm=256), HALT], 1)
        self.assertTrue(cpu.halted)
        self.assertIsNotNone(cpu.error)


class TestControlFlow(unittest.TestCase):
    def test_jmp(self):
        cpu = run_steps([i_type("JMP", imm=2), r_type("NOP"), HALT], 1)
        self.assertEqual(cpu.pc, 2)

    def test_jz_taken_when_zf_set(self):
        program = [r_type("CMP", rs1=0, rs2=0), i_type("JZ", imm=3), r_type("NOP"), HALT]
        cpu = run_steps(program, 2)
        self.assertEqual(cpu.pc, 3)

    def test_jz_not_taken_when_zf_clear(self):
        program = [i_type("JZ", imm=3), r_type("NOP"), r_type("NOP"), HALT]
        cpu = run_steps(program, 1)
        self.assertEqual(cpu.pc, 1)

    def test_halt_keeps_pc_and_stops(self):
        cpu = run_steps([r_type("NOP"), HALT], 2)
        self.assertTrue(cpu.halted)
        self.assertEqual(cpu.pc, 1)
        self.assertIsNone(cpu.error)

    def test_step_after_halt_is_noop(self):
        cpu = run_steps([HALT], 1)
        before = cpu.get_state()
        self.assertEqual(cpu.step(), before)


class TestFaults(unittest.TestCase):
    def test_unknown_opcode_halts_with_error(self):
        cpu = run_steps([0xC000, HALT], 1)
        self.assertTrue(cpu.halted)
        self.assertIn("opcode", cpu.error.lower())

    def test_running_off_program_end_halts_with_error(self):
        cpu = run_steps([r_type("NOP")], 2)
        self.assertTrue(cpu.halted)
        self.assertIn("PC", cpu.error)

    def test_empty_program_halts_with_error(self):
        cpu = run_steps([], 1)
        self.assertTrue(cpu.halted)
        self.assertIsNotNone(cpu.error)


class TestRunAndReset(unittest.TestCase):
    # Sums 3 + 2 + 1 into R3 with a countdown loop, then stores it to RAM[10].
    SUM_LOOP = [
        i_type("LDI", rd=1, imm=3),           # 0: counter
        i_type("LDI", rd=2, imm=1),           # 1: decrement
        i_type("LDI", rd=3, imm=0),           # 2: sum
        r_type("ADD", rd=3, rs1=3, rs2=1),    # 3: LOOP: sum += counter
        r_type("SUB", rd=1, rs1=1, rs2=2),    # 4: counter -= 1
        i_type("JZ", imm=7),                  # 5: exit when counter == 0
        i_type("JMP", imm=3),                 # 6
        i_type("STORE", rd=3, imm=10),        # 7
        HALT,                                 # 8
    ]

    def test_run_until_halt(self):
        cpu = CPU(program=self.SUM_LOOP)
        state = cpu.run()
        self.assertTrue(state["halted"])
        self.assertIsNone(state["error"])
        self.assertEqual(state["regs"][3], 6)
        self.assertEqual(state["memory"][10], 6)

    def test_run_stops_infinite_loop(self):
        cpu = CPU(program=[i_type("JMP", imm=0)])
        state = cpu.run(max_steps=50)
        self.assertTrue(state["halted"])
        self.assertIn("limit", state["error"])

    def test_reset_clears_state_but_keeps_program(self):
        cpu = CPU(program=self.SUM_LOOP)
        cpu.run()
        state = cpu.reset()
        self.assertEqual(state["regs"], [0] * 8)
        self.assertEqual(state["memory"], [0] * 256)
        self.assertEqual(state["pc"], 0)
        self.assertFalse(state["halted"])
        self.assertEqual(cpu.get_program(), self.SUM_LOOP)


class TestVisualizerContract(unittest.TestCase):
    def test_cpu_backend_step_and_reset(self):
        program = [
            i_type("LDI", rd=1, imm=10),
            i_type("LDI", rd=2, imm=5),
            r_type("ADD", rd=2, rs1=2, rs2=1),
            i_type("STORE", rd=2, imm=5),
            r_type("SUB", rd=3, rs1=2, rs2=2),
            HALT,
        ]
        backend = CPUBackend(CPU(program=program))

        state = backend.get_state()
        self.assertEqual(state["pc"], 0)
        self.assertEqual(state["current_text"], "LDI R1, 10")
        self.assertEqual(len(state["disassembly"]), 6)

        backend.step()  # LDI R1, 10
        backend.step()  # LDI R2, 5
        state = backend.step()  # ADD R2, R2, R1
        self.assertEqual(state["regs"][2], 15)
        self.assertEqual(state["last_changed_reg"], 2)

        state = backend.step()  # STORE R2, 5
        self.assertEqual(state["memory"][5], 15)
        self.assertEqual(state["last_changed_mem"], 5)

        state = backend.step()  # SUB R3, R2, R2
        self.assertEqual(state["regs"][3], 0)
        self.assertEqual(state["flags"], {"ZF": 1, "NF": 0})

        state = backend.step()  # HALT
        self.assertTrue(state["halted"])
        self.assertIsNone(state["error"])

        state = backend.reset()
        self.assertEqual(state["pc"], 0)
        self.assertFalse(state["halted"])
        self.assertEqual(state["memory"][5], 0)

    def test_cpu_backend_out_of_range_pc_text(self):
        backend = CPUBackend(CPU(program=[r_type("NOP")]))
        backend.step()
        state = backend.step()
        self.assertTrue(state["halted"])
        self.assertIsNotNone(state["error"])
        self.assertEqual(state["current_text"], "—")


if __name__ == "__main__":
    unittest.main()
