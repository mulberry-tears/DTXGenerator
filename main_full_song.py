from __future__ import annotations

import logging
from pathlib import Path

from config_loader import load_config, load_run_config
from full_song_generator import generate_full_song_variants

RUN_CONFIG_PATH = Path("run.config.yaml")


def main() -> int:
    run_config = load_run_config(RUN_CONFIG_PATH.resolve())
    logging.basicConfig(
        level=getattr(logging, run_config.log_level),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    config = load_config(run_config.app_config_path)
    generate_full_song_variants(run_config.project_root, config)
    logging.getLogger(__name__).info("Full song generation completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
