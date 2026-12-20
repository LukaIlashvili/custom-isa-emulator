import unittest

from assembler.parser import ISA_ARITY, ParseError, parse
from isa import OPCODES


class ParserTests(unittest.TestCase):
    def test_parser_instruction_set_matches_isa(self):
        self.assertEqual(set(ISA_ARITY), set(OPCODES))

    def test_parser_accepts_spec_mnemonics(self):
        cases = (
            ("LDI R1, 10", "LDI"),
            ("JZ target\ntarget: HALT", "JZ"),
        )

        for source, mnemonic in cases:
            with self.subTest(source=source):
                instructions = parse(source)
                self.assertEqual(instructions[0].mnemonic, mnemonic)

    def test_parser_rejects_non_isa_mnemonics(self):
        for mnemonic in ("LOADI", "JEQ", "JNE", "ADDI"):
            with self.subTest(mnemonic=mnemonic):
                with self.assertRaisesRegex(ParseError, "Unknown instruction"):
                    parse(f"{mnemonic} R1, 1")


if __name__ == "__main__":
    unittest.main()
