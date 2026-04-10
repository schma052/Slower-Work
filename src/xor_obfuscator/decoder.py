import re
from typing import Optional, Tuple

from xor_obfuscator.injector import ENCODED_MARKER

# Matches the key array in JS: var key = [0x70, 0x73];
# or Swift:                     let key: [UInt8] = [0x70, 0x73]
_KEY_RE = re.compile(
    r'var key\s*=\s*\[([^\]]+)\]'
    r'|let key:\s*\[UInt8\]\s*=\s*\[([^\]]+)\]'
)

_DECODE_CALL_RE = re.compile(r'_xorDecode\("([0-9a-f]+)"\)')

# Stub injected mid-file (preceded by a \n the injector added before it)
_STUB_RE = re.compile(r'\n// @@XOR_ENCODED@@.*?^}\n', re.DOTALL | re.MULTILINE)
# Stub injected at the very start of the file
_STUB_RE_START = re.compile(r'^// @@XOR_ENCODED@@.*?^}\n\n?', re.DOTALL | re.MULTILINE)


def _parse_key(content: str) -> Optional[bytes]:
    m = _KEY_RE.search(content)
    if not m:
        return None
    raw = m.group(1) or m.group(2)
    result = []
    for part in raw.split(','):
        part = part.strip()
        if not part:
            continue
        result.append(int(part, 16) if part.startswith(('0x', '0X')) else int(part))
    return bytes(result) if result else None


def _xor_decode_hex(hex_str: str, key: bytes) -> str:
    data = bytes.fromhex(hex_str)
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data)).decode('utf-8')


def decode_content(content: str) -> Tuple[str, int]:
    """Decode an XOR-encoded file back to its original form.

    Returns (restored_content, number_of_strings_decoded).
    Raises ValueError if the file is not encoded or the key cannot be extracted.
    """
    if ENCODED_MARKER not in content:
        raise ValueError("File does not appear to be XOR-encoded.")

    key = _parse_key(content)
    if key is None:
        raise ValueError(
            "Could not extract key bytes from stub. "
            "The file may have been encoded with an older version of this tool "
            "that did not embed the key."
        )

    count = [0]

    def replace_call(m: re.Match) -> str:
        count[0] += 1
        decoded = _xor_decode_hex(m.group(1), key)
        # Re-escape backslashes and double quotes for safe re-insertion as a
        # double-quoted string literal (original quote char is not preserved).
        escaped = decoded.replace('\\', '\\\\').replace('"', '\\"')
        return f'"{escaped}"'

    result = _DECODE_CALL_RE.sub(replace_call, content)
    # Remove stub — try start-of-file pattern first, then mid-file pattern.
    result = _STUB_RE_START.sub('', result)
    result = _STUB_RE.sub('', result)

    return result, count[0]
