from __future__ import annotations

import argparse
from pathlib import Path

from .constants import DEFAULT_CHARSET


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video2ascii",
        description="Convert a video into an ASCII-rendered video.",
    )
    parser.add_argument("input", type=Path, help="Path to source video")
    parser.add_argument("output", type=Path, help="Path to output video (e.g. output.mp4)")

    parser.add_argument("--columns", type=int, default=120, help="ASCII columns (default: 120)")
    parser.add_argument("--charset", type=str, default=None, help="ASCII characters from dark to bright")
    parser.add_argument("--invert", action="store_true", help="Invert luminance mapping")
    parser.add_argument("--fps", type=float, default=None, help="Output FPS (default: source FPS)")
    parser.add_argument("--font-size", type=int, default=12, help="Font size in pixels")
    parser.add_argument("--font-path", type=str, default=None, help="Path to a .ttf mono font")
    parser.add_argument("--codec", type=str, default="mp4v", help="4-char codec, e.g. mp4v, avc1")
    parser.add_argument("--fg", type=str, default="ffffff", help="Foreground text color hex, e.g. ffffff")
    parser.add_argument("--bg", type=str, default="000000", help="Background color hex, e.g. 000000")
    parser.add_argument("--keep-audio", action="store_true", help="Try to copy original audio via ffmpeg")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    from .converter import ConversionOptions, _hex_to_rgb, convert_video_to_ascii

    options = ConversionOptions(
        columns=args.columns,
        charset=args.charset if args.charset else DEFAULT_CHARSET,
        invert=args.invert,
        fps=args.fps,
        font_size=args.font_size,
        codec=args.codec,
        fg_color=_hex_to_rgb(args.fg),
        bg_color=_hex_to_rgb(args.bg),
        keep_audio=args.keep_audio,
        font_path=args.font_path,
    )

    output = convert_video_to_ascii(args.input, args.output, options)
    print(f"Done: {output}")


if __name__ == "__main__":
    main()
