import getpass
import os
import sys

from xor_obfuscator import RunConfig


def collect_config() -> RunConfig:
    mode = _prompt_mode()
    target_path = _prompt_path()
    output_path = _prompt_output_path(target_path)
    if mode == 'decode':
        return RunConfig(
            target_path=target_path,
            min_length=0,
            max_length=0,
            passkey='',
            output_path=output_path,
            mode=mode,
        )
    min_length = _prompt_min_length()
    max_length = _prompt_max_length(min_length)
    passkey = _prompt_passkey()
    return RunConfig(
        target_path=target_path,
        min_length=min_length,
        max_length=max_length,
        passkey=passkey,
        output_path=output_path,
        mode=mode,
    )


def _prompt_mode() -> str:
    raw = input("Mode: [E]ncode / [D]ecode (default: E): ").strip().lower()
    if raw in ('d', 'decode'):
        return 'decode'
    return 'encode'


def _prompt_path() -> str:
    while True:
        raw = input("Target path (file or directory): ").strip()
        if not raw:
            print("Error: Path cannot be empty.", file=sys.stderr)
            continue
        if not os.path.exists(raw):
            print(f"Error: Path does not exist: {raw}", file=sys.stderr)
            continue
        if os.path.isfile(raw):
            ext = os.path.splitext(raw)[1].lower()
            if ext not in ('.js', '.swift'):
                print(
                    f"Error: Single file must have .js or .swift extension, got: {ext}",
                    file=sys.stderr,
                )
                continue
        return raw


def _prompt_min_length() -> int:
    while True:
        raw = input("Minimum string length (inclusive): ").strip()
        try:
            value = int(raw)
        except ValueError:
            print("Error: Must be a positive integer.", file=sys.stderr)
            continue
        if value < 1:
            print("Error: Minimum length must be at least 1.", file=sys.stderr)
            continue
        return value


def _prompt_max_length(min_length: int) -> int:
    while True:
        raw = input("Maximum string length (inclusive): ").strip()
        try:
            value = int(raw)
        except ValueError:
            print("Error: Must be a positive integer.", file=sys.stderr)
            continue
        if value < min_length:
            print(
                f"Error: Maximum length must be >= minimum length ({min_length}).",
                file=sys.stderr,
            )
            continue
        return value


def _prompt_output_path(target_path: str) -> str:
    is_file = os.path.isfile(target_path)
    kind = "file" if is_file else "directory"
    raw = input(f"Output {kind} (leave blank to overwrite original): ").strip()
    if not raw:
        return ""
    if is_file:
        ext = os.path.splitext(raw)[1].lower()
        if ext not in ('.js', '.swift'):
            print(
                f"Warning: output file does not have a .js or .swift extension.",
                file=sys.stderr,
            )
    else:
        if os.path.exists(raw) and not os.path.isdir(raw):
            print(
                f"Error: Output path exists and is not a directory: {raw}",
                file=sys.stderr,
            )
            return _prompt_output_path(target_path)
    return os.path.abspath(raw)


def _prompt_passkey() -> str:
    while True:
        try:
            value = getpass.getpass("Passkey: ")
        except Exception:
            value = input("Passkey: ")
        if not value:
            print("Error: Passkey cannot be empty.", file=sys.stderr)
            continue
        return value
