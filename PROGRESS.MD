# Project Progress & Devlog

Quick status board so everyone knows what's done, in progress, or blocked.
Update your row whenever you open a PR or finish a milestone.

## Module Status

| Member | Branch | Status | Notes / Blockers |
| :--- | :--- | :--- | :--- |
| **Luka Ilashvili** | `feat/core-ui` | In Progress | `isa.py`, `disassembler.py` done; building Web UI visualizer with mock backend. |
| **Ilia Dokhnadze** | `feat/parser` | Not Started | — |
| **Luka Asabashvili** | `feat/encoder` | Not Started | — |
| **Anri Vachnadze** | `feat/cpu-alu` | Done (PR pending) | `alu.py` + `cpu.py` with 45 unit tests; CPU state matches `MockBackend` frames. Expects `Memory` with `read`/`write`/`dump`/`reset` (falls back to built-in RAM until `memory.py` lands). |
| **Nika Kononovi** | `feat/mem-debug` | Not Started | — |
| **Giorgi Svanidze** | `feat/tests-examples` | Not Started | — |

## Change Log
- **YYYY-MM-DD — Name:** Short summary of what changed (e.g., `Added opcode table and disassembler`).
- **2026-12-20 — Anri Vachnadze:** Added ALU (`ADD`/`SUB`/`AND`/`OR`/`CMP`, ZF/NF flags) and CPU Fetch-Decode-Execute loop for all 13 opcodes, with tests.