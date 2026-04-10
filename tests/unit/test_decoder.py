import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

import pytest
from xor_obfuscator import RunConfig
from xor_obfuscator.injector import build_stub, inject_stub, apply_encodings
from xor_obfuscator.scanner import scan_file
from xor_obfuscator.decoder import decode_content, _parse_key


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _encode(content: str, language: str, passkey: str = 'testkey',
            min_len: int = 4, max_len: int = 200) -> str:
    config = RunConfig(target_path='/tmp/x', min_length=min_len,
                       max_length=max_len, passkey=passkey)
    matches = scan_file(content, language, config)
    modified, _ = apply_encodings(content, matches, passkey)
    stub = build_stub(language, passkey)
    return inject_stub(modified, stub, language)


# ---------------------------------------------------------------------------
# _parse_key
# ---------------------------------------------------------------------------

def test_parse_key_js():
    content = 'var key = [0x74, 0x65, 0x73, 0x74];'
    assert _parse_key(content) == b'test'


def test_parse_key_swift():
    content = 'let key: [UInt8] = [0x61, 0x62, 0x63]'
    assert _parse_key(content) == b'abc'


def test_parse_key_missing():
    assert _parse_key('no key here') is None


# ---------------------------------------------------------------------------
# decode_content — JS
# ---------------------------------------------------------------------------

def test_js_round_trip_no_use_strict():
    original = 'const msg = "Hello, World!";\n'
    encoded = _encode(original, 'js')
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 1


def test_js_round_trip_with_use_strict():
    original = '"use strict";\n\nconst greeting = "Hello, World!";\n'
    encoded = _encode(original, 'js')
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 1


def test_js_multiple_strings():
    original = 'var a = "Hello, World!";\nvar b = "Goodbye, World!";\n'
    encoded = _encode(original, 'js')
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 2


def test_js_short_strings_untouched():
    # Strings below min_length are not encoded, so they round-trip verbatim
    original = 'const x = "Hi";\nconst y = "Hello, World!";\n'
    encoded = _encode(original, 'js', min_len=10)
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 1  # only "Hello, World!" was encoded


# ---------------------------------------------------------------------------
# decode_content — Swift
# ---------------------------------------------------------------------------

def test_swift_round_trip_no_imports():
    original = 'let msg = "Hello, Swift!"\n'
    encoded = _encode(original, 'swift')
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 1


def test_swift_round_trip_with_imports():
    original = 'import Foundation\nimport UIKit\n\nlet msg = "Hello, Swift!"\n'
    encoded = _encode(original, 'swift')
    restored, count = decode_content(encoded)
    assert restored == original
    assert count == 1


# ---------------------------------------------------------------------------
# Error cases
# ---------------------------------------------------------------------------

def test_decode_not_encoded_raises():
    with pytest.raises(ValueError, match="not.*XOR-encoded"):
        decode_content('const x = "hello";')


def test_decode_missing_key_raises():
    # File has the marker but the key line has been tampered with
    content = '// @@XOR_ENCODED@@\nvar key = [];\nfunction _xorDecode() {}\n'
    with pytest.raises(ValueError):
        decode_content(content)
