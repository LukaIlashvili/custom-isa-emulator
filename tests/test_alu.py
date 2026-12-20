"""Unit tests for emulator/alu.py."""

import unittest

from emulator.alu import ALUResult, compute_flags, execute


class TestComputeFlags(unittest.TestCase):
    def test_zero_sets_zf(self):
        self.assertEqual(compute_flags(0), (1, 0))

    def test_msb_sets_nf(self):
        self.assertEqual(compute_flags(0x8000), (0, 1))

    def test_positive_clears_both(self):
        self.assertEqual(compute_flags(0x7FFF), (0, 0))


class TestALUExecute(unittest.TestCase):
    def test_add(self):
        self.assertEqual(execute("ADD", 10, 5), ALUResult(value=15, zf=0, nf=0))

    def test_add_wraps_to_zero(self):
        self.assertEqual(execute("ADD", 0xFFFF, 1), ALUResult(value=0, zf=1, nf=0))

    def test_sub(self):
        self.assertEqual(execute("SUB", 10, 3), ALUResult(value=7, zf=0, nf=0))

    def test_sub_equal_sets_zf(self):
        self.assertEqual(execute("SUB", 15, 15), ALUResult(value=0, zf=1, nf=0))

    def test_sub_underflow_sets_nf(self):
        self.assertEqual(execute("SUB", 0, 1), ALUResult(value=0xFFFF, zf=0, nf=1))

    def test_and(self):
        self.assertEqual(execute("AND", 0b1100, 0b1010).value, 0b1000)

    def test_and_zero_sets_zf(self):
        self.assertEqual(execute("AND", 0b0101, 0b1010).zf, 1)

    def test_or(self):
        self.assertEqual(execute("OR", 0b1100, 0b1010).value, 0b1110)

    def test_or_msb_sets_nf(self):
        self.assertEqual(execute("OR", 0x8000, 1).nf, 1)

    def test_cmp_equal(self):
        result = execute("CMP", 7, 7)
        self.assertEqual((result.zf, result.nf), (1, 0))

    def test_cmp_less_than(self):
        result = execute("CMP", 3, 7)
        self.assertEqual((result.zf, result.nf), (0, 1))

    def test_inputs_are_masked_to_16_bits(self):
        self.assertEqual(execute("ADD", 0x1_0001, 0).value, 1)

    def test_unknown_op_raises(self):
        with self.assertRaises(ValueError):
            execute("MUL", 2, 3)


if __name__ == "__main__":
    unittest.main()
