"""Unit tests for assembler/encoder.py and the full assemble -> CPU pipeline."""

import subprocess
import sys
import unittest
from pathlib import Path

from assembler.encoder import EncodeError, assemble, encode, to_bytes
from assembler.parser import ParseError, parse
from disassembler import disassemble
from emulator.cpu import CPU
from emulator.memory import Memory
from isa import OPCODES

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def r_type(op, rd=0, rs1=0, rs2=0):
    return (OPCODES[op] << 12) | (rd << 9) | (rs1 << 6) | (rs2 << 3)


def i_type(op, rd=0, imm=0):
    return (OPCODES[op] << 12) | (rd << 9) | (imm & 0x1FF)


class TestEncoding(unittest.TestCase):
    def test_visualizer_demo_program(self):
        source = "LDI R1, 10\nLDI R2, 5\nADD R2, R2, R1\nSTORE R2, 5\nSUB R3, R2, R2\nHALT\n"
        self.assertEqual(assemble(source), [0x120A, 0x1405, 0x3488, 0x9405, 0x4690, 0xF000])

    def test_every_opcode(self):
        source = "\n".join([
            "NOP",
            "LDI R7, 255",
            "MOV R1, R2",
            "ADD R1, R2, R3",
            "SUB R4, R5, R6",
            "AND R7, R0, R1",
            "OR R2, R3, R4",
            "CMP R5, R6",
            "LOAD R3, 200",
            "STORE R4, 0",
            "JMP 12",
            "JZ 0",
            "HALT",
        ])
        self.assertEqual(assemble(source), [
            r_type("NOP"),
            i_type("LDI", rd=7, imm=255),
            r_type("MOV", rd=1, rs1=2),
            r_type("ADD", rd=1, rs1=2, rs2=3),
            r_type("SUB", rd=4, rs1=5, rs2=6),
            r_type("AND", rd=7, rs1=0, rs2=1),
            r_type("OR", rd=2, rs1=3, rs2=4),
            r_type("CMP", rs1=5, rs2=6),
            i_type("LOAD", rd=3, imm=200),
            i_type("STORE", rd=4, imm=0),
            i_type("JMP", imm=12),
            i_type("JZ", imm=0),
            r_type("HALT"),
        ])

    def test_hex_and_binary_literals(self):
        self.assertEqual(assemble("LDI R1, 0x0A\nLDI R2, 0b101\nHALT"),
                         [i_type("LDI", rd=1, imm=10), i_type("LDI", rd=2, imm=5), r_type("HALT")])

    def test_forward_and_backward_labels(self):
        source = "START: JZ END\nJMP START\nEND: HALT\n"
        self.assertEqual(assemble(source), [i_type("JZ", imm=2), i_type("JMP", imm=0), r_type("HALT")])

    def test_labels_are_case_insensitive(self):
        self.assertEqual(assemble("loop: JMP LOOP")[0], i_type("JMP", imm=0))

    def test_label_on_its_own_line(self):
        self.assertEqual(assemble("JMP DONE\nDONE:\n  HALT"), [i_type("JMP", imm=1), r_type("HALT")])

    def test_encode_accepts_parser_output(self):
        self.assertEqual(encode(parse("LDI R1, 10\nHALT")), [0x120A, 0xF000])

    def test_disassembler_round_trip(self):
        lines = ["LDI R1, 10", "MOV R2, R1", "ADD R3, R1, R2", "CMP R1, R2", "STORE R3, 7", "JZ 0", "HALT"]
        words = assemble("\n".join(lines))
        self.assertEqual([disassemble(word) for word in words], lines)

    def test_to_bytes_is_big_endian(self):
        self.assertEqual(to_bytes([0x120A, 0xF000]), bytes([0x12, 0x0A, 0xF0, 0x00]))


class TestEncodingErrors(unittest.TestCase):
    def assert_encode_error(self, source, fragment):
        with self.assertRaises(EncodeError) as ctx:
            assemble(source)
        self.assertIn(fragment, str(ctx.exception))

    def test_undefined_label(self):
        self.assert_encode_error("JMP NOWHERE\nHALT", "Undefined label 'NOWHERE'")

    def test_duplicate_label_case_insensitive(self):
        self.assert_encode_error("loop: NOP\nLOOP: HALT", "Duplicate label")

    def test_bool_rejected_as_number(self):
        from assembler.encoder import _number
        with self.assertRaises(EncodeError):
            _number(True, 256, "an immediate")

    def test_error_reports_line_number(self):
        self.assert_encode_error("NOP\n\nLDI R1, 300\nHALT", "Line 3")

    def test_ldi_immediate_out_of_range(self):
        self.assert_encode_error("LDI R1, 256", "0-255")

    def test_negative_immediate(self):
        self.assert_encode_error("LDI R1, -1", "0-255")

    def test_memory_address_out_of_range(self):
        self.assert_encode_error("STORE R1, 256", "0-255")

    def test_register_expected(self):
        self.assert_encode_error("ADD R1, R2, 5", "register")

    def test_number_where_register_expected_in_ldi(self):
        self.assert_encode_error("LDI 5, R1", "register")

    def test_jump_target_outside_program(self):
        self.assert_encode_error("JMP 5\nHALT", "outside the program")

    def test_bracket_memory_syntax_rejected(self):
        self.assert_encode_error("LOAD R1, [5]", "address")

    def test_empty_program(self):
        self.assert_encode_error("; nothing here\n", "No instructions")

    def test_parser_errors_still_propagate(self):
        with self.assertRaises(ParseError):
            assemble("MUL R1, R2, R3")


class TestExamplePrograms(unittest.TestCase):
    def assemble_example(self, name):
        return assemble((EXAMPLES / name).read_text(encoding="utf-8"))

    def test_add_loop_matches_hand_encoded_program(self):
        self.assertEqual(self.assemble_example("add_loop.asm"), [
            i_type("LDI", rd=1, imm=0),
            i_type("LDI", rd=2, imm=1),
            i_type("LDI", rd=3, imm=5),
            r_type("ADD", rd=1, rs1=1, rs2=2),
            r_type("SUB", rd=3, rs1=3, rs2=2),
            i_type("LDI", rd=4, imm=0),
            r_type("CMP", rs1=3, rs2=4),
            i_type("JZ", imm=9),
            i_type("JMP", imm=3),
            r_type("HALT"),
        ])

    def test_fibonacci_matches_hand_encoded_program(self):
        self.assertEqual(self.assemble_example("fibonacci.asm"), [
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
            r_type("HALT"),
        ])

    def test_add_loop_runs_on_cpu_with_team_memory(self):
        state = CPU(memory=Memory(), program=self.assemble_example("add_loop.asm")).run()
        self.assertIsNone(state["error"])
        self.assertEqual(state["regs"][1], 5)

    def test_fibonacci_runs_on_cpu_with_team_memory(self):
        state = CPU(memory=Memory(), program=self.assemble_example("fibonacci.asm")).run()
        self.assertIsNone(state["error"])
        self.assertEqual((state["regs"][1], state["regs"][2]), (8, 13))


class TestMainHeadless(unittest.TestCase):
    def run_main(self, *args):
        return subprocess.run(
            [sys.executable, "main.py", *args],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )

    def test_headless_run_prints_listing_and_final_state(self):
        result = self.run_main("examples/fibonacci.asm", "--headless")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0x1200", result.stdout)
        self.assertIn("R2 = 13", result.stdout)

    def test_assembly_error_exits_cleanly(self):
        bad = ROOT / "tests" / "_bad_program.asm"
        bad.write_text("JMP NOWHERE\n", encoding="utf-8")
        try:
            result = self.run_main(str(bad), "--headless")
        finally:
            bad.unlink()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Undefined label", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
