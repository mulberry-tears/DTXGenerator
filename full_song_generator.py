from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from config_loader import AppConfig
from dtx_processor import render_dtx_with_new_header
from folder_generator import calculate_dlevel, generate_bpm_values, resolve_paths
from template_renderer import TemplateRenderer

LOGGER = logging.getLogger(__name__)


def _copy_assets_to_song_folder(assets_dir: Path, destination_song_dir: Path) -> None:
    for source in sorted(assets_dir.rglob("*"), key=lambda p: p.as_posix()):
        if source.is_dir():
            continue
        relative = source.relative_to(assets_dir)
        target = destination_song_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def _build_atempo_filter(speed_ratio: float) -> str:
    if speed_ratio <= 0:
        raise ValueError(f"Invalid speed ratio: {speed_ratio}")
    factors: list[float] = []
    ratio = speed_ratio
    while ratio > 2.0:
        factors.append(2.0)
        ratio /= 2.0
    while ratio < 0.5:
        factors.append(0.5)
        ratio /= 0.5
    factors.append(ratio)
    return ",".join(f"atempo={factor:.8f}".rstrip("0").rstrip(".") for factor in factors)


def _convert_bgm_with_ffmpeg(source_bgm: Path, target_bgm: Path, speed_ratio: float) -> None:
    atempo_filter = _build_atempo_filter(speed_ratio)
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(source_bgm),
        "-filter:a",
        atempo_filter,
        str(target_bgm),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed for source={source_bgm}, target={target_bgm}, ratio={speed_ratio}: {completed.stderr}"
        )


def _append_wavzz_header(rendered_header: str, bgm_filename: str) -> str:
    lines = rendered_header.splitlines()
    has_wavzz = any(line.strip().upper().startswith("#WAVZZ:") for line in lines)
    if has_wavzz:
        return rendered_header
    return rendered_header.rstrip("\n") + f"\n#WAVZZ: {bgm_filename}\n"


def generate_full_song_variants(project_root: Path, config: AppConfig) -> None:
    paths = resolve_paths(project_root)
    renderer = TemplateRenderer()

    if not config.full_song.enabled:
        LOGGER.info("full_song.enabled is false, skip full song generation.")
        return

    source_full_song_dir = project_root / config.full_song.source_dir
    if not source_full_song_dir.exists():
        raise FileNotFoundError(f"Full song directory not found: {source_full_song_dir}")

    source_bgm = source_full_song_dir / config.full_song.bgm_filename
    if not source_bgm.exists():
        raise FileNotFoundError(f"Full song bgm not found: {source_bgm}")

    source_dtx_files = sorted(source_full_song_dir.glob("*.dtx"), key=lambda p: p.name)
    if not source_dtx_files:
        raise FileNotFoundError(f"No full song dtx files found in: {source_full_song_dir}")

    output_root = (project_root / config.output.root_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    song_root_output_dir = output_root / config.song.title
    song_root_output_dir.mkdir(parents=True, exist_ok=True)

    header_template_path = paths.config_dir / "header.dtx"
    set_def_template_path = paths.config_dir / "set.def"

    bpm_values = generate_bpm_values(config.bpm.original, config.bpm.target_min, config.bpm.step)
    for bpm in bpm_values:
        dlevel = calculate_dlevel(
            current_bpm=bpm,
            min_bpm=config.bpm.target_min,
            max_bpm=config.bpm.original,
            min_dlevel=config.dlevel.minimum,
            max_dlevel=config.dlevel.original,
        )
        bpm_dir = song_root_output_dir / f"BPM {bpm}"
        bpm_dir.mkdir(parents=True, exist_ok=True)

        full_song_target_dir = bpm_dir / config.full_song.output_folder_name
        full_song_target_dir.mkdir(parents=True, exist_ok=True)

        legacy_full_song_box_def = full_song_target_dir / "box.def"
        if legacy_full_song_box_def.exists():
            legacy_full_song_box_def.unlink()

        set_def = renderer.render_file(
            set_def_template_path,
            {"set_def_title": config.full_song.output_folder_name},
        )
        (full_song_target_dir / "set.def").write_text(set_def, encoding="utf-16", newline="\n")

        _copy_assets_to_song_folder(paths.assets_dir, full_song_target_dir)
        copied_assets_box_def = full_song_target_dir / "box.def"
        if copied_assets_box_def.exists():
            copied_assets_box_def.unlink()

        for source_dtx in source_dtx_files:
            rendered_header = renderer.render_file(
                header_template_path,
                {
                    "header_dtx_title": config.full_song.output_folder_name,
                    "dtx_bpm": bpm,
                    "dtx_drum_level": dlevel,
                },
            )
            rendered_header = _append_wavzz_header(rendered_header, config.full_song.bgm_filename)
            output_dtx = render_dtx_with_new_header(source_dtx, rendered_header)
            (full_song_target_dir / source_dtx.name).write_text(output_dtx, encoding="utf-16", newline="\n")

        speed_ratio = bpm / config.bpm.original
        target_bgm = full_song_target_dir / config.full_song.bgm_filename
        _convert_bgm_with_ffmpeg(source_bgm, target_bgm, speed_ratio)
        LOGGER.info("Generated full song for BPM %s at %s", bpm, full_song_target_dir)
