import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from xor_obfuscator import RunConfig
from xor_obfuscator.scanner import scan_file


def _config(min_len=4, max_len=100):
    return RunConfig(target_path='/tmp/x', min_length=min_len, max_length=max_len, passkey='key')


def test_js_finds_double_quoted():
    matches = scan_file('const x = "Hello, World!";', 'js', _config())
    assert len(matches) == 1
    assert matches[0].raw_value == "Hello, World!"


def test_js_finds_single_quoted():
    matches = scan_file("const x = 'Hello, World!';", 'js', _config())
    assert len(matches) == 1
    assert matches[0].raw_value == "Hello, World!"


def test_js_min_length_filter():
    matches = scan_file('const x = "Hi";', 'js', _config(min_len=4, max_len=100))
    assert len(matches) == 0  # "Hi" is length 2


def test_js_max_length_filter():
    matches = scan_file('const x = "Hello, World!";', 'js', _config(min_len=4, max_len=5))
    assert len(matches) == 0  # "Hello, World!" is length 13


def test_js_excludes_require():
    matches = scan_file("const fs = require('fs-extra-long-name');", 'js', _config())
    assert len(matches) == 0


def test_js_excludes_import_from():
    matches = scan_file('import foo from "some-long-module-name";', 'js', _config())
    assert len(matches) == 0


def test_js_excludes_directive():
    matches = scan_file('"use strict";\nconst x = "short";', 'js', _config())
    # "use strict" = 10 chars, "short" = 5 chars (within range but len 5 >= 4)
    assert all(m.raw_value != 'use strict' for m in matches)


def test_swift_finds_string():
    matches = scan_file('let x = "Hello, World!"', 'swift', _config())
    assert len(matches) == 1
    assert matches[0].raw_value == "Hello, World!"


def test_swift_excludes_interpolation():
    matches = scan_file('let x = "Hello \\(name) how are you"', 'swift', _config())
    assert len(matches) == 0


def test_swift_length_filter():
    matches = scan_file('let x = "Hi"', 'swift', _config(min_len=4, max_len=100))
    assert len(matches) == 0
