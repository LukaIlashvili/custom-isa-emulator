"""256-word 16-bit RAM with bounds checking and change tracking."""

from typing import Dict, List, Optional, Set

from isa import MEMORY_SIZE, WORD_MASK


class Memory:
    """Memory module for the 16-bit ISA emulator."""

    def __init__(self, size: int = MEMORY_SIZE) -> None:
        self.size: int = size
        self.data: List[int] = [0] * size
        self.last_written: Optional[int] = None
        self.changed_addrs: Set[int] = set()

    def _validate_addr(self, addr: int) -> None:
        if not isinstance(addr, int) or isinstance(addr, bool):
            raise TypeError(f"Address must be an int, got {type(addr).__name__}")
        if not (0 <= addr < self.size):
            raise IndexError(f"Memory address out of bounds: {addr} (expected 0..{self.size - 1})")

    def read(self, addr: int) -> int:
        """Read a 16-bit word from memory."""
        self._validate_addr(addr)
        return self.data[addr]

    def write(self, addr: int, val: int) -> None:
        """Write a 16-bit word to memory and track changes."""
        self._validate_addr(addr)
        if not isinstance(val, int) or isinstance(val, bool):
            raise TypeError(f"Value must be an int, got {type(val).__name__}")
        masked = val & WORD_MASK
        if self.data[addr] != masked:
            self.changed_addrs.add(addr)
        self.data[addr] = masked
        self.last_written = addr

    def dump(self) -> List[int]:
        """Return a copy of the entire memory array."""
        return list(self.data)

    def clear_changes(self) -> None:
        """Clear tracked writes for the current step."""
        self.changed_addrs.clear()
        self.last_written = None

    def changes(self) -> Dict[str, object]:
        """Return metadata about addresses written since clear_changes()."""
        return {
            "last_written": self.last_written,
            "changed_addrs": sorted(self.changed_addrs),
        }

    def reset(self) -> None:
        """Zero out memory and reset change tracking."""
        self.data = [0] * self.size
        self.clear_changes()