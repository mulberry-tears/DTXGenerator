from __future__ import annotations

from pathlib import Path


READ_ENCODINGS = ("utf-8-sig", "utf-16", "utf-16-le", "utf-16-be")


def read_text_with_fallback(path: Path) -> str:
    last_error: UnicodeDecodeError | None = None
    for encoding in READ_ENCODINGS:
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
    if last_error is not None:
        raise UnicodeDecodeError(
            last_error.encoding,
            last_error.object,
            last_error.start,
            last_error.end,
            f"Cannot decode file {path}: {last_error.reason}",
        ) from last_error
    raise ValueError(f"Cannot decode file {path}: no usable encoding")
