# Tasks: CLI XOR String Obfuscator

**Input**: Design documents from `/specs/001-cli-xor-string-encoder/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli-contract.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Project package structure and test scaffolding

- [X] T001 Create src/xor_obfuscator/ package with empty module stubs: __init__.py, __main__.py, cli.py, scanner.py, encoder.py, injector.py, summary.py
- [X] T002 [P] Create tests/unit/ and tests/integration/ directories with __init__.py files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data structures and XOR encoding logic shared across all user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Define RunConfig, FileTarget (with FileStatus enum: PENDING, SKIPPED_ALREADY_ENCODED, SKIPPED_NO_QUALIFYING_STRINGS, MODIFIED, ERROR), StringMatch, EncodedString, DecodeStub, and RunSummary dataclasses in src/xor_obfuscator/__init__.py
- [X] T004 [P] Implement xor_encode(plaintext: str, passkey: str) -> str — UTF-8 encode plaintext, XOR each byte against cycling passkey bytes (passkey.encode('utf-8')), return bytes.hex() (lowercase, no prefix) in src/xor_obfuscator/encoder.py

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Single File Obfuscation (Priority: P1) 🎯 MVP

**Goal**: Run the tool against a single .js or .swift file; qualifying strings are XOR-encoded in place, the decode stub is injected exactly once, and the file remains runnable after a human or LLM fills in the passkey.

**Independent Test**: Run `python -m xor_obfuscator`, provide path to a .js file with string literals of lengths 4, 15, and 80, set min=8 max=100 and any passkey. Verify: 4-char string is unchanged; 15-char and 80-char strings are replaced with `_xorDecode("...")` calls; exactly one `@@XOR_ENCODED@@` comment block and `_xorDecode` function are injected; a second run on the same file is a no-op.

### Implementation for User Story 1

- [X] T005 [US1] Implement interactive CLI prompt loop (4 prompts: path → min_length → max_length → passkey) with per-prompt validation and re-prompting on error, passkey input suppressed via getpass, returning a validated RunConfig in src/xor_obfuscator/cli.py
- [X] T006 [P] [US1] Implement scan_file(content: str, language: str, config: RunConfig) -> list[StringMatch] using JS regex `(['"])(?:[^\\]|\\.)*?\1` with require()/import post-filter and Swift regex `"(?:[^"\\]|\\.)*"` with `\(` interpolation post-filter; apply min/max character length filter; return list of StringMatch with raw_value, quote_char, start_pos, end_pos in src/xor_obfuscator/scanner.py
- [X] T007 [P] [US1] Implement build_stub(language: str) -> str returning the full JS or Swift decode stub (@@XOR_ENCODED@@ marker + comment block + _xorDecode function body per research.md); implement inject_stub(content: str, stub: str, language: str) -> str placing stub after `"use strict";` (JS) or after the last import statement (Swift), or at position 0 if neither present in src/xor_obfuscator/injector.py
- [X] T008 [US1] Implement apply_encodings(content: str, matches: list[StringMatch], passkey: str) -> tuple[str, list[EncodedString]] that iterates matches in reverse order (by start_pos descending to preserve offsets), calls encoder.xor_encode(match.raw_value, passkey), and replaces each full match (including quotes) with `_xorDecode("hexvalue")` in src/xor_obfuscator/injector.py
- [X] T009 [US1] Implement double-encode guard in src/xor_obfuscator/injector.py: add is_already_encoded(content: str) -> bool that returns True if '@@XOR_ENCODED@@' appears anywhere in content; use this guard as the first check in the processing pipeline to return FileStatus.SKIPPED_ALREADY_ENCODED
- [X] T010 [US1] Implement single-file processing pipeline in src/xor_obfuscator/__main__.py: call cli.collect_config() → read file content → is_already_encoded() check → scan_file() → apply_encodings() → inject_stub() → write modified content to file in place → set FileTarget.status to MODIFIED or SKIPPED_NO_QUALIFYING_STRINGS as appropriate

**Checkpoint**: User Story 1 is fully functional — single-file obfuscation works end-to-end

---

## Phase 4: User Story 2 — Folder Traversal (Priority: P2)

**Goal**: Provide a folder path; the tool recursively discovers all .js and .swift files, processes each independently via the US1 pipeline, skips non-.js/.swift files (recording their extensions), and continues processing remaining files if any single file errors.

**Independent Test**: Point the tool at a folder containing .js, .swift, and .md files spread across nested subdirectories. Confirm: only .js and .swift files with qualifying strings are modified; .md files are untouched; already-encoded files are skipped; a file with a permission error does not abort the run.

### Implementation for User Story 2

- [X] T011 [US2] Implement collect_targets(path: str) -> tuple[list[FileTarget], list[str]] using os.walk to recursively enumerate all files; append FileTarget(path, language) for .js and .swift files; collect all other extensions into skipped_extensions list in src/xor_obfuscator/scanner.py
- [X] T012 [US2] Extend src/xor_obfuscator/__main__.py to detect directory vs. file input after RunConfig is validated: if directory, call scanner.collect_targets() and iterate, running the US1 processing pipeline per file; wrap each file's read/write in try/except, set FileTarget.status = ERROR on exception, print "ERROR: Could not [read/write] /path: reason" to stderr, and continue to next file
- [X] T013 [US2] Thread skipped_file_types from scanner.collect_targets() into RunSummary.skipped_file_types so non-.js/.swift extensions appear in the post-run summary in src/xor_obfuscator/__main__.py

**Checkpoint**: User Stories 1 and 2 are both independently functional

---

## Phase 5: User Story 3 — Post-run Summary and LLM Handoff (Priority: P3)

**Goal**: After every run (single file or folder), display a formatted summary table to stdout showing files scanned/modified/skipped/errored and strings encoded. Every modified file contains a comment block sufficient for an LLM to fill in the passkey and complete the decode function without any additional context.

**Independent Test**: Run the tool against a 5-file folder; verify the terminal output matches the exact format in cli-contract.md (=== Run Complete ===, aligned columns, Skipped file types line). Hand a modified .js file to an LLM with no additional prompt; confirm the LLM locates [/* KEY_BYTES */], inserts the correct byte array, and produces a working decode function based solely on the in-file comments.

### Implementation for User Story 3

- [X] T014 [P] [US3] Implement print_summary(summary: RunSummary) -> None in src/xor_obfuscator/summary.py producing the exact stdout format from cli-contract.md: "=== Run Complete ===" header, left-aligned labels with right-aligned counts, and a "Skipped file types:" line (omit line if list is empty)
- [X] T015 [US3] Wire RunSummary accumulation into src/xor_obfuscator/__main__.py: initialize a RunSummary, increment files_scanned, files_modified, files_skipped_encoded, files_skipped_no_match, files_errored, and strings_encoded as each FileTarget is processed, then call summary.print_summary() as the final step before exit
- [X] T016 [P] [US3] Audit and finalize the comment block text in both JS and Swift stubs in src/xor_obfuscator/injector.py: confirm it includes the @@XOR_ENCODED@@ marker, encoding scheme label, plain-language XOR decode instructions, and KEY_BYTES placeholder example exactly as specified in cli-contract.md LLM Handoff Contract

**Checkpoint**: All three user stories are complete

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: CLI hardening, exit codes, and final validation

- [X] T017 [P] Implement KeyboardInterrupt and top-level exception handling in src/xor_obfuscator/__main__.py: catch KeyboardInterrupt for clean abort; wrap entire main() in a bare except to print unexpected errors to stderr and exit with code 1; normal completion (including partial file errors) exits with code 0
- [X] T018 [P] Audit src/xor_obfuscator/cli.py for all edge-case re-prompt paths: empty passkey, min_length > max_length, path does not exist, single file with non-.js/.swift extension — ensure each prints a clear error and re-prompts rather than crashing
- [X] T019 Run end-to-end validation against the quickstart.md example session: execute `python -m xor_obfuscator`, follow the exact prompts, and confirm terminal output format and a modified file's stub match the before/after example in cli-contract.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 — MVP increment
- **US2 (Phase 4)**: Depends on US1 complete (extends __main__.py processing loop)
- **US3 (Phase 5)**: T014 and T016 are independent; T015 depends on US1+US2 __main__.py being complete
- **Polish (Phase 6)**: Depends on all user stories complete

### User Story Dependencies

- **US1 (P1)**: No inter-story dependencies — implement first for MVP
- **US2 (P2)**: Extends the US1 single-file pipeline in __main__.py; requires US1 complete
- **US3 (P3)**: summary.py (T014) and injector audit (T016) can start anytime after T007; wiring (T015) requires US1+US2 __main__.py complete

### Within US1

- T005 (cli.py), T006 (scanner.py), and T007 (injector.py) touch different files — run in parallel
- T008 (apply_encodings in injector.py) depends on T007 (same file, different function)
- T009 (double-encode guard in injector.py) depends on T007 (same file)
- T010 (__main__.py wiring) depends on T005, T006, T007, T008, T009

### Parallel Opportunities

- T001 + T002: Setup tasks (different directories)
- T003 + T004: Foundational tasks (__init__.py vs encoder.py)
- T005 + T006 + T007: Core US1 implementation (cli.py, scanner.py, injector.py)
- T014 + T016: US3 summary.py and injector audit
- T017 + T018: Polish tasks (__main__.py exit codes, cli.py edge cases)

---

## Parallel Example: User Story 1

```bash
# These three tasks touch different files — run simultaneously:
Task T005: "Implement CLI prompt loop in src/xor_obfuscator/cli.py"
Task T006: "Implement string literal scanner in src/xor_obfuscator/scanner.py"
Task T007: "Implement decode stub builder + injector in src/xor_obfuscator/injector.py"

# Then in parallel (both extend injector.py independently):
Task T008: "Implement apply_encodings in src/xor_obfuscator/injector.py"
Task T009: "Implement double-encode guard in src/xor_obfuscator/injector.py"

# Finally (depends on all above):
Task T010: "Wire single-file pipeline in src/xor_obfuscator/__main__.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational — CRITICAL, blocks everything
3. Complete Phase 3: User Story 1 (T005–T010)
4. **STOP and VALIDATE**: `python -m xor_obfuscator` on a single .js and .swift file
5. Proceed to US2 and US3 once MVP is validated

### Incremental Delivery

1. Setup + Foundational → package skeleton and XOR core ready
2. US1 → single-file obfuscation works (MVP — shippable)
3. US2 → folder traversal and batch processing
4. US3 → summary table and LLM handoff polish
5. Each story is independently testable and adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Phase 1 + Phase 2 together (fast)
2. Once Foundational is done:
   - Developer A: T005, T006, T007 simultaneously → T008, T009 → T010 (US1 complete)
   - Developer B: T014 (summary.py) in parallel while US1 finishes
3. US2 (T011–T013) begins immediately after US1 checkpoint
4. US3 wiring (T015) after US2 __main__.py is stable

---

## Notes

- [P] tasks touch different files — no coordination needed
- Passkey must NEVER be stored, logged, echoed, or appear in any output beyond the in-file comment placeholder
- No external dependencies — stdlib only (`re`, `os`, `sys`, `getpass`)
- Process matches in reverse order (T008) to avoid offset corruption during in-place string replacement
- The @@XOR_ENCODED@@ marker is the sole double-encode guard — do not add additional state
- Each user story phase should be independently testable before proceeding to the next
