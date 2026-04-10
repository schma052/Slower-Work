# Feature Specification: CLI XOR String Obfuscator

**Feature Branch**: `001-cli-xor-string-encoder`  
**Created**: 2026-04-09  
**Status**: Draft  
**Input**: User description: "A CLI tool that scans JS and Swift source files for string literals within a prescribed length range, XOR-encodes them in place, injects runtime decoding stubs (key variable + decode function) into each file so the obfuscated file runs identically to the original, and leaves comments describing the encoding key and how to decode — designed so an LLM can later fill in the passkey hardcoding."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Obfuscate strings in a single JS or Swift file (Priority: P1)

A user runs the CLI tool, provides a path to a single JS or Swift source file, sets a minimum string length of 8 and a maximum of 200, enters a passkey, and the tool encodes every qualifying string literal. Each encoded string is replaced with a runtime call to a decode function so the file continues to execute identically to the original. The tool injects the decode function stub and a key placeholder variable into the file, with comments explaining what the key is and how XOR decoding works.

**Why this priority**: This is the entire value proposition in its simplest form. All other stories extend this flow.

**Independent Test**: Run the tool against a single `.js` file with known string literals of various lengths. Execute the output file (with a temporary hardcoded passkey) and confirm runtime behavior is identical to the original. Verify each encoded string has a corresponding decode call.

**Acceptance Scenarios**:

1. **Given** a `.js` file with strings of lengths 4, 15, and 80, and a min/max of 8–100, **When** the tool runs, **Then** the 15- and 80-character strings are replaced with `decode(encodedHex)` calls, the 4-character string is untouched, and a decode function stub and key variable placeholder are injected.
2. **Given** a `.swift` file with qualifying strings, **When** the tool runs, **Then** the same encoding and decode-call substitution occurs using Swift-compatible syntax for the injected stub.
3. **Given** a file where no strings fall within the length range, **When** the tool runs, **Then** the file is not modified and the user is informed.

---

### User Story 2 - Obfuscate strings across an entire folder (Priority: P2)

A user provides a folder path. The tool walks the folder recursively, processes all `.js` and `.swift` files, and applies the encoding pass to each one independently — injecting decode stubs and key placeholders per file.

**Why this priority**: Batch processing is the practical use case for obfuscating a whole project. Builds directly on P1.

**Independent Test**: Point the tool at a folder with JS and Swift files mixed with unrelated file types. Confirm only `.js` and `.swift` files are modified and that each processed file runs correctly after key substitution.

**Acceptance Scenarios**:

1. **Given** a folder with `.js`, `.swift`, and `.md` files, **When** the tool runs, **Then** only `.js` and `.swift` files with qualifying strings are modified; `.md` files are skipped.
2. **Given** a deeply nested folder, **When** the tool runs, **Then** files in all subdirectories are discovered and processed.
3. **Given** all qualifying strings in a file are already encoded (re-run scenario), **When** the tool runs, **Then** the tool either skips already-encoded strings or handles them without producing double-encoded output.

---

### User Story 3 - Post-run summary and LLM handoff readiness (Priority: P3)

After the encoding pass, the user sees a summary of files scanned, strings encoded, and files modified. The output files are structured so that an LLM can be given a file, locate the key placeholder comment, and write the passkey variable assignment and wire up the decode function with minimal additional instruction.

**Why this priority**: Auditability and the LLM handoff are important but the tool delivers value without them if needed.

**Independent Test**: Run the tool, hand a modified file to an LLM with the instruction "fill in the passkey and complete the decode function." Confirm the LLM can do so correctly based solely on the comments in the file.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** the user views the terminal output, **Then** they see a table or list: files scanned, files modified, strings encoded.
2. **Given** an output file, **When** an LLM reads it, **Then** the LLM can identify exactly where to insert the passkey value and decode function body from comments alone.

---

### Edge Cases

- What happens when a file cannot be read or written (permissions error)?
- What happens when min length is greater than max length?
- What happens when the path does not exist?
- What happens when the passkey is a single character or empty string?
- What happens when a string literal contains escape sequences or Unicode?
- What happens when the tool is run twice on the same file (double-encode risk)?
- What happens when a file has no string literals at all?
- What happens with template literals in JS (backtick strings)?
- What happens with multi-line strings?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The tool MUST present an interactive CLI prompt sequence: (1) file or folder path, (2) minimum string length (inclusive), (3) maximum string length (inclusive), (4) passkey.
- **FR-002**: The tool MUST validate the path exists and that min ≤ max; display clear errors and re-prompt or abort on invalid input.
- **FR-003**: The tool MUST scan target files for string literals and select those whose character length falls within the inclusive min–max range.
- **FR-004**: The tool MUST XOR-encode each qualifying string using the passkey, cycling the passkey as needed, and represent the result as an embeddable hex or base64 literal.
- **FR-005**: The tool MUST replace each qualifying string literal in the source file with a call to an injected decode function, passing the encoded value as the argument — so the file's runtime behavior is unchanged once the passkey is filled in.
- **FR-006**: The tool MUST inject a decode function stub and a key placeholder variable into each modified file using syntax appropriate to that file's language (JS or Swift).
- **FR-007**: The tool MUST insert a comment block (near the injected stub) that states: the passkey label, the encoding scheme used, and a plain-language explanation of how to reverse it (XOR byte-for-byte with the same key) — sufficient for an LLM to complete the implementation without additional context.
- **FR-008**: The tool MUST leave strings outside the length range unmodified.
- **FR-009**: The tool MUST skip non-JS and non-Swift files when processing a folder, reporting any skipped file types in the summary.
- **FR-010**: The tool MUST display a post-run summary: files scanned, files modified, total strings encoded.
- **FR-011**: The tool MUST handle per-file read/write errors gracefully without aborting the entire run.

### Key Entities

- **Target Path**: File system path (file or directory) provided by the user.
- **String Literal**: A string value in source code that qualifies by character length.
- **Passkey**: User-supplied plain text used as the repeating XOR key.
- **Encoded Value**: XOR-transformed string stored as hex or base64 in the source file.
- **Decode Call**: A runtime function invocation that replaces the original string literal, returning the original value when executed with the correct key.
- **Decode Stub**: The injected function definition (and key placeholder variable) added to each modified file.
- **Encoding Comment Block**: A comment near the stub that documents the key label, encoding scheme, and decoding instructions for an LLM.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of qualifying string literals in a target file are replaced with decode calls — no qualifying string is left as plaintext.
- **SC-002**: An obfuscated file, after a human or LLM fills in the passkey variable, runs identically to the original with zero behavior changes.
- **SC-003**: Every modified file contains exactly one injected decode stub and key placeholder (no duplicates on re-run, no missing stubs).
- **SC-004**: An LLM given only a modified output file can identify the key placeholder and correctly implement the passkey assignment and decode function body without any additional instructions beyond the in-file comments.
- **SC-005**: A folder of 50 JS/Swift files with a combined 500 qualifying strings is fully processed in under 60 seconds.
- **SC-006**: The user can complete the full CLI interaction in under 90 seconds for a single file.

## Assumptions

- The tool is a standalone Python script requiring no external dependencies beyond the Python standard library.
- Target languages are JavaScript (`.js`) and Swift (`.swift`) only; all other file types encountered in folder traversal are silently skipped.
- The passkey is a plain text string; it is not hashed or derived — used as-is for XOR.
- Encoded values are stored as hex strings (e.g., `"a3f2..."`) embedded as string arguments to the decode call.
- String length is measured in characters, not bytes.
- The decode stub is injected once per file, at the top or bottom of the file, in a location that does not break the file's existing structure.
- Multi-line and template literal string handling scope will be determined during planning — the spec assumes single-line quoted strings as the primary target.
- No backup of original files is created; the user is expected to use version control.
- The passkey is not stored or logged anywhere by the tool; the in-file comment is the only artifact.
- The LLM step (hardcoding the passkey and implementing the decode function body) is entirely out of scope for this tool — the tool only prepares the file for that step.
