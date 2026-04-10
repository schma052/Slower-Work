# Data Model: CLI XOR String Obfuscator

**Phase 1 Output** | Branch: `001-cli-xor-string-encoder`

## Entities

### RunConfig

Represents the validated user input collected from the interactive CLI prompt.

| Field | Type | Validation |
|-------|------|------------|
| `target_path` | `str` (filesystem path) | Must exist (file or directory); symlinks resolved |
| `min_length` | `int` | ≥ 1 |
| `max_length` | `int` | ≥ `min_length` |
| `passkey` | `str` | Length ≥ 1 (non-empty) |

**State transitions**: None — immutable once validated.

---

### FileTarget

A single file to be scanned and potentially modified.

| Field | Type | Notes |
|-------|------|-------|
| `path` | `str` | Absolute path |
| `language` | `Literal["js", "swift"]` | Determined from extension |
| `content` | `str` | Original file content (read once) |
| `status` | `FileStatus` | See below |

**FileStatus** (enum):
- `PENDING` — not yet processed
- `SKIPPED_ALREADY_ENCODED` — `@@XOR_ENCODED@@` marker found
- `SKIPPED_NO_QUALIFYING_STRINGS` — no strings in range after scanning
- `MODIFIED` — one or more strings were encoded and file was written
- `ERROR` — read or write error (exception captured in `error_message`)

---

### StringMatch

A single string literal found in a file that falls within the qualifying length range.

| Field | Type | Notes |
|-------|------|-------|
| `raw_value` | `str` | The string content (without surrounding quotes) |
| `quote_char` | `str` | `'` or `"` (the original quote character) |
| `start_pos` | `int` | Byte offset in `FileTarget.content` where the full match begins (including quote) |
| `end_pos` | `int` | Byte offset where the full match ends (including quote) |
| `length` | `int` | `len(raw_value)` — character count |

**Validation rules**:
- `min_length ≤ length ≤ max_length`
- Must not be inside a `require(...)` call or `import ... from` statement (JS only)
- Must not contain `\(` (Swift only — interpolation marker)

---

### EncodedString

The XOR-encoded representation of a `StringMatch`.

| Field | Type | Notes |
|-------|------|-------|
| `source` | `StringMatch` | Back-reference to original match |
| `hex_value` | `str` | Lowercase hex string, no prefix (`bytes.hex()` output) |
| `decode_call` | `str` | The replacement expression, e.g. `_xorDecode("a3f2...")` |

**Encoding**: UTF-8 bytes of `raw_value`, XOR'd byte-by-byte against cycling passkey bytes, hex-encoded.

---

### DecodeStub

The injected code block added once per modified file.

| Field | Type | Notes |
|-------|------|-------|
| `language` | `Literal["js", "swift"]` | Determines syntax |
| `marker` | `str` | `"@@XOR_ENCODED@@"` — constant |
| `comment_block` | `str` | Explains encoding scheme and key placeholder |
| `function_body` | `str` | Full function definition text |
| `injection_offset` | `int` | Byte offset in file content where stub is inserted |

**Injection rules**:
- **JS**: After `"use strict";` if present, otherwise at position 0.
- **Swift**: After the last `import` statement if present, otherwise at position 0.
- Stub is injected exactly once per file (double-inject guard via `@@XOR_ENCODED@@` check).

---

### RunSummary

Post-run statistics displayed to the user.

| Field | Type | Notes |
|-------|------|-------|
| `files_scanned` | `int` | Total `.js` + `.swift` files found |
| `files_modified` | `int` | Files where at least one string was encoded |
| `files_skipped_encoded` | `int` | Files skipped due to `@@XOR_ENCODED@@` marker |
| `files_skipped_no_match` | `int` | Files with no qualifying strings |
| `files_errored` | `int` | Files that failed to read or write |
| `strings_encoded` | `int` | Total individual strings encoded across all files |
| `skipped_file_types` | `list[str]` | Non-JS/Swift file extensions encountered (folder mode) |

---

## Data Flow

```
RunConfig
   │
   ├─► [scanner] ──► list[FileTarget]
   │        │
   │        └─► per file: list[StringMatch]  (filtered by length, language rules)
   │
   ├─► [encoder] ──► list[EncodedString]  (XOR + hex per match)
   │
   ├─► [injector] ──► modified file content (replacements + DecodeStub)
   │
   └─► [summary] ──► RunSummary  (printed to stdout)
```

---

## Validation Rules Summary

| Rule | Source |
|------|--------|
| `target_path` exists | FR-002 |
| `min_length ≤ max_length` | FR-002 |
| `passkey` non-empty | FR-002 + research (empty key = no-op XOR) |
| Only `.js`/`.swift` files processed | FR-009 |
| Skip files with `@@XOR_ENCODED@@` | Research (double-encode protection) |
| Skip JS strings in `require`/`import` | Research (JS import exclusion) |
| Skip Swift strings with `\(` | Research (Swift interpolation exclusion) |
| Inject decode stub exactly once per file | SC-003 |
