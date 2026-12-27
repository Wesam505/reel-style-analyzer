# Changelog

## 0.1.0 — 2026-12-27

- First public release.
- ffprobe metadata: duration, frame, aspect, fps, codecs, bit rate.
- Scene-cut detection (ffmpeg `scdet`, configurable threshold) with shot
  lengths and hook-window metrics.
- Loudness (`volumedetect`) and silence spans (`silencedetect`).
- Curiosity-reloop pacing checkpoints.
- Markdown and JSON output; zero Python dependencies.
