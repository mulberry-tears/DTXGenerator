# DTXGenerator

Generate BPM-based DTXMania chart variants from a source song workspace.

The tool reads a song workspace with shared assets, DTX templates, and configuration, then generates chart folders for a BPM range. It can also create full-song variants with tempo-adjusted BGM through `ffmpeg`.

## Features

- Generate chart variants from `original` BPM down to `target_min`
- Recalculate `DLEVEL` for each BPM step
- Rebuild DTX headers from templates
- Copy shared assets into each generated song folder
- Optionally generate full-song variants with tempo-adjusted BGM

## Requirements

- Python 3.13+
- `PyYAML`
- `ffmpeg` available in `PATH` when using full-song generation

## Installation

```bash
pip install -r requirements.txt
```

Or with `uv`:

```bash
uv sync
```

## Project Layout

```text
DTXGenerator/
|- example.config.yaml
|- run.config.yaml
|- main.py
`- main_full_song.py
```

## Workspace Layout

Prepare your own song workspace with this structure:

```text
<project_root>/
|- assets/
|- config/
|  |- box.def
|  |- header.dtx
|  `- set.def
|- dtx/
|  `- <chart folders>/
`- full song/
```

The public repository is intended to contain the generator code and sample config only. Song assets, audio, and chart data should stay out of version control unless you have clear redistribution rights.

## Configuration

### `run.config.yaml`

Controls execution paths and log level.

```yaml
execution:
  project_root: "./your-song-workspace"
  app_config: "./example.config.yaml"
  log_level: "INFO"
```

### `example.config.yaml`

Controls song metadata, BPM range, output path, and optional full-song generation.

```yaml
song:
  title: "Example Song"

bpm:
  original: 180
  target_min: 120
  step: 5

dlevel:
  original: 900
  minimum: 100

output:
  root_dir: "./output"

full_song:
  enabled: false
  source_dir: "full song"
  bgm_filename: "bgm_d.ogg"
  output_folder_name: "Your Song Title"
```

## Usage

Generate regular BPM variants:

```bash
python main.py
```

Generate full-song variants:

```bash
python main_full_song.py
```

Or use the installed console scripts:

```bash
dtxgen
dtxgen-full-song
```

## Requirements For `project_root`

- `config/header.dtx`
- `config/set.def`
- `config/box.def`
- `assets/`
- `dtx/`

For full-song generation:

- the folder defined by `full_song.source_dir`
- at least one `*.dtx`
- the BGM file defined by `full_song.bgm_filename`

## Output

Generated files are written under the configured `output.root_dir`, grouped by song title and BPM folder:

```text
output/
`- Example Song/
   |- box.def
   |- BPM 180/
   |- BPM 175/
   `- ...
```

## Notes

- Template and DTX files are read with UTF-8/UTF-16 fallback.
- Generated `.dtx`, `set.def`, and `box.def` files are written as UTF-16.
