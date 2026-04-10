import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from xor_obfuscator import RunConfig, StringMatch
from xor_obfuscator.injector import (
    is_already_encoded, build_stub, inject_stub, apply_encodings, ENCODED_MARKER
)


def _make_match(raw, start, end):
    return StringMatch(raw_value=raw, quote_char='"', start_pos=start, end_pos=end, length=len(raw))


def test_is_already_encoded_true():
    assert is_already_encoded(f"// {ENCODED_MARKER}\nsome code") is True


def test_is_already_encoded_false():
    assert is_already_encoded("const x = 'hello';") is False


def test_build_stub_js_contains_marker():
    stub = build_stub('js')
    assert ENCODED_MARKER in stub
    assert 'function _xorDecode' in stub
    assert 'KEY_BYTES' in stub


def test_build_stub_swift_contains_marker():
    stub = build_stub('swift')
    assert ENCODED_MARKER in stub
    assert 'func _xorDecode' in stub
    assert 'KEY_BYTES' in stub


def test_inject_stub_js_after_use_strict():
    content = '"use strict";\n\nconst x = 1;\n'
    stub = build_stub('js')
    result = inject_stub(content, stub, 'js')
    strict_pos = result.index('"use strict"')
    stub_pos = result.index(ENCODED_MARKER)
    assert strict_pos < stub_pos


def test_inject_stub_js_at_top_if_no_use_strict():
    content = 'const x = 1;\n'
    stub = build_stub('js')
    result = inject_stub(content, stub, 'js')
    assert result.startswith('//')


def test_inject_stub_swift_after_imports():
    content = 'import Foundation\nimport UIKit\n\nlet x = 1\n'
    stub = build_stub('swift')
    result = inject_stub(content, stub, 'swift')
    import_pos = result.rindex('import UIKit')
    stub_pos = result.index(ENCODED_MARKER)
    assert import_pos < stub_pos


def test_apply_encodings_reverse_order():
    content = '"Hello, World!" and "Goodbye, World!"'
    config = RunConfig(target_path='/tmp/x', min_length=4, max_length=100, passkey='key')
    from xor_obfuscator.scanner import scan_file
    matches = scan_file(content, 'js', config)
    assert len(matches) == 2
    modified, encoded = apply_encodings(content, matches, 'key')
    assert '_xorDecode(' in modified
    assert '"Hello, World!"' not in modified
    assert '"Goodbye, World!"' not in modified


def test_double_inject_guard():
    content = '"use strict";\nconst x = "Hello, World!";\n'
    config = RunConfig(target_path='/tmp/x', min_length=4, max_length=100, passkey='key')
    from xor_obfuscator.scanner import scan_file
    matches = scan_file(content, 'js', config)
    modified, _ = apply_encodings(content, matches, 'key')
    stub = build_stub('js')
    once = inject_stub(modified, stub, 'js')
    assert once.count(ENCODED_MARKER) == 1
    # A second inject_stub call would add another marker — guard is in __main__.py, not injector
    assert is_already_encoded(once) is True
