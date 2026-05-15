from __future__ import annotations

from pathlib import Path

from io_utils import read_text_with_fallback


HEADER_FIELDS_TO_REMOVE = {"TITLE", "BPM", "DLEVEL"}


def _line_directive_name(line: str) -> str | None:
    stripped = line.strip()
    if not stripped.startswith("#"):
        return None
    if ":" not in stripped:
        return None
    directive = stripped[1:].split(":", 1)[0].strip().upper()
    return directive if directive else None


def _is_chart_body_directive(directive: str) -> bool:
    return len(directive) >= 5 and directive[:3].isdigit()


def strip_opening_header_fields(content: str) -> str:
    lines = content.splitlines(keepends=True)
    body_start_index = 0

    for idx, line in enumerate(lines):
        directive = _line_directive_name(line)
        if directive is None:
            continue
        if _is_chart_body_directive(directive):
            body_start_index = idx
            break
    else:
        body_start_index = len(lines)

    header_region = lines[:body_start_index]
    body_region = lines[body_start_index:]

    cleaned_header = []
    for line in header_region:
        directive = _line_directive_name(line)
        if directive in HEADER_FIELDS_TO_REMOVE:
            continue
        cleaned_header.append(line)

    return "".join(cleaned_header + body_region)


def render_dtx_with_new_header(source_dtx_path: Path, rendered_header: str) -> str:
    if not source_dtx_path.exists():
        raise FileNotFoundError(f"DTX file not found: {source_dtx_path}")

    original = read_text_with_fallback(source_dtx_path)
    without_old_fields = strip_opening_header_fields(original)
    normalized_header = rendered_header.rstrip("\n") + "\n\n"
    return normalized_header + without_old_fields.lstrip("\n")
