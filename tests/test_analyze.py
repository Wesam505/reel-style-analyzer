import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reel_style_analyzer.analyze import (  # noqa: E402
    analyze, aspect_label, checkpoints, parse_cuts, parse_fps,
    parse_silence, parse_volume, shot_lengths,
)


def test_parse_fps():
    assert parse_fps("30/1") == 30.0
    assert parse_fps("30000/1001") == pytest.approx(29.97, abs=0.01)
    assert parse_fps("0/0") is None
    assert parse_fps(None) is None


def test_aspect_label():
    assert aspect_label(1080, 1920) == "9:16"
    assert aspect_label(1920, 1080) == "16:9"
    assert aspect_label(None, 1080) is None


def test_parse_cuts_dedupes_and_sorts():
    out = "scd.time: 3.5 x\nscd.time: 1.25 y\nscd.time: 3.5 z"
    assert parse_cuts(out) == [1.25, 3.5]


def test_parse_silence_and_volume():
    out = "silence_start: 1.0\nsilence_end: 2.5 | silence_duration: 1.5\nsilence_start: 8.0"
    assert parse_silence(out, 10.0) == [[1.0, 2.5], [8.0, 10.0]]
    assert parse_volume("mean_volume: -16.6 dB\nmax_volume: -1.4 dB") == (-16.6, -1.4)
    assert parse_volume("nothing") == (None, None)


def test_shot_lengths_and_checkpoints():
    assert shot_lengths([2.0, 5.0], 10.0) == [2.0, 3.0, 5.0]
    cp = checkpoints(20.0)
    assert cp["hook_by"] == 0.5
    assert cp["missing_piece_25pct"] == 5.0
    assert cp["invitation_last_3s_from"] == 17.0


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
                    reason="ffmpeg/ffprobe not installed")
def test_analyze_synthetic_video(tmp_path):
    video = tmp_path / "synthetic.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=c=red:s=270x480:d=2:r=30",
         "-f", "lavfi", "-i", "color=c=blue:s=270x480:d=2:r=30",
         "-f", "lavfi", "-i", "sine=frequency=440:d=4",
         "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
         "-map", "[v]", "-map", "2:a", "-shortest", str(video)],
        check=True)
    report = analyze(video)
    assert report.duration_s == pytest.approx(4.0, abs=0.2)
    assert (report.width, report.height, report.aspect) == (270, 480, "9:16")
    assert any(abs(c - 2.0) < 0.2 for c in report.cuts_s)
    assert report.audio_codec is not None
