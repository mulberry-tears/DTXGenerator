from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

from config_loader import AppConfig
from dtx_processor import render_dtx_with_new_header
from template_renderer import TemplateRenderer

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Paths:
    project_root: Path
    config_dir: Path
    assets_dir: Path
    dtx_dir: Path


def resolve_paths(project_root: Path) -> Paths:
    config_dir = project_root / "config"
    assets_dir = project_root / "assets"
    dtx_dir = project_root / "dtx"

    for path in (config_dir, assets_dir, dtx_dir):
        if not path.exists():
            raise FileNotFoundError(f"Required path not found: {path}")

    return Paths(project_root=project_root, config_dir=config_dir, assets_dir=assets_dir, dtx_dir=dtx_dir)


def generate_bpm_values(original: int, target_min: int, step: int) -> list[int]:
    values: list[int] = []
    current = original
    while current >= target_min:
        values.append(current)
        current -= step
    return values


def calculate_dlevel(current_bpm: int, min_bpm: int, max_bpm: int, min_dlevel: int, max_dlevel: int) -> int:
    if max_bpm == min_bpm:
        return max_dlevel
    ratio = (current_bpm - min_bpm) / (max_bpm - min_bpm)
    dlevel = min_dlevel + ratio * (max_dlevel - min_dlevel)
    return int(dlevel)


def _copy_assets_to_song_folder(assets_dir: Path, destination_song_dir: Path) -> None:
    for source in sorted(assets_dir.rglob("*"), key=lambda p: p.as_posix()):
        if source.is_dir():
            continue
        relative = source.relative_to(assets_dir)
        target = destination_song_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def _iter_song_directories(dtx_root: Path) -> list[Path]:
    candidates: set[Path] = set()
    for dtx_file in sorted(dtx_root.rglob("*.dtx"), key=lambda p: p.as_posix()):
        candidates.add(dtx_file.parent)
    return sorted(candidates, key=lambda p: p.as_posix())


def generate_variants(project_root: Path, config: AppConfig) -> None:
    paths = resolve_paths(project_root)
    renderer = TemplateRenderer()

    output_root = (project_root / config.output.root_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    song_root_output_dir = output_root / config.song.title
    song_root_output_dir.mkdir(parents=True, exist_ok=True)

    bpm_values = generate_bpm_values(config.bpm.original, config.bpm.target_min, config.bpm.step)
    song_dirs = _iter_song_directories(paths.dtx_dir)

    header_template_path = paths.config_dir / "header.dtx"
    set_def_template_path = paths.config_dir / "set.def"
    box_def_template_path = paths.config_dir / "box.def"

    song_root_box_def = renderer.render_file(
        box_def_template_path,
        {"box_def_title": config.song.title},
    )
    (song_root_output_dir / "box.def").write_text(song_root_box_def, encoding="utf-16", newline="\n")

    for bpm in bpm_values:
        dlevel = calculate_dlevel(
            current_bpm=bpm,
            min_bpm=config.bpm.target_min,
            max_bpm=config.bpm.original,
            min_dlevel=config.dlevel.minimum,
            max_dlevel=config.dlevel.original,
        )
        bpm_folder_name = f"BPM {bpm}"
        bpm_output_dir = song_root_output_dir / bpm_folder_name
        bpm_output_dir.mkdir(parents=True, exist_ok=True)

        root_box_def = renderer.render_file(
            box_def_template_path,
            {"box_def_title": bpm_folder_name},
        )
        (bpm_output_dir / "box.def").write_text(root_box_def, encoding="utf-16", newline="\n")

        LOGGER.info("Generating %s (DLEVEL=%s)", bpm_folder_name, dlevel)

        for source_song_dir in song_dirs:
            relative_song_dir = source_song_dir.relative_to(paths.dtx_dir)
            target_song_dir = bpm_output_dir / relative_song_dir
            target_song_dir.mkdir(parents=True, exist_ok=True)
            legacy_song_box_def = target_song_dir / "box.def"
            if legacy_song_box_def.exists():
                legacy_song_box_def.unlink()

            _copy_assets_to_song_folder(paths.assets_dir, target_song_dir)

            set_def = renderer.render_file(
                set_def_template_path,
                {"set_def_title": relative_song_dir.name},
            )
            (target_song_dir / "set.def").write_text(set_def, encoding="utf-16", newline="\n")

            for source_dtx in sorted(source_song_dir.glob("*.dtx"), key=lambda p: p.name):
                rendered_header = renderer.render_file(
                    header_template_path,
                    {
                        "header_dtx_title": relative_song_dir.name,
                        "dtx_bpm": bpm,
                        "dtx_drum_level": dlevel,
                    },
                )
                output_dtx = render_dtx_with_new_header(source_dtx, rendered_header)
                target_dtx = target_song_dir / source_dtx.name
                target_dtx.write_text(output_dtx, encoding="utf-16", newline="\n")
