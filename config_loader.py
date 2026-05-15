from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SongConfig:
    title: str


@dataclass(frozen=True)
class BPMConfig:
    original: int
    target_min: int
    step: int


@dataclass(frozen=True)
class DLevelConfig:
    original: int
    minimum: int


@dataclass(frozen=True)
class OutputConfig:
    root_dir: Path


@dataclass(frozen=True)
class FullSongConfig:
    enabled: bool
    source_dir: Path
    bgm_filename: str
    output_folder_name: str


@dataclass(frozen=True)
class AppConfig:
    song: SongConfig
    bpm: BPMConfig
    dlevel: DLevelConfig
    output: OutputConfig
    full_song: FullSongConfig


@dataclass(frozen=True)
class RunConfig:
    project_root: Path
    app_config_path: Path
    log_level: str


def _require_int(value: object, field_name: str, config_path: Path) -> int:
    if not isinstance(value, int):
        raise ValueError(
            f"Invalid config at {config_path}: field '{field_name}' must be int, got {type(value).__name__}"
        )
    return value


def _require_str(value: object, field_name: str, config_path: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"Invalid config at {config_path}: field '{field_name}' must be non-empty string"
        )
    return value


def load_config(config_path: Path) -> AppConfig:
    try:
        import yaml
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "PyYAML is required to load config files. Install dependencies with "
            "'uv sync' or 'pip install -r requirements.txt'."
        ) from exc

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML config at {config_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Invalid config at {config_path}: root must be mapping")

    try:
        song_raw = raw["song"]
        bpm_raw = raw["bpm"]
        dlevel_raw = raw["dlevel"]
        output_raw = raw["output"]
    except KeyError as exc:
        raise ValueError(f"Missing config section '{exc.args[0]}' in {config_path}") from exc

    if not isinstance(song_raw, dict):
        raise ValueError(f"Invalid config at {config_path}: 'song' must be mapping")
    if not isinstance(bpm_raw, dict):
        raise ValueError(f"Invalid config at {config_path}: 'bpm' must be mapping")
    if not isinstance(dlevel_raw, dict):
        raise ValueError(f"Invalid config at {config_path}: 'dlevel' must be mapping")
    if not isinstance(output_raw, dict):
        raise ValueError(f"Invalid config at {config_path}: 'output' must be mapping")

    song = SongConfig(
        title=_require_str(song_raw.get("title"), "song.title", config_path),
    )
    bpm = BPMConfig(
        original=_require_int(bpm_raw.get("original"), "bpm.original", config_path),
        target_min=_require_int(bpm_raw.get("target_min"), "bpm.target_min", config_path),
        step=_require_int(bpm_raw.get("step"), "bpm.step", config_path),
    )
    dlevel = DLevelConfig(
        original=_require_int(dlevel_raw.get("original"), "dlevel.original", config_path),
        minimum=_require_int(dlevel_raw.get("minimum"), "dlevel.minimum", config_path),
    )
    output_root = _require_str(output_raw.get("root_dir"), "output.root_dir", config_path)
    output = OutputConfig(root_dir=Path(output_root))

    full_song_raw = raw.get("full_song", {})
    if not isinstance(full_song_raw, dict):
        raise ValueError(f"Invalid config at {config_path}: 'full_song' must be mapping")
    full_song_enabled = full_song_raw.get("enabled", True)
    if not isinstance(full_song_enabled, bool):
        raise ValueError(f"Invalid config at {config_path}: full_song.enabled must be bool")
    source_dir_value = full_song_raw.get("source_dir", "full song")
    bgm_filename = _require_str(full_song_raw.get("bgm_filename", "bgm_d.ogg"), "full_song.bgm_filename", config_path)
    output_folder_name = _require_str(
        full_song_raw.get("output_folder_name", song.title),
        "full_song.output_folder_name",
        config_path,
    )
    if not isinstance(source_dir_value, str) or not source_dir_value.strip():
        raise ValueError(f"Invalid config at {config_path}: full_song.source_dir must be non-empty string")
    full_song = FullSongConfig(
        enabled=full_song_enabled,
        source_dir=Path(source_dir_value),
        bgm_filename=bgm_filename,
        output_folder_name=output_folder_name,
    )

    if bpm.step <= 0:
        raise ValueError(f"Invalid config at {config_path}: bpm.step must be > 0")
    if bpm.target_min > bpm.original:
        raise ValueError(
            f"Invalid config at {config_path}: bpm.target_min ({bpm.target_min}) must be <= bpm.original ({bpm.original})"
        )
    if dlevel.minimum > dlevel.original:
        raise ValueError(
            f"Invalid config at {config_path}: dlevel.minimum ({dlevel.minimum}) must be <= dlevel.original ({dlevel.original})"
        )

    return AppConfig(song=song, bpm=bpm, dlevel=dlevel, output=output, full_song=full_song)


def load_run_config(run_config_path: Path) -> RunConfig:
    try:
        import yaml
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "PyYAML is required to load config files. Install dependencies with "
            "'uv sync' or 'pip install -r requirements.txt'."
        ) from exc

    if not run_config_path.exists():
        raise FileNotFoundError(f"Run config file not found: {run_config_path}")

    try:
        raw = yaml.safe_load(run_config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML run config at {run_config_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Invalid run config at {run_config_path}: root must be mapping")

    execution = raw.get("execution")
    if not isinstance(execution, dict):
        raise ValueError(f"Invalid run config at {run_config_path}: 'execution' must be mapping")

    project_root_raw = _require_str(execution.get("project_root"), "execution.project_root", run_config_path)
    app_config_raw = _require_str(execution.get("app_config"), "execution.app_config", run_config_path)
    log_level = _require_str(execution.get("log_level"), "execution.log_level", run_config_path).upper()

    valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if log_level not in valid_levels:
        raise ValueError(
            f"Invalid run config at {run_config_path}: execution.log_level must be one of {sorted(valid_levels)}"
        )

    base_dir = run_config_path.parent
    project_root = (base_dir / project_root_raw).resolve()
    app_config_path = (base_dir / app_config_raw).resolve()
    return RunConfig(project_root=project_root, app_config_path=app_config_path, log_level=log_level)
