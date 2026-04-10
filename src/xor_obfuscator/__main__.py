import os
import sys

from xor_obfuscator import FileStatus, FileTarget, RunSummary
from xor_obfuscator import cli, decoder as decoder_mod, injector, scanner, summary as summary_mod


def _resolve_output_path(source_path: str, config) -> str:
    """Return the path to write output to for a given source file."""
    if not config.output_path:
        return source_path
    if os.path.isfile(config.target_path):
        # Single-file mode: output_path is the exact destination file
        return config.output_path
    # Directory mode: output_path is the destination directory
    rel = os.path.relpath(source_path, config.target_path)
    dest = os.path.join(config.output_path, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    return dest


def _process_file(target: FileTarget, config) -> int:
    """Process a single file target. Returns count of strings encoded."""
    try:
        with open(target.path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        target.status = FileStatus.ERROR
        target.error_message = str(e)
        print(f"ERROR: Could not read {target.path}: {e}", file=sys.stderr)
        return 0

    if injector.is_already_encoded(content):
        target.status = FileStatus.SKIPPED_ALREADY_ENCODED
        print(f"Skipping already-encoded file: {target.path}")
        return 0

    matches = scanner.scan_file(content, target.language, config)
    if not matches:
        target.status = FileStatus.SKIPPED_NO_QUALIFYING_STRINGS
        return 0

    modified_content, encoded_strings = injector.apply_encodings(content, matches, config.passkey)
    stub = injector.build_stub(target.language, config.passkey)
    modified_content = injector.inject_stub(modified_content, stub, target.language)

    dest_path = _resolve_output_path(target.path, config)
    try:
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write(modified_content)
    except Exception as e:
        target.status = FileStatus.ERROR
        target.error_message = str(e)
        print(f"ERROR: Could not write {dest_path}: {e}", file=sys.stderr)
        return 0

    if dest_path != target.path:
        print(f"Written to: {dest_path}")
    target.status = FileStatus.MODIFIED
    return len(encoded_strings)


def _decode_file(target: FileTarget, config) -> int:
    """Decode a single XOR-encoded file. Returns count of strings decoded."""
    try:
        with open(target.path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        target.status = FileStatus.ERROR
        target.error_message = str(e)
        print(f"ERROR: Could not read {target.path}: {e}", file=sys.stderr)
        return 0

    if not injector.is_already_encoded(content):
        target.status = FileStatus.SKIPPED_NO_QUALIFYING_STRINGS
        print(f"Skipping non-encoded file: {target.path}")
        return 0

    try:
        decoded_content, count = decoder_mod.decode_content(content)
    except ValueError as e:
        target.status = FileStatus.ERROR
        target.error_message = str(e)
        print(f"ERROR: {target.path}: {e}", file=sys.stderr)
        return 0

    dest_path = _resolve_output_path(target.path, config)
    try:
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write(decoded_content)
    except Exception as e:
        target.status = FileStatus.ERROR
        target.error_message = str(e)
        print(f"ERROR: Could not write {dest_path}: {e}", file=sys.stderr)
        return 0

    if dest_path != target.path:
        print(f"Written to: {dest_path}")
    target.status = FileStatus.MODIFIED
    return count


def _tally(target: FileTarget, count: int, run_summary: RunSummary) -> None:
    if target.status == FileStatus.MODIFIED:
        run_summary.files_modified += 1
        run_summary.strings_encoded += count
    elif target.status == FileStatus.SKIPPED_ALREADY_ENCODED:
        run_summary.files_skipped_encoded += 1
    elif target.status == FileStatus.SKIPPED_NO_QUALIFYING_STRINGS:
        run_summary.files_skipped_no_match += 1
    elif target.status == FileStatus.ERROR:
        run_summary.files_errored += 1


def main():
    config = cli.collect_config()
    run_summary = RunSummary()
    process_fn = _decode_file if config.mode == 'decode' else _process_file

    if os.path.isfile(config.target_path):
        ext = os.path.splitext(config.target_path)[1].lower()
        language = 'js' if ext == '.js' else 'swift'
        target = FileTarget(path=config.target_path, language=language)
        run_summary.files_scanned = 1
        count = process_fn(target, config)
        _tally(target, count, run_summary)

    else:
        targets, skipped_types = scanner.collect_targets(config.target_path)
        run_summary.skipped_file_types = skipped_types
        run_summary.files_scanned = len(targets)
        for target in targets:
            count = process_fn(target, config)
            _tally(target, count, run_summary)

    summary_mod.print_summary(run_summary, config.mode)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
