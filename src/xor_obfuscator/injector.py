import re
from typing import List, Tuple

from xor_obfuscator import EncodedString, StringMatch
from xor_obfuscator import encoder as _encoder

ENCODED_MARKER = '@@XOR_ENCODED@@'

_JS_STUB = """\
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
"""

_SWIFT_STUB = """\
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
"""


def is_already_encoded(content: str) -> bool:
    return ENCODED_MARKER in content


def _passkey_to_bytes_literal(passkey: str) -> str:
    return ', '.join(f'0x{ord(c):02x}' for c in passkey)


def build_stub(language: str, passkey: str = '') -> str:
    if language == 'js':
        stub = _JS_STUB
    elif language == 'swift':
        stub = _SWIFT_STUB
    else:
        raise ValueError(f"Unsupported language: {language}")
    if passkey:
        stub = stub.replace('/* KEY_BYTES */', _passkey_to_bytes_literal(passkey))
    return stub


def inject_stub(content: str, stub: str, language: str) -> str:
    if language == 'js':
        # Inject after "use strict"; if present
        m = re.search(r'"use strict"\s*;', content)
        if m:
            insert_at = m.end()
            # Move past trailing newline if present
            if insert_at < len(content) and content[insert_at] == '\n':
                insert_at += 1
            return content[:insert_at] + '\n' + stub + content[insert_at:]
        else:
            return stub + '\n' + content
    elif language == 'swift':
        # Inject after the last import statement
        matches = list(re.finditer(r'^import\s+\S+.*$', content, re.MULTILINE))
        if matches:
            last = matches[-1]
            insert_at = last.end()
            if insert_at < len(content) and content[insert_at] == '\n':
                insert_at += 1
            return content[:insert_at] + '\n' + stub + content[insert_at:]
        else:
            return stub + '\n' + content
    raise ValueError(f"Unsupported language: {language}")


def apply_encodings(
    content: str,
    matches: List[StringMatch],
    passkey: str,
) -> Tuple[str, List[EncodedString]]:
    encoded_strings = []
    # Process in reverse order to preserve offsets
    for match in sorted(matches, key=lambda m: m.start_pos, reverse=True):
        hex_value = _encoder.xor_encode(match.raw_value, passkey)
        decode_call = f'_xorDecode("{hex_value}")'
        encoded_strings.append(EncodedString(
            source=match,
            hex_value=hex_value,
            decode_call=decode_call,
        ))
        content = content[:match.start_pos] + decode_call + content[match.end_pos:]
    return content, encoded_strings
