# Quickstart: CLI XOR String Obfuscator

**Phase 1 Output** | Branch: `001-cli-xor-string-encoder`

## Prerequisites

- Python 3.8+ (no external dependencies)
- Source files under version control (no backups are created)

## Run

```bash
python -m xor_obfuscator
```

The tool will prompt for:
1. **Target path** — a single `.js` or `.swift` file, or a directory to scan recursively
2. **Minimum string length** — shortest string to encode (inclusive, e.g. `8`)
3. **Maximum string length** — longest string to encode (inclusive, e.g. `200`)
4. **Passkey** — your XOR key (not echoed, not stored)

## Example session

```
$ python -m xor_obfuscator
Target path (file or directory): ./src
Minimum string length (inclusive): 8
Maximum string length (inclusive): 200
Passkey:

=== Run Complete ===
Files scanned:           5
Files modified:          3
Files already encoded:   0
Files with no matches:   2
Files errored:           0
Strings encoded:        14
```

## What the tool does to each file

1. Finds string literals (single or double quoted) whose character length is within your range.
2. XOR-encodes each qualifying string with your passkey (cycling it byte-by-byte), outputs as lowercase hex.
3. Replaces each string in the source with `_xorDecode("...hex...")`.
4. Injects a `_xorDecode` function stub and a key placeholder comment at the top of the file.

The file is **immediately runnable once you fill in the passkey bytes** in the injected stub.

## Next step — filling in the passkey (LLM handoff)

Open any modified file. Find the comment block above `_xorDecode`. It contains full instructions. You or an LLM can complete the function by replacing `[/* KEY_BYTES */]` with the passkey byte array, e.g. for key `"abc"`:

```javascript
var key = [0x61, 0x62, 0x63];
```

## Running tests

```bash
pytest tests/
```

Unit tests cover encoding logic, regex scanning, and stub injection. Integration tests process real temp files and verify output.

## Project structure

```
src/xor_obfuscator/
├── __main__.py    # Entry point
├── cli.py         # Interactive prompts + validation
├── scanner.py     # Regex-based string literal extraction
├── encoder.py     # XOR encode logic
├── injector.py    # Decode stub injection
└── summary.py     # Post-run summary output

tests/
├── unit/          # test_encoder.py, test_scanner.py, test_injector.py
└── integration/   # test_cli.py
```
