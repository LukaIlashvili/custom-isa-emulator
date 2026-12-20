"""Start the desktop visualizer with: python main.py"""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from assembler import assemble, binary
from emulator import CPU


EXAMPLES = Path(__file__).resolve().parent / "examples"
BG, PANEL, INK, MUTED = "#101726", "#192337", "#f1f5ff", "#9baccc"
MINT, GOLD = "#61e5c1", "#ffd17c"


class Lab:
    def __init__(self, root):
        self.root = root
        self.timer = None
        self.program = []
        self.cpu = CPU([])
        self.original = ""
        root.title("ISA Lab  /  16-bit assembler and emulator")
        root.geometry("1080x790")
        root.minsize(870, 570)
        root.configure(bg=BG, padx=16, pady=12)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        root.rowconfigure(4, weight=1)
        mono = "Consolas" if root.tk.call("tk", "windowingsystem") == "win32" else "DejaVu Sans Mono"
        self.mono = mono

        bar = tk.Frame(root, bg=BG)
        bar.grid(row=0, sticky="ew", pady=(0, 12))
        tk.Label(bar, text="ISA LAB", font=("Arial", -21, "bold"),
                 bg=BG, fg=MINT).pack(side="left", padx=(0, 22))
        for title, action in [
            ("Open .asm", self.open_file), ("Assemble", self.build),
            ("Save .bin", self.export), ("Step", self.step),
            ("Run", self.toggle), ("Reset", self.reset)
        ]:
            primary = title == "Run"
            button = tk.Button(bar, text=title, command=action, relief="flat",
                               bg=MINT if primary else "#2b3953",
                               fg=BG if primary else INK, cursor="hand2",
                               font=("Arial", -14, "bold"), padx=13, pady=6)
            button.pack(side="left", padx=3)
            if primary:
                self.run_button = button

        panels = tk.Frame(root, bg=BG)
        panels.grid(row=1, sticky="nsew")
        panels.rowconfigure(1, weight=1)
        boxes = []
        for col, title in enumerate(("ASSEMBLY", "PC    MACHINE CODE", "REGISTERS    /    DEC + HEX")):
            panels.columnconfigure(col, weight=1, uniform="panels")
            pad = (0, 10) if col < 2 else 0
            tk.Label(panels, text=title, bg=PANEL, fg=MUTED, anchor="w",
                     font=("Arial", -12, "bold"), padx=12, pady=9).grid(
                         row=0, column=col, sticky="ew", padx=pad)
            box = tk.Text(panels, font=(mono, -14), bg=PANEL, fg=INK,
                          insertbackground=MINT, wrap="none", padx=12, pady=6,
                          width=1, height=10, bd=0, highlightthickness=0, undo=col == 0)
            box.grid(row=1, column=col, sticky="nsew", padx=pad)
            box.tag_configure("active", background="#314760", foreground=GOLD)
            box.tag_configure("value", foreground=MINT)
            boxes.append(box)
        self.source, self.code, self.registers = boxes
        self.source.bind("<<Modified>>", self.edited)
        self.status = tk.Label(root, anchor="w", bg=BG, fg=GOLD,
                               font=(mono, -14), pady=10)
        self.status.grid(row=2, sticky="ew")
        tk.Label(root, text="DATA RAM    /    256 WORDS     ·     DECIMAL     ·     ADDRESS = ROW + COLUMN",
                 font=("Arial", -12, "bold"), bg=PANEL, fg=MUTED,
                 anchor="w", padx=12, pady=7).grid(row=3, sticky="ew")
        self.grid = tk.Canvas(root, bg=PANEL, height=210, width=1, highlightthickness=0)
        self.grid.grid(row=4, sticky="nsew")
        self.grid.bind("<Configure>", lambda event: self.draw_ram())
        self.load(EXAMPLES / "sum.asm")

    def load(self, path):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            messagebox.showerror("Cannot open file", str(exc))
            return
        self.source.delete("1.0", "end")
        self.source.insert("1.0", text)
        self.source.edit_reset()
        self.source.edit_modified(False)
        self.original = text
        self.build()

    def open_file(self):
        self.pause()
        if self.text() != self.original and not messagebox.askyesno(
                "Open file", "Replace the current editor contents? Changes are not saved to disk."):
            return
        path = filedialog.askopenfilename(initialdir=EXAMPLES, filetypes=[("Assembly", "*.asm")])
        if path:
            self.load(Path(path))

    def text(self):
        return self.source.get("1.0", "end-1c")

    def edited(self, event):
        if self.source.edit_modified():
            self.source.edit_modified(False)
            self.pause()
            self.program = []
            self.cpu = CPU([])
            self.render("Source changed. Click Assemble.")

    def build(self):
        self.pause()
        try:
            self.program = assemble(self.text())
        except ValueError as exc:
            self.program = []
            self.cpu = CPU([])
            self.render(str(exc))
            return
        self.cpu = CPU(item.word for item in self.program)
        self.render("Ready")

    def export(self):
        self.pause()
        if not self.program:
            self.build()
        if self.program:
            path = filedialog.asksaveasfilename(defaultextension=".bin",
                                                filetypes=[("Binary", "*.bin")])
            if path:
                try:
                    Path(path).write_bytes(binary(self.program))
                except OSError as exc:
                    messagebox.showerror("Cannot save file", str(exc))

    def reset(self):
        self.pause()
        if self.program:
            self.cpu.reset()
            self.render("Ready")
        else:
            self.build()

    def pause(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.run_button.config(text="Run")

    def step(self):
        self.pause()
        self.advance(False)

    def toggle(self):
        if self.timer is not None:
            self.pause()
            self.render("Paused")
        else:
            self.advance(True)

    def advance(self, running):
        # Schedule one instruction at a time so Pause and Reset stay responsive.
        self.timer = None
        if not self.program:
            self.build()
            if not self.program:
                return
        try:
            self.cpu.step()
        except RuntimeError as exc:
            self.pause()
            self.render(str(exc))
            return
        if self.cpu.halted:
            self.pause()
            self.render("HALT  /  Reset to run again")
        elif running:
            self.run_button.config(text="Pause")
            self.timer = self.root.after(125, self.advance, True)
            self.render("Running")
        else:
            self.render("Paused")

    def render(self, message):
        cpu = self.cpu
        self.status.config(text=f"PC {cpu.pc:03}   ZF {cpu.zf}   NF {cpu.nf}   "
                                f"STEPS {cpu.steps}    |    {message}")
        self.source.tag_remove("active", "1.0", "end")
        self.code.config(state="normal")
        self.code.delete("1.0", "end")
        for pc, item in enumerate(self.program):
            tag = "active" if pc == cpu.pc else ""
            self.code.insert("end", f"{pc:03}   {item.word:016b}\n", tag)
            if tag:
                self.source.tag_add(tag, f"{item.line}.0", f"{item.line}.end")
                self.source.see(f"{item.line}.0")
        self.code.see(f"{cpu.pc + 1}.0")
        self.code.config(state="disabled")

        self.registers.config(state="normal")
        self.registers.delete("1.0", "end")
        for i, value in enumerate(cpu.regs):
            self.registers.insert("end", f"R{i}     {value:5d}     0x{value:04X}\n",
                                  "value" if value else "")
        self.registers.config(state="disabled")
        self.draw_ram()

    def draw_ram(self):
        grid = self.grid
        grid.delete("all")
        w, h = grid.winfo_width() / 17, grid.winfo_height() / 17
        font = (self.mono, -max(9, min(14, int(h * 0.8))))
        for i in range(16):
            grid.create_text((i + 1.5)*w, h/2, text=f"+{i}", font=font, fill=MUTED)
            grid.create_text(w/2, (i + 1.5)*h, text=i*16, font=font, fill=MUTED)
        for addr, value in enumerate(self.cpu.ram):
            row, col = divmod(addr, 16)
            x, y = (col + 1)*w, (row + 1)*h
            grid.create_rectangle(x, y, x+w, y+h, outline=PANEL,
                                  fill=MINT if value else "#212e45")
            grid.create_text(x+w/2, y+h/2, text=value, font=font,
                             fill=BG if value else "#8697b5")


if __name__ == "__main__":
    window = tk.Tk()
    Lab(window)
    window.mainloop()
