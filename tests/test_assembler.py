"""Unit tests for assembler/parser.py and assembler/encoder.py.

These tests follow the data contract in SPEC.md. They skip until the
assembler modules are merged into main.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARSER_FILE = ROOT / "assembler" / "parser.py"
ENCODER_FILE = ROOT / "assembler" / "encoder.py"


def _module_ready(path):
    return path.exists() and path.stat().st_size > 0


def _normalize(item):
    """Accept either the SPEC dict or a ParsedInstruction-like object."""
    if isinstance(item, dict):
        return {
            "line": item["line"],
            "label": item["label"],
            "op": item["op"],
            "args": [str(arg) for arg in item["args"]],
        }
    operands = getattr(item, "operands", getattr(item, "args", []))
    return {
        "line": getattr(item, "line_number", getattr(item, "line", None)),
        "label": item.label,
        "op": getattr(item, "mnemonic", getattr(item, "op", None)),
        "args": [str(arg) for arg in operands],
    }


@unittest.skipUnless(_module_ready(PARSER_FILE), "assembler/parser.py is not implemented yet")
class TestParser(unittest.TestCase):
    def setUp(self):
        from assembler import parser
        self.parser = parser

    def parse(self, source):
        if hasattr(self.parser, "parse"):
            raw = self.parser.parse(source)
        elif hasattr(self.parser, "parse_lines"):
            raw = self.parser.parse_lines(source)
        else:
            self.fail("parser.py must define parse() or parse_lines()")
        return [_normalize(item) for item in raw]

    def test_spec_example_program(self):
        source = "START: LDI R1, 10\nADD R2, R2, R1\nHALT\n"
        parsed = self.parse(source)
        self.assertEqual(parsed[0]["label"], "START")
        self.assertEqual(parsed[0]["op"], "LDI")
        self.assertEqual(parsed[0]["args"], ["R1", "10"])
        self.assertIsNone(parsed[1]["label"])
        self.assertEqual(parsed[1]["op"], "ADD")
        self.assertEqual(parsed[1]["args"], ["R2", "R2", "R1"])
        self.assertEqual(parsed[2]["op"], "HALT")
        self.assertEqual(parsed[2]["args"], [])

    def test_comments_and_blank_lines_are_ignored(self):
        source = "; comment\n\nLDI R1, 1  # also a comment\nHALT\n"
        parsed = self.parse(source)
        self.assertEqual([item["op"] for item in parsed], ["LDI", "HALT"])

    def test_unknown_instruction_raises(self):
        with self.assertRaises(Exception):
            self.parse("MUL R1, R2, R3\n")

    def test_wrong_operand_count_raises(self):
        with self.assertRaises(Exception):
            self.parse("ADD R1, R2\n")


@unittest.skipUnless(
    _module_ready(PARSER_FILE) and _module_ready(ENCODER_FILE),
    "assembler parser/encoder are not implemented yet",
)
class TestEncoder(unittest.TestCase):
    def test_ldi_and_halt_encoding(self):
        from assembler import encoder, parser

        source = "LDI R1, 10\nHALT\n"
        parsed = parser.parse(source) if hasattr(parser, "parse") else parser.parse_lines(source)
        if hasattr(encoder, "encode"):
            words = encoder.encode(parsed)
        elif hasattr(encoder, "assemble"):
            words = encoder.assemble(source)
        else:
            self.fail("encoder.py must define encode() or assemble()")

        self.assertEqual(len(words), 2)
        self.assertEqual(words[0] >> 12, 0x1)  # LDI
        self.assertEqual((words[0] >> 9) & 0x7, 1)  # R1
        self.assertEqual(words[0] & 0x1FF, 10)
        self.assertEqual(words[1] >> 12, 0xF)  # HALT


if __name__ == "__main__":
    unittest.main()