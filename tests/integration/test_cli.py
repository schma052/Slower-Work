import sys
import os
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from xor_obfuscator import RunConfig, RunSummary, FileStatus, FileTarget
from xor_obfuscator import scanner, injector, summary as summary_mod


def _run_pipeline(content: str, language: str, passkey: str = 'testkey',
                  min_len: int = 4, max_len: int = 200):
    """Run the full processing pipeline on content, return (final_content, target)."""
    with tempfile.NamedTemporaryFile(
        mode='w', suffix=f'.{language}', delete=False, encoding='utf-8'
    ) as f:
        f.write(content)
        path = f.name

    try:
        config = RunConfig(target_path=path, min_length=min_len, max_length=max_len, passkey=passkey)
        target = FileTarget(path=path, language=language)

        with open(path, 'r', encoding='utf-8') as f:
            file_content = f.read()

        if injector.is_already_encoded(file_content):
            target.status = FileStatus.SKIPPED_ALREADY_ENCODED
            return file_content, target

        matches = scanner.scan_file(file_content, language, config)
        if not matches:
            target.status = FileStatus.SKIPPED_NO_QUALIFYING_STRINGS
            return file_content, target

        modified, encoded = injector.apply_encodings(file_content, matches, config.passkey)
        stub = injector.build_stub(language)
        modified = injector.inject_stub(modified, stub, language)

        with open(path, 'w', encoding='utf-8') as f:
            f.write(modified)

        target.status = FileStatus.MODIFIED

        with open(path, 'r', encoding='utf-8') as f:
            final = f.read()

        return final, target
    finally:
        os.unlink(path)


def test_js_single_file_end_to_end():
    content = '"use strict";\n\nconst greeting = "Hello, World!";\nconst short = "Hi";\n'
    final, target = _run_pipeline(content, 'js')
    assert target.status == FileStatus.MODIFIED
    assert '"use strict"' in final
    assert '"Hello, World!"' not in final
    assert '_xorDecode(' in final
    assert '"Hi"' in final  # too short (< 4? no, 2 < 4 min)
    assert injector.is_already_encoded(final)


def test_js_idempotency():
    content = '"use strict";\n\nconst greeting = "Hello, World!";\n'
    final, target = _run_pipeline(content, 'js')
    assert target.status == FileStatus.MODIFIED

    # Second run should skip
    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.js', delete=False, encoding='utf-8'
    ) as f:
        f.write(final)
        path2 = f.name

    try:
        config2 = RunConfig(target_path=path2, min_length=4, max_length=200, passkey='testkey')
        with open(path2, 'r') as f:
            c = f.read()
        assert injector.is_already_encoded(c)
    finally:
        os.unlink(path2)


def test_js_no_qualifying_strings():
    content = 'const x = "Hi";\nconst y = 1;\n'
    final, target = _run_pipeline(content, 'js', min_len=10)
    assert target.status == FileStatus.SKIPPED_NO_QUALIFYING_STRINGS


def test_swift_end_to_end():
    content = 'import Foundation\n\nlet msg = "Hello, World!"\nlet s = "Hi"\n'
    final, target = _run_pipeline(content, 'swift')
    assert target.status == FileStatus.MODIFIED
    assert 'import Foundation' in final
    assert '"Hello, World!"' not in final
    assert '_xorDecode(' in final
    assert injector.is_already_encoded(final)


def test_folder_traversal():
    with tempfile.TemporaryDirectory() as tmpdir:
        js_path = os.path.join(tmpdir, 'app.js')
        md_path = os.path.join(tmpdir, 'readme.md')
        subdir = os.path.join(tmpdir, 'sub')
        os.makedirs(subdir)
        swift_path = os.path.join(subdir, 'main.swift')

        with open(js_path, 'w') as f:
            f.write('const x = "Hello, World!";\n')
        with open(md_path, 'w') as f:
            f.write('# Readme\n')
        with open(swift_path, 'w') as f:
            f.write('let msg = "Hello, Swift World!"\n')

        targets, skipped_exts = scanner.collect_targets(tmpdir)
        assert len(targets) == 2
        assert '.md' in skipped_exts

        config = RunConfig(target_path=tmpdir, min_length=4, max_length=200, passkey='key')
        for t in targets:
            with open(t.path, 'r') as f:
                c = f.read()
            if not injector.is_already_encoded(c):
                matches = scanner.scan_file(c, t.language, config)
                if matches:
                    modified, _ = injector.apply_encodings(c, matches, config.passkey)
                    stub = injector.build_stub(t.language)
                    modified = injector.inject_stub(modified, stub, t.language)
                    with open(t.path, 'w') as f:
                        f.write(modified)
                    t.status = FileStatus.MODIFIED

        for t in targets:
            with open(t.path, 'r') as f:
                c = f.read()
            assert injector.is_already_encoded(c), f"File not encoded: {t.path}"
