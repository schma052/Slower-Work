from xor_obfuscator import RunSummary

_LABEL_WIDTH = 22
_COUNT_WIDTH = 4


def _line(label: str, count: int) -> str:
    return f"{label:<{_LABEL_WIDTH}}{count:>{_COUNT_WIDTH}}"


def print_summary(summary: RunSummary, mode: str = 'encode') -> None:
    print("=== Run Complete ===")
    print(_line("Files scanned:", summary.files_scanned))
    if mode == 'decode':
        print(_line("Files decoded:", summary.files_modified))
        print(_line("Files not encoded:", summary.files_skipped_no_match))
        print(_line("Files errored:", summary.files_errored))
        print(_line("Strings decoded:", summary.strings_encoded))
    else:
        print(_line("Files modified:", summary.files_modified))
        print(_line("Files already encoded:", summary.files_skipped_encoded))
        print(_line("Files with no matches:", summary.files_skipped_no_match))
        print(_line("Files errored:", summary.files_errored))
        print(_line("Strings encoded:", summary.strings_encoded))

    if summary.skipped_file_types:
        types_str = ", ".join(sorted(summary.skipped_file_types))
        print(f"\nSkipped file types: {types_str}")
