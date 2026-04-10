# Research: CLI XOR String Obfuscator

**Phase 0 Output** | Branch: `001-cli-xor-string-encoder`

## 1. JS String Literal Regex

**Decision**: `(['"])(?:[^\\]|\\.)*?\1` (Python `re`-compatible)

**Rationale**: Non-greedy content match `(?:[^\\]|\\.)*?` handles escaped quotes inside strings. Backreference `\1` enforces matching quote type. Stdlib-compatible with Python `re`.

**Template literals (backticks)**: Excluded by default — embedded `${...}` expressions cannot be reliably detected with a simple regex; encoding those bytes would corrupt the expression.

**`require()` / `import` strings**: Post-filter — after regex extraction, check if the match is the sole string argument in a `require(...)` call or `from "..."` import statement; skip those. Clearer than a complex negative lookahead.

**Alternatives considered**: Atomic grouping / possessive quantifiers (not available in Python `re`), full AST parsing (adds dependencies, out of scope for stdlib-only tool).

---

## 2. Swift String Literal Regex

**Decision**: `"(?:[^"\\]|\\.)*"` (Python `re`-compatible)

**Rationale**: Mirrors JS approach — non-quote/non-backslash content OR escaped sequences. Swift only uses double quotes for basic strings, so no backreference needed.

**Multi-line strings (`"""..."""`)**: Excluded — span multiple lines, making line-by-line or naive single-pass regex error-prone. Covers <5% of real strings anyway.

**String interpolation (`\(...)`)**: Secondary filter after match — if `r'\('` appears in the matched string content, skip it. Encoding `\(expr)` bytes would corrupt the interpolation.

**Alternatives considered**: Full Swift parser (no stdlib solution), regex with multi-line flag (complex, high false-positive risk for unrelated `"` characters).

---

## 3. JS Decode Stub

**Decision**: Top-level function declaration injected immediately after any `"use strict";` directive (if present) or at the very top of the file otherwise.

```javascript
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
```

**Rationale**: Function declarations are hoisted in JS — safe regardless of where in the file usage calls appear. ES5-compatible `var` avoids strict-mode `const`/`let` edge cases in legacy files. Placed after `"use strict"` because directives must be the first statement.

**Alternatives considered**: ES6 arrow function (not hoisted, creates reference-before-use risk), module export (breaks non-module files), injection at bottom (hoisting means top-injection is equivalent but more visible).

---

## 4. Swift Decode Stub

**Decision**: Top-level function injected after `import` statements, before any class/struct/enum definitions.

```swift
// @@XOR_ENCODED@@
// Encoding: XOR with repeating passkey, hex output (lowercase, 2 chars/byte, no prefix)
// To decode: XOR each byte of the hex string against the passkey bytes, cycling the key
// Key placeholder: replace [/* KEY_BYTES */] with the passkey as [UInt8]
//   e.g., for key "abc": [0x61, 0x62, 0x63]
func _xorDecode(_ hexStr: String) -> String {
    let key: [UInt8] = [/* KEY_BYTES */]
    var bytes: [UInt8] = []
    for i in stride(from: 0, to: hexStr.count, by: 2) {
        let start = hexStr.index(hexStr.startIndex, offsetBy: i)
        let end = hexStr.index(start, offsetBy: 2)
        if let byte = UInt8(String(hexStr[start..<end]), radix: 16) {
            bytes.append(byte)
        }
    }
    var result = ""
    for (index, byte) in bytes.enumerated() {
        result.append(Character(UnicodeScalar(byte ^ key[index % key.count])))
    }
    return result
}
```

**Rationale**: Swift evaluates top-level declarations in source order. Function must appear before any call sites. After imports, before types, is the safest universal injection point. `UnicodeScalar` handles byte-to-Character conversion correctly. Stdlib-only Swift (no Foundation required).

**Alternatives considered**: Injecting inside a class extension (requires identifying a class, fragile), injecting at bottom of file (risky in Swift due to source-order evaluation).

---

## 5. Double-Encode Protection

**Decision**: Check for the string `@@XOR_ENCODED@@` anywhere in the file before processing. If found, skip the file and report it as "already encoded."

```python
ENCODED_MARKER = '@@XOR_ENCODED@@'

if ENCODED_MARKER in file_content:
    # skip — already processed
```

**Rationale**: The marker comment is injected as part of the decode stub. It uses `@@` delimiters unlikely to appear in real source code. O(n) string search, stdlib-only. Visible to humans as a signal that the file was tool-processed.

**Alternatives considered**: Regex search for `_xorDecode(` (fragile if user renames), variable name uniqueness check (fragile), file modification timestamp (not reliable across VCS).

---

## 6. XOR Encoding / Hex Format

**Decision**: Encode source string as UTF-8 bytes, XOR each byte against cycling passkey bytes, output via `bytes.hex()` (lowercase, no prefix, 2 chars per byte).

```python
def xor_encode(plaintext: str, passkey: str) -> str:
    key = passkey.encode('utf-8')
    data = plaintext.encode('utf-8')
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data)).hex()
```

**Rationale**: `bytes.hex()` is Python stdlib (3.5+), always lowercase. Both JS `parseInt(str, 16)` and Swift `UInt8(str, radix: 16)` accept lowercase hex without issue. No prefix means simpler parse logic in the decode stubs.

**Edge cases resolved**:
- Non-ASCII source strings: UTF-8 encoding handles them correctly.
- Null bytes: hex-encoded as `"00"`, round-trip safely.
- Empty passkey: must be validated and rejected before this function is called (FR-002 covers this).

**Alternatives considered**: Base64 (slightly larger output, requires `atob`/Data(base64Encoded:) in stubs), uppercase hex (equivalent, less conventional), big-endian multi-byte encoding (unnecessary complexity for byte-level XOR).

---

## Summary

| Question | Decision |
|----------|----------|
| JS regex | `(['"])(?:[^\\]\|\\.)*?\1` + post-filter imports/require |
| Swift regex | `"(?:[^"\\]\|\\.)*"` + skip interpolated strings |
| JS stub | Top-level function after `"use strict"`, ES5-compatible `var` |
| Swift stub | Top-level function after `import` statements |
| Double-encode | Check for `@@XOR_ENCODED@@` marker; skip if present |
| Hex format | `bytes.hex()` — lowercase, no prefix, 2 chars/byte |
