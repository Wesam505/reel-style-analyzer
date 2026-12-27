"""Measure a short-form video's editing style with ffprobe/ffmpeg.

Original code. It measures style *parameters* only (cut timing, hook window,
loudness, silence, pacing checkpoints) so a creator can reproduce a format
with their own original footage. It never copies footage, audio, or branding.
"""
from __future__ import annotations

import json
import re
import shutil
import statistics
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path


class ToolError(RuntimeError):
    """Raised when ffprobe/ffmpeg is missing or the input cannot be read."""


@dataclass
class Report:
    file: str
    duration_s: float
    width: int | None
    height: int | None
    fps: float | None
    video_codec: str | None
    audio_codec: str | None
    bit_rate: int | None
    aspect: str | None
    cuts_s: list[float] = field(default_factory=list)
    shot_lengths_s: list[float] = field(default_factory=list)
    mean_shot_s: float | None = None
    median_shot_s: float | None = None
    longest_shot_s: float | None = None
    first_cut_s: float | None = None
    cuts_in_first_2s: int = 0
    silence_spans_s: list[list[float]] = field(default_factory=list)
    mean_volume_db: float | None = None
    max_volume_db: float | None = None
    checkpoints_s: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def _run(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.stderr + proc.stdout


def parse_fps(rate: str | None) -> float | None:
    if not rate or "/" not in rate:
        return None
    num, den = rate.split("/", 1)
    try:
        den_f = float(den)
        return round(float(num) / den_f, 3) if den_f else None
    except ValueError:
        return None


def aspect_label(width: int | None, height: int | None) -> str | None:
    if not width or not height:
        return None
    ratio = width / height
    for label, target in (("9:16", 9 / 16), ("4:5", 4 / 5), ("1:1", 1.0),
                          ("16:9", 16 / 9), ("3:4", 3 / 4)):
        if abs(ratio - target) < 0.02:
            return label
    return f"{ratio:.3f}:1"


def parse_cuts(ffmpeg_output: str) -> list[float]:
    return sorted({round(float(t), 3)
                   for t in re.findall(r"scd\.time:\s*([0-9.]+)", ffmpeg_output)})


def parse_silence(ffmpeg_output: str, duration: float) -> list[list[float]]:
    starts = [float(t) for t in re.findall(r"silence_start:\s*([0-9.]+)", ffmpeg_output)]
    ends = [float(t) for t in re.findall(r"silence_end:\s*([0-9.]+)", ffmpeg_output)]
    spans: list[list[float]] = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else duration
        spans.append([round(start, 3), round(min(end, duration), 3)])
    return spans


def parse_volume(ffmpeg_output: str) -> tuple[float | None, float | None]:
    mean = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", ffmpeg_output)
    peak = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", ffmpeg_output)
    return (float(mean.group(1)) if mean else None,
            float(peak.group(1)) if peak else None)


def shot_lengths(cuts: list[float], duration: float) -> list[float]:
    points = [0.0] + [c for c in cuts if 0 < c < duration] + [duration]
    return [round(b - a, 3) for a, b in zip(points, points[1:])]


def checkpoints(duration: float) -> dict[str, float]:
    """Curiosity-reloop pacing checkpoints, as timestamps in seconds."""
    return {
        "hook_by": round(min(0.5, duration), 3),
        "missing_piece_25pct": round(duration * 0.25, 3),
        "escalation_50pct": round(duration * 0.50, 3),
        "escalation_60pct": round(duration * 0.60, 3),
        "method_75pct": round(duration * 0.75, 3),
        "invitation_last_3s_from": round(max(0.0, duration - 3.0), 3),
    }


def probe(path: Path) -> dict:
    if not shutil.which("ffprobe"):
        raise ToolError("ffprobe not found. Install FFmpeg: https://ffmpeg.org/download.html")
    out = _run(["ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type,codec_name,width,height,r_frame_rate",
                "-show_entries", "format=duration,bit_rate", "-of", "json", str(path)])
    try:
        data = json.loads(out[out.index("{"):])
    except (ValueError, json.JSONDecodeError) as exc:
        raise ToolError(f"Could not probe {path}: not a readable media file?") from exc
    if "format" not in data or "duration" not in data["format"]:
        raise ToolError(f"Could not probe {path}: no duration found.")
    return data


def analyze(path: str | Path, threshold: float = 12.0) -> Report:
    path = Path(path)
    if not path.is_file():
        raise ToolError(f"File not found: {path}")
    if not shutil.which("ffmpeg"):
        raise ToolError("ffmpeg not found. Install FFmpeg: https://ffmpeg.org/download.html")

    data = probe(path)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration = round(float(data["format"]["duration"]), 3)
    width, height = video.get("width"), video.get("height")

    cuts = parse_cuts(_run(["ffmpeg", "-hide_banner", "-i", str(path),
                            "-vf", f"scdet=threshold={threshold}",
                            "-an", "-f", "null", "-"]))
    cuts = [c for c in cuts if 0 < c < duration]
    shots = shot_lengths(cuts, duration)

    silence: list[list[float]] = []
    mean_db = max_db = None
    if audio:
        silence = parse_silence(_run(["ffmpeg", "-hide_banner", "-i", str(path),
                                      "-af", "silencedetect=noise=-35dB:d=0.4",
                                      "-vn", "-f", "null", "-"]), duration)
        mean_db, max_db = parse_volume(_run(["ffmpeg", "-hide_banner", "-i", str(path),
                                             "-af", "volumedetect",
                                             "-vn", "-f", "null", "-"]))

    bit_rate = data["format"].get("bit_rate")
    return Report(
        file=path.name,
        duration_s=duration,
        width=width, height=height,
        fps=parse_fps(video.get("r_frame_rate")),
        video_codec=video.get("codec_name"),
        audio_codec=audio.get("codec_name"),
        bit_rate=int(bit_rate) if bit_rate else None,
        aspect=aspect_label(width, height),
        cuts_s=cuts,
        shot_lengths_s=shots,
        mean_shot_s=round(statistics.mean(shots), 3) if shots else None,
        median_shot_s=round(statistics.median(shots), 3) if shots else None,
        longest_shot_s=max(shots) if shots else None,
        first_cut_s=cuts[0] if cuts else None,
        cuts_in_first_2s=sum(1 for c in cuts if c <= 2.0),
        silence_spans_s=silence,
        mean_volume_db=mean_db,
        max_volume_db=max_db,
        checkpoints_s=checkpoints(duration),
    )


def to_markdown(r: Report) -> str:
    def v(x, suffix=""):
        return "—" if x is None else f"{x}{suffix}"

    lines = [
        f"# Style report — {r.file}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Duration | {r.duration_s}s |",
        f"| Frame | {v(r.width)}×{v(r.height)} ({v(r.aspect)}), {v(r.fps)} fps |",
        f"| Codecs | video {v(r.video_codec)}, audio {v(r.audio_codec)} |",
        f"| Cuts | {len(r.cuts_s)} at {r.cuts_s or '[]'} |",
        f"| Shot length | mean {v(r.mean_shot_s, 's')}, median {v(r.median_shot_s, 's')}, longest {v(r.longest_shot_s, 's')} |",
        f"| Hook window | first cut {v(r.first_cut_s, 's')}, {r.cuts_in_first_2s} cut(s) in first 2s |",
        f"| Loudness | mean {v(r.mean_volume_db, ' dB')}, max {v(r.max_volume_db, ' dB')} |",
        f"| Silence spans | {r.silence_spans_s or 'none detected'} |",
        "",
        "## Pacing checkpoints (curiosity-reloop)",
        "",
    ]
    lines += [f"- {name}: {t}s" for name, t in r.checkpoints_s.items()]
    lines += [
        "",
        "Measured parameters only — reproduce the format with your own original",
        "footage and audio. Do not copy another creator's assets or branding.",
        "",
    ]
    return "\n".join(lines)
