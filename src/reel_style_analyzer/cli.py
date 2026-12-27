"""Command-line interface: reel-style-analyzer VIDEO [--json] [--markdown FILE]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyze import ToolError, analyze, to_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="reel-style-analyzer",
        description="Measure a short video's editing style (cuts, hook, pacing, loudness).",
    )
    parser.add_argument("video", help="Path to a video file you own or may analyze")
    parser.add_argument("--threshold", type=float, default=12.0,
                        help="Scene-cut sensitivity for ffmpeg scdet (default 12; lower = more cuts)")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    parser.add_argument("--markdown", metavar="FILE", help="Also write the Markdown report to FILE")
    args = parser.parse_args(argv)

    try:
        report = analyze(args.video, threshold=args.threshold)
    except ToolError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    markdown = to_markdown(report)
    if args.markdown:
        Path(args.markdown).write_text(markdown, encoding="utf-8")
    print(json.dumps(report.to_dict(), indent=2) if args.json else markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
