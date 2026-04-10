from dataclasses import dataclass, field
from enum import Enum
from typing import List


class FileStatus(Enum):
    PENDING = "pending"
    SKIPPED_ALREADY_ENCODED = "skipped_already_encoded"
    SKIPPED_NO_QUALIFYING_STRINGS = "skipped_no_qualifying_strings"
    MODIFIED = "modified"
    ERROR = "error"


@dataclass
class RunConfig:
    target_path: str
    min_length: int
    max_length: int
    passkey: str
    output_path: str = ""  # empty = overwrite in place
    mode: str = "encode"  # "encode" or "decode"


@dataclass
class FileTarget:
    path: str
    language: str  # "js" or "swift"
    content: str = ""
    status: FileStatus = FileStatus.PENDING
    error_message: str = ""


@dataclass
class StringMatch:
    raw_value: str
    quote_char: str
    start_pos: int
    end_pos: int
    length: int


@dataclass
class EncodedString:
    source: StringMatch
    hex_value: str
    decode_call: str


@dataclass
class DecodeStub:
    language: str
    marker: str
    comment_block: str
    function_body: str
    injection_offset: int


@dataclass
class RunSummary:
    files_scanned: int = 0
    files_modified: int = 0
    files_skipped_encoded: int = 0
    files_skipped_no_match: int = 0
    files_errored: int = 0
    strings_encoded: int = 0
    skipped_file_types: List[str] = field(default_factory=list)
