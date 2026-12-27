# reel-style-analyzer

Measure a short-form video's **editing style** — cut timing, hook window,
shot pacing, loudness, and silence — so you can reproduce a format with your
own original footage instead of guessing.

It measures *parameters only*. It never downloads, copies, or reuses another
creator's footage, audio, script, or branding.

## Why

Studying a reference reel frame-by-frame misses half the format: rhythm.
This tool turns a reference you own (or may analyze) into numbers:

- duration, frame size, aspect ratio, fps, codecs
- scene-cut timestamps and shot lengths (mean / median / longest)
- hook window: first cut, cuts inside the first 2 seconds
- loudness (mean/max dB) and silence spans
- curiosity-reloop pacing checkpoints: hook by 0.5s, missing piece ~25%,
  escalation ~50–60%, method ~75%, invitation in the last 3s

## Requirements

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/download.html) (`ffmpeg` + `ffprobe` on PATH)

No Python dependencies. No accounts, no API keys, no network calls.

## Install

```bash
git clone https://github.com/Wesam505/reel-style-analyzer.git
cd reel-style-analyzer
pip install .
```

Or run without installing:

```bash
PYTHONPATH=src python -m reel_style_analyzer.cli my-reel.mp4
```

## Usage

```bash
reel-style-analyzer my-reel.mp4                 # Markdown report
reel-style-analyzer my-reel.mp4 --json          # JSON for scripts/CI
reel-style-analyzer my-reel.mp4 --markdown report.md
reel-style-analyzer my-reel.mp4 --threshold 8   # more sensitive cut detection
```

Example output: see [examples/sample-report.md](examples/sample-report.md).

## Use it responsibly

- Analyze videos you own or have permission to study.
- Copy measured timing/framing parameters — never assets, music, or branding.
- A style report is evidence, not a guarantee of reach or sales.

## Development

```bash
pip install pytest
pytest
```

## License

[MIT](LICENSE) © 2026 Wesam Shammaa

The measured-style workflow was adapted from the MIT-licensed `steal` skill in
[Melvynx/video-agent-skills](https://github.com/Melvynx/video-agent-skills);
this implementation is original code.
