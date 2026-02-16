from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .constants import DEFAULT_CHARSET


def _frame_to_ascii(gray_frame: np.ndarray, columns: int, charset: str, invert: bool) -> str:
    source_height, source_width = gray_frame.shape
    if source_width <= 0 or source_height <= 0:
        return ""

    # Terminal characters are taller than they are wide, so compensate.
    rows = max(1, int((source_height / source_width) * columns * 0.55))
    small = cv2.resize(gray_frame, (columns, rows), interpolation=cv2.INTER_AREA)
    if invert:
        small = 255 - small

    chars = np.array(list(charset))
    indices = (small.astype(np.float32) / 255.0 * (len(chars) - 1)).astype(np.int32)
    grid = chars[indices]
    return "\n".join("".join(row.tolist()) for row in grid)


def play_ascii_in_terminal(
    input_path: str | Path,
    columns: int = 120,
    charset: str = DEFAULT_CHARSET,
    invert: bool = False,
    fps: float | None = None,
) -> None:
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")
    if columns < 16:
        raise ValueError("columns must be >= 16")
    if len(charset) < 2:
        raise ValueError("charset must contain at least 2 characters")

    terminal_width = shutil.get_terminal_size((120, 40)).columns
    columns = min(columns, max(16, terminal_width))

    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        raise RuntimeError(f"Failed to open video: {input_path}")

    source_fps = capture.get(cv2.CAP_PROP_FPS) or 0.0
    target_fps = fps if fps and fps > 0 else source_fps
    if not target_fps or target_fps <= 0:
        target_fps = 24.0
    frame_time = 1.0 / target_fps

    try:
        sys.stdout.write("\x1b[2J\x1b[H\x1b[?25l")
        sys.stdout.flush()
        while True:
            start = time.perf_counter()
            ok, frame = capture.read()
            if not ok:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            block = _frame_to_ascii(gray, columns=columns, charset=charset, invert=invert)
            sys.stdout.write("\x1b[H")
            sys.stdout.write(block)
            sys.stdout.flush()

            elapsed = time.perf_counter() - start
            if elapsed < frame_time:
                time.sleep(frame_time - elapsed)
    finally:
        capture.release()
        sys.stdout.write("\x1b[?25h\n")
        sys.stdout.flush()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video2ascii-play",
        description="Play a video as ASCII directly in your terminal.",
    )
    parser.add_argument("input", type=Path, help="Path to source video")
    parser.add_argument("--columns", type=int, default=120, help="ASCII columns (default: 120)")
    parser.add_argument("--charset", type=str, default=None, help="ASCII characters from dark to bright")
    parser.add_argument("--invert", action="store_true", help="Invert luminance mapping")
    parser.add_argument("--fps", type=float, default=None, help="Playback FPS (default: source FPS)")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    play_ascii_in_terminal(
        input_path=args.input,
        columns=args.columns,
        charset=args.charset if args.charset else DEFAULT_CHARSET,
        invert=args.invert,
        fps=args.fps,
    )


if __name__ == "__main__":
    main()

