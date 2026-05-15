from __future__ import annotations

from pathlib import Path
from string import Formatter

from io_utils import read_text_with_fallback


class TemplateRenderer:
    def __init__(self) -> None:
        self._formatter = Formatter()

    def render_file(self, template_path: Path, variables: dict[str, object]) -> str:
        if not template_path.exists():
            raise FileNotFoundError(f"Template file not found: {template_path}")
        template = read_text_with_fallback(template_path)
        return self.render_text(template, template_path, variables)

    def render_text(self, template: str, template_path: Path, variables: dict[str, object]) -> str:
        required_fields = {
            field_name
            for _, field_name, _, _ in self._formatter.parse(template)
            if field_name is not None and field_name != ""
        }
        missing = sorted(field for field in required_fields if field not in variables)
        if missing:
            raise ValueError(
                f"Missing template variable(s) {missing} for template {template_path}"
            )
        try:
            return self._formatter.vformat(template, (), variables)
        except Exception as exc:
            raise ValueError(f"Failed to render template {template_path}: {exc}") from exc
