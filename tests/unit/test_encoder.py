import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from xor_obfuscator.encoder import xor_encode


def test_basic_encode():
    result = xor_encode("Hello", "abc")
    assert isinstance(result, str)
    assert len(result) == len("Hello".encode('utf-8')) * 2


def test_hex_lowercase():
    result = xor_encode("A", "z")
    assert result == result.lower()
    assert all(c in '0123456789abcdef' for c in result)


def test_passkey_cycles():
    # XOR with single-char key is deterministic and reversible
    result = xor_encode("AA", "a")
    # 'A' = 0x41, 'a' = 0x61, XOR = 0x20
    assert result == "2020"


def test_non_ascii():
    result = xor_encode("café", "key")
    assert isinstance(result, str)
    assert len(result) % 2 == 0


def test_empty_string_encodes():
    result = xor_encode("", "key")
    assert result == ""


def test_roundtrip_length():
    plaintext = "Hello, World!"
    passkey = "mysecret"
    result = xor_encode(plaintext, passkey)
    # Each UTF-8 byte → 2 hex chars
    assert len(result) == len(plaintext.encode('utf-8')) * 2
