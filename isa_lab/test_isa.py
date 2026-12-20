import unittest
from pathlib import Path

from assembler import assemble, binary
from emulator import CPU


def machine(source):
    return CPU(row.word for row in assemble(source))


def example(name):
    source = Path(__file__).with_name("examples").joinpath(name).read_text(encoding="utf-8")
    cpu = machine(source)
    cpu.run()
    return cpu


class AssemblerTests(unittest.TestCase):
    def test_binary_bytes(self):
        program = assemble("LDI R1, 10\nADD R2, R2, R1\nHALT")
        self.assertEqual(binary(program), bytes.fromhex("12 0A 34 88 F0 00"))

    def test_labels_and_comments(self):
        program = assemble("; skip\nstart: jz done\n JMP START # back\nDONE:\n HALT")
        self.assertEqual([i.word for i in program], [0xB002, 0xA000, 0xF000])
        self.assertEqual(program[-1].line, 5)

    def test_bad_input_reports_line(self):
        for text in ("LDI R8, 1", "LDI R0, 256", "LOAD R0, -1", "STORE R2, 256",
                     "JMP missing", "JZ 3", "ADD R1, R2", "XYZ", "NOP R1", "CMP R1, 5"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Line 2:"):
                assemble(f"NOP\n{text}\nHALT")

    def test_invalid_labels(self):
        for text in ("a: NOP\nA: HALT", "JMP end\nend:", "1bad: NOP"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                assemble(text)

    def test_program_size_boundary(self):
        text = "JMP end\n" + "NOP\n" * 510 + "end: HALT"
        self.assertEqual(assemble(text)[0].word, 0xA1FF)
        with self.assertRaises(ValueError):
            assemble(text + "\nNOP")


class EmulatorTests(unittest.TestCase):
    def test_sum(self):
        cpu = example("sum.asm")
        self.assertEqual((cpu.regs[1], cpu.regs[4], cpu.ram[10]), (15, 15, 15))
        self.assertEqual(cpu.steps, 25)

    def test_fibonacci(self):
        cpu = example("fibonacci.asm")
        self.assertEqual(cpu.regs[1:3], [8, 13])
        self.assertEqual(cpu.ram[20:22], [8, 13])
        self.assertEqual(cpu.steps, 48)

    def test_logic_and_comparison(self):
        cpu = machine("LDI R1, 0b1100\nLDI R2, 0xA\nAND R3,R1,R2\nOR R4,R1,R2\nCMP R2,R1\nHALT")
        cpu.run()
        self.assertEqual(cpu.regs[:5], [0, 12, 10, 8, 14])
        self.assertEqual((cpu.zf, cpu.nf), (0, 1))

    def test_wrap_and_flags(self):
        cpu = machine("LDI R0,1\nSUB R7,R1,R0\nADD R7,R7,R0\nHALT")
        cpu.step()
        cpu.step()
        self.assertEqual((cpu.regs[7], cpu.nf, cpu.zf), (65535, 1, 0))
        cpu.step()
        self.assertEqual((cpu.regs[7], cpu.nf, cpu.zf), (0, 0, 1))

    def test_halt_and_reset(self):
        cpu = machine("NOP\nLDI R0,255\nSTORE R0,255\nHALT")
        cpu.run()
        cpu.step()
        self.assertEqual((cpu.steps, cpu.pc, cpu.ram[255]), (4, 3, 255))
        cpu.reset()
        self.assertFalse(cpu.halted)
        self.assertEqual((cpu.pc, cpu.steps, cpu.regs[0], cpu.ram[255]), (0, 0, 0, 0))
        cpu.run()
        self.assertEqual(cpu.ram[255], 255)

    def test_missing_halt(self):
        with self.assertRaisesRegex(RuntimeError, "Missing HALT"):
            machine("NOP").run()

    def test_run_limit(self):
        with self.assertRaisesRegex(RuntimeError, "Step limit"):
            machine("JMP 0").run(limit=10)

    def test_invalid_machine_code(self):
        for word in (0xC000, 0x8100, 0x91FF):
            with self.subTest(word=word), self.assertRaises(RuntimeError):
                CPU([word]).step()


if __name__ == "__main__":
    unittest.main()
