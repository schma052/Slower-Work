# CLI Contract: XOR String Obfuscator

**Phase 1 Output** | Branch: `001-cli-xor-string-encoder`

## Invocation

```
python -m xor_obfuscator
```

No flags or positional arguments. All input is collected interactively.

---

## Interactive Prompt Sequence

The CLI presents four prompts in order. Each validates before proceeding. On invalid input, it re-prompts (not aborts).

```
Target path (file or directory): <user input>
Minimum string length (inclusive): <user input>
Maximum string length (inclusive): <user input>
Passkey: <user input>
```

### Prompt 1 — Target Path

| Property | Value |
|----------|-------|
| Prompt text | `Target path (file or directory): ` |
| Input type | String (filesystem path) |
| Validation | Path must exist (`os.path.exists`). If single file, must have `.js` or `.swift` extension. |
| On error | Print error message, re-prompt. |
| Example | `/Users/alice/project/app.js` or `/Users/alice/project/src` |

### Prompt 2 — Minimum String Length

| Property | Value |
|----------|-------|
| Prompt text | `Minimum string length (inclusive): ` |
| Input type | Integer ≥ 1 |
| Validation | Must be a positive integer. |
| On error | Print error, re-prompt. |
| Example | `8` |

### Prompt 3 — Maximum String Length

| Property | Value |
|----------|-------|
| Prompt text | `Maximum string length (inclusive): ` |
| Input type | Integer ≥ min_length |
| Validation | Must be integer; must be ≥ min_length. |
| On error | Print error, re-prompt. |
| Example | `200` |

### Prompt 4 — Passkey

| Property | Value |
|----------|-------|
| Prompt text | `Passkey: ` |
| Input type | String, length ≥ 1 |
| Validation | Non-empty string. |
| On error | Print error, re-prompt. |
| Notes | Not echoed to terminal (use `getpass` or suppress echo). Not stored or logged. |
| Example | `mysecretkey` |

---

## Stdout Contract

### During processing

No output during file processing (silent by default). If a file is skipped, a brief one-line message is printed:

```
Skipping already-encoded file: /path/to/file.js
```

### Post-run summary

```
=== Run Complete ===
Files scanned:          12
Files modified:          8
Files already encoded:   1
Files with no matches:   2
Files errored:           1
Strings encoded:        47

Skipped file types: .md, .txt
```

All summary output goes to **stdout**.

### Error messages

Per-file errors (read/write failures) are printed to **stderr**:

```
ERROR: Could not read /path/to/file.swift: Permission denied
ERROR: Could not write /path/to/other.js: Disk full
```

Fatal validation errors (bad path, invalid prompt input) are printed to **stderr** before re-prompting.

---

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Run completed (even if some files errored — partial success is still success) |
| `1` | Fatal error: unrecoverable (e.g., KeyboardInterrupt, unexpected exception) |

---

## File Modification Contract

Given a file `/path/to/app.js` with this content:

**Before:**
```javascript
"use strict";

const greeting = "Hello, World!";
const short = "Hi";
```

**After** (min=8, max=200, passkey="abc"):
```javascript
"use strict";

// @@XOR_ENCODED@@
// Encoding: XOR with repeating passkey, hex output (lowercase, 2 chars/byte, no prefix)
// To decode: XOR each byte of the hex string against the passkey bytes, cycling the key
// Key placeholder: replace [/* KEY_BYTES */] with the passkey as an array of char codes
//   e.g., for key "abc": [0x61, 0x62, 0x63]
function _xorDecode(hexStr) {
  var key = [/* KEY_BYTES */];
  var bytes = [];
  for (var i = 0; i < hexStr.length; i += 2) {
    bytes.push(parseInt(hexStr.substr(i, 2), 16));
  }
  var chars = [];
  for (var j = 0; j < bytes.length; j++) {
    chars.push(String.fromCharCode(bytes[j] ^ key[j % key.length]));
  }
  return chars.join('');
}

const greeting = _xorDecode("3a2b1c...");  // was: "Hello, World!"
const short = "Hi";  // untouched (length 2 < min 8)
```

**Guarantees**:
- The string `"Hi"` (length 2) is unchanged.
- `"Hello, World!"` (length 13) is replaced with a `_xorDecode(...)` call.
- The decode stub is injected exactly once.
- A second run of the tool on this file will be a no-op (skipped, `@@XOR_ENCODED@@` detected).

---

## LLM Handoff Contract

The comment block immediately above `_xorDecode` must contain sufficient instructions for an LLM to:
1. Identify the `[/* KEY_BYTES */]` placeholder.
2. Replace it with the passkey bytes encoded as an array of hex char codes.
3. Verify the function is otherwise complete and correct.

The comment block text is fixed and deterministic — same output every time regardless of passkey. Only the hex-encoded string arguments to `_xorDecode(...)` calls are passkey-dependent.
