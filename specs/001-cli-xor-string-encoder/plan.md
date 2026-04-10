# Implementation Plan: CLI XOR String Obfuscator

**Branch**: `001-cli-xor-string-encoder` | **Date**: 2026-04-09 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `/specs/001-cli-xor-string-encoder/spec.md`

## Summary

A standalone Python CLI tool (stdlib-only) that scans `.js` and `.swift` source files for string literals within a user-specified length range, XOR-encodes them in-place, and injects a language-appropriate decode stub + key placeholder + comment block — leaving the file runnable once an LLM fills in the passkey.

## Technical Context

**Language/Version**: Python 3.8+ (stdlib only)  
**Primary Dependencies**: `re`, `os`, `sys` (Python standard library — no pip dependencies)  
**Storage**: N/A — reads and writes source files in-place  
**Testing**: pytest (dev dependency only, not shipped)  
**Target Platform**: Cross-platform CLI (macOS, Linux, Windows)  
**Project Type**: CLI tool (single-script or small package)  
**Performance Goals**: 50 JS/Swift files with 500 combined qualifying strings processed in < 60 seconds  
**Constraints**: No external dependencies; passkey never stored or logged; no backup files created (user uses VCS)  
**Scale/Scope**: Single file to folder of 50+ files; interactive CLI prompt sequence (path → min → max → passkey)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

> **Note**: The project constitution (`/.specify/memory/constitution.md`) is currently a placeholder template and has not been configured for this project. No project-specific gates are defined. Constitution check passes vacuously — no violations to report.

**Post-design re-check**: No structural complexity (no databases, no distributed systems, no multi-project repos). Single-script CLI with stdlib. No gates triggered.

## Project Structure

### Documentation (this feature)

```text
specs/001-cli-xor-string-encoder/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   └── cli-contract.md
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
src/
├── xor_obfuscator/
│   ├── __init__.py
│   ├── __main__.py        # Entry point: python -m xor_obfuscator
│   ├── cli.py             # Interactive prompt loop, argument validation
│   ├── scanner.py         # String literal detection (JS + Swift regex)
│   ├── encoder.py         # XOR encode/decode logic
│   ├── injector.py        # Decode stub + key placeholder + comment injection
│   └── summary.py         # Post-run summary output

tests/
├── unit/
│   ├── test_encoder.py    # XOR encode/decode, passkey cycling, hex output
│   ├── test_scanner.py    # Regex matching for JS/Swift string literals
│   └── test_injector.py   # Stub injection, double-inject guard, comment block
└── integration/
    └── test_cli.py        # Full end-to-end: process file, verify output
```

**Structure Decision**: Single Python package (`src/xor_obfuscator/`) with clear module separation. Invoked as `python -m xor_obfuscator`. Tests split into unit (fast, no file I/O) and integration (temp files).

## Complexity Tracking

> *No constitution violations. This section is intentionally empty.*
