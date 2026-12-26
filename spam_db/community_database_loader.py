"""Read full YACB community database slices."""

import struct
from io import BufferedReader
from pathlib import Path

# Full number, positive, negative, neutral, unknown and category.
RECORD = struct.Struct("<q5B")
END_MARKERS = {b"YABF": b"YABEND", b"MTZF": b"MTZEND"}


def get_database_info(file_path: Path) -> tuple[int, int]:
    """Return the database version and total number of records."""
    _, version_text, count_text = file_path.read_text(encoding="ascii").splitlines()
    version, count = int(version_text), int(count_text)
    if version <= 0 or count <= 0:
        raise ValueError(f"{file_path.name}: invalid version or record count")
    return version, count


def read_int(f: BufferedReader) -> int:
    """Read one signed little-endian 32-bit integer."""
    data = f.read(4)
    if len(data) != 4:
        raise ValueError(f"{f.name}: truncated integer")
    return struct.unpack("<i", data)[0]


def load_from_file(file_path: Path, expected_version: int) -> list[tuple]:
    """Read one complete slice, skipping the same unused fields as YACB."""
    with file_path.open("rb") as f:
        header = f.read(4)
        if header == b"MTZD":
            raise ValueError(f"{file_path.name}: incremental updates are unsupported")
        if header not in END_MARKERS:
            raise ValueError(f"{file_path.name}: invalid header {header!r}")

        f.read(1)  # Unused flag
        version = read_int(f)
        if version != expected_version:
            raise ValueError(
                f"{file_path.name}: expected version {expected_version}, got {version}",
            )

        f.read(6)  # Unused two-byte string and four-byte integer
        count = read_int(f)
        if count < 0:
            raise ValueError(f"{file_path.name}: negative record count")

        try:
            records = [RECORD.unpack(f.read(RECORD.size)) for _ in range(count)]
        except struct.error as exc:
            raise ValueError(f"{file_path.name}: truncated record") from exc

        if f.read(2) != b"CP":
            raise ValueError(f"{file_path.name}: missing CP checkpoint")
        if read_int(f) != 0:
            raise ValueError(f"{file_path.name}: unexpected deletion records")
        if f.read(6) != END_MARKERS[header] or f.read(1):
            raise ValueError(f"{file_path.name}: invalid end marker or trailing data")

    return records
