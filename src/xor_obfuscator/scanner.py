import os
import re
from typing import List, Tuple

from xor_obfuscator import FileTarget, RunConfig, StringMatch

_JS_STRING_RE = re.compile(r"""(['"])(?:[^\\]|\\.)*?\1""")
_SWIFT_STRING_RE = re.compile(r'"(?:[^"\\]|\\.)*"')

_JS_REQUIRE_RE = re.compile(r"""\brequire\s*\(\s*(['"])(?:[^\\]|\\.)*?\1\s*\)""")
_JS_IMPORT_RE = re.compile(r"""\bfrom\s+(['"])(?:[^\\]|\\.)*?\1""")
_JS_IMPORT_STMT_RE = re.compile(r"""^import\s+(['"])(?:[^\\]|\\.)*?\1""", re.MULTILINE)
# JS directive: a line where the only content is a quoted string + semicolon
_JS_DIRECTIVE_RE = re.compile(r"""^\s*(['"])(?:[^\\]|\\.)*?\1\s*;\s*$""", re.MULTILINE)


def scan_file(content: str, language: str, config: RunConfig) -> List[StringMatch]:
    if language == "js":
        return _scan_js(content, config)
    elif language == "swift":
        return _scan_swift(content, config)
    return []


def _scan_js(content: str, config: RunConfig) -> List[StringMatch]:
    # Collect positions of strings inside require() and from "..." imports to exclude
    excluded_spans = set()
    for m in _JS_REQUIRE_RE.finditer(content):
        excluded_spans.add(m.start())
    for m in _JS_IMPORT_RE.finditer(content):
        excluded_spans.add(m.start())
    for m in _JS_IMPORT_STMT_RE.finditer(content):
        excluded_spans.add(m.start())

    results = []
    for m in _JS_STRING_RE.finditer(content):
        # Check if this match overlaps any excluded span
        skip = False
        for excl_start in excluded_spans:
            if excl_start <= m.start() <= excl_start + 200:
                # rough overlap check — see if match is inside an excluded region
                pass
        # Better: re-check by finding if the match start is inside any require/import match
        skip = _is_in_excluded_js(content, m.start(), m.end())
        if skip:
            continue

        raw = m.group(0)[1:-1]  # strip surrounding quotes
        quote_char = m.group(1)
        length = len(raw)
        if config.min_length <= length <= config.max_length:
            results.append(StringMatch(
                raw_value=raw,
                quote_char=quote_char,
                start_pos=m.start(),
                end_pos=m.end(),
                length=length,
            ))
    return results


def _is_in_excluded_js(content: str, start: int, end: int) -> bool:
    # Check require(...)
    for m in _JS_REQUIRE_RE.finditer(content):
        if m.start() <= start and end <= m.end():
            return True
    # Check from "..."
    for m in _JS_IMPORT_RE.finditer(content):
        if m.start() <= start and end <= m.end():
            return True
    # Check import "..." (bare import)
    for m in _JS_IMPORT_STMT_RE.finditer(content):
        if m.start() <= start and end <= m.end():
            return True
    # Check JS directive (e.g. "use strict";)
    for m in _JS_DIRECTIVE_RE.finditer(content):
        if m.start() <= start and end <= m.end():
            return True
    return False


def _scan_swift(content: str, config: RunConfig) -> List[StringMatch]:
    results = []
    for m in _SWIFT_STRING_RE.finditer(content):
        raw = m.group(0)[1:-1]  # strip surrounding quotes
        # Skip interpolated strings
        if r'\(' in raw:
            continue
        length = len(raw)
        if config.min_length <= length <= config.max_length:
            results.append(StringMatch(
                raw_value=raw,
                quote_char='"',
                start_pos=m.start(),
                end_pos=m.end(),
                length=length,
            ))
    return results


def collect_targets(path: str) -> Tuple[List[FileTarget], List[str]]:
    targets = []
    skipped_extensions = []
    seen_exts = set()

    for dirpath, _dirnames, filenames in os.walk(path):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            ext = os.path.splitext(filename)[1].lower()
            if ext == '.js':
                targets.append(FileTarget(path=filepath, language='js'))
            elif ext == '.swift':
                targets.append(FileTarget(path=filepath, language='swift'))
            else:
                if ext and ext not in seen_exts:
                    skipped_extensions.append(ext)
                    seen_exts.add(ext)

    return targets, skipped_extensions
