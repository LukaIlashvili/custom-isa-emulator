"""Step/run execution controller and breakpoint manager."""

from typing import Callable, Dict, Optional, Set

from emulator.memory import Memory


class Debugger:
    """Controls CPU execution with breakpoints, step/run, and state snapshots."""

    def __init__(self, cpu, memory: Memory) -> None:
        self.cpu = cpu
        self.memory = memory
        self.breakpoints: Set[int] = set()
        self.halted: bool = False
        self.step_count: int = 0

    def add_breakpoint(self, addr: int) -> None:
        self.breakpoints.add(addr)

    def remove_breakpoint(self, addr: int) -> None:
        self.breakpoints.discard(addr)

    def clear_breakpoints(self) -> None:
        self.breakpoints.clear()

    def _get_pc(self) -> int:
        for attr in ("pc", "PC"):
            if hasattr(self.cpu, attr):
                return int(getattr(self.cpu, attr))
        return 0

    def _sync_halted(self, step_result=None) -> None:
        if isinstance(step_result, dict) and step_result.get("halted"):
            self.halted = True
        for attr in ("halted", "is_halted"):
            if getattr(self.cpu, attr, False):
                self.halted = True

    def step(self) -> Dict[str, object]:
        """Execute one CPU instruction and return a state snapshot."""
        self._sync_halted()
        if self.halted:
            return self.snapshot(reason="halted")

        self.memory.clear_changes()
        result = None

        if hasattr(self.cpu, "step"):
            result = self.cpu.step()
        elif hasattr(self.cpu, "tick"):
            result = self.cpu.tick()

        self._sync_halted(result)
        self.step_count += 1
        reason = "halted" if self.halted else "step"
        return self.snapshot(reason=reason)

    def run(
        self,
        max_steps: int = 10_000,
        on_step: Optional[Callable[[Dict[str, object]], None]] = None,
    ) -> Dict[str, object]:
        """Run until HALT, breakpoint, or max_steps."""
        self._sync_halted()
        skip_initial_bp = self._get_pc() in self.breakpoints and self.step_count > 0
        first_iter = True

        while not self.halted and self.step_count < max_steps:
            pc = self._get_pc()
            if pc in self.breakpoints and not (first_iter and skip_initial_bp):
                return self.snapshot(reason="breakpoint")
            first_iter = False

            frame = self.step()
            if on_step is not None:
                on_step(frame)
            if self.halted:
                break

        reason = "halted" if self.halted else "max_steps"
        return self.snapshot(reason=reason)

    def reset(self) -> None:
        """Reset memory, CPU (if supported), and debugger counters."""
        self.memory.reset()
        if hasattr(self.cpu, "reset"):
            self.cpu.reset()
        self.halted = False
        self.step_count = 0

    def snapshot(self, reason: str = "state") -> Dict[str, object]:
        """Return a snapshot of debugger and memory state."""
        return {
            "reason": reason,
            "step_count": self.step_count,
            "pc": self._get_pc(),
            "halted": self.halted,
            "breakpoints": sorted(self.breakpoints),
            "memory": self.memory.dump(),
            "memory_changes": self.memory.changes(),
        }