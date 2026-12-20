"""16-bit CPU. Only machine words reach the CPU, never assembly text."""

from isa import NAMES, RAM_SIZE, WORD_MASK


class CPU:
    def __init__(self, words):
        self.program = list(words)
        self.reset()

    def reset(self):
        self.regs = [0] * 8
        self.ram = [0] * RAM_SIZE
        self.pc = self.zf = self.nf = self.steps = 0
        self.halted = False

    def step(self):
        if self.halted:
            return
        # Fetch and decode.
        if not 0 <= self.pc < len(self.program):
            raise RuntimeError(f"PC {self.pc} outside program. Missing HALT?")
        word = self.program[self.pc]
        op = NAMES.get(word >> 12)
        rd = (word >> 9) & 7
        a = self.regs[(word >> 6) & 7]
        b = self.regs[(word >> 3) & 7]
        addr = word & 0x1FF
        next_pc = self.pc + 1

        # Execute. Only arithmetic, logical operations and CMP change flags.
        if op == "LDI":
            self.regs[rd] = addr
        elif op == "MOV":
            self.regs[rd] = a
        elif op in ("ADD", "SUB", "CMP", "AND", "OR"):
            if op == "ADD":
                result = a + b
            elif op in ("SUB", "CMP"):
                result = a - b
            elif op == "AND":
                result = a & b
            else:
                result = a | b
            result &= WORD_MASK
            self.zf = int(result == 0)
            self.nf = (result >> 15) & 1
            if op != "CMP":
                self.regs[rd] = result
        elif op in ("LOAD", "STORE"):
            if addr >= RAM_SIZE:
                raise RuntimeError(f"Invalid RAM address: {addr}")
            if op == "LOAD":
                self.regs[rd] = self.ram[addr]
            else:
                self.ram[addr] = self.regs[rd]
        elif op == "JMP" or op == "JZ":
            if op == "JMP" or self.zf:
                next_pc = addr
        elif op == "HALT":
            self.halted = True
            next_pc = self.pc
        elif op != "NOP":
            raise RuntimeError(f"Unknown opcode at PC {self.pc}")
        self.pc = next_pc
        self.steps += 1

    def run(self, limit=10000):
        for _ in range(limit):
            self.step()
            if self.halted:
                return
        raise RuntimeError("Step limit reached. Check the loop.")
