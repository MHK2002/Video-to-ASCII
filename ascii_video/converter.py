from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

from .constants import DEFAULT_CHARSET


@dataclass
class ConversionOptions:
    columns: int = 120
    charset: str = DEFAULT_CHARSET
    invert: bool = False
    fps: float | None = None
    font_size: int = 12
    codec: str = "mp4v"
    fg_color: tuple[int, int, int] = (255, 255, 255)
    bg_color: tuple[int, int, int] = (0, 0, 0)
    keep_audio: bool = False
    font_path: str | None = None


def _load_font(font_path: str | None, font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        return ImageFont.truetype(font_path, size=font_size)
    try:
        return ImageFont.truetype("DejaVuSansMono.ttf", size=font_size)
    except OSError:
        return ImageFont.load_default()


def _normalize_even(value: int) -> int:
    return value if value % 2 == 0 else value + 1


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError("Color must be a 6-digit hex value, e.g. ffcc00")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _render_ascii_frame(
    gray_frame: np.ndarray,
    chars: np.ndarray,
    out_cols: int,
    out_rows: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    canvas_size: tuple[int, int],
    fg_color: tuple[int, int, int],
    bg_color: tuple[int, int, int],
    invert: bool,
) -> np.ndarray:
    small = cv2.resize(gray_frame, (out_cols, out_rows), interpolation=cv2.INTER_AREA)
    if invert:
        small = 255 - small

    indices = (small.astype(np.float32) / 255.0 * (len(chars) - 1)).astype(np.int32)
    ascii_grid = chars[indices]
    lines = ["".join(row.tolist()) for row in ascii_grid]
    text = "\n".join(lines)

    image = Image.new("RGB", canvas_size, bg_color)
    draw = ImageDraw.Draw(image)
    draw.multiline_text((0, 0), text, font=font, fill=fg_color, spacing=0)

    return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)


def _merge_audio_with_ffmpeg(source_video: Path, silent_ascii_video: Path, output_video: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False

    command = [
        ffmpeg,
        "-y",
        "-i",
        str(silent_ascii_video),
        "-i",
        str(source_video),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0?",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        str(output_video),
    ]
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return result.returncode == 0


def convert_video_to_ascii(input_path: str | Path, output_path: str | Path, options: ConversionOptions) -> Path:
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")
    if options.columns < 16:
        raise ValueError("columns must be >= 16")
    if options.font_size < 8:
        raise ValueError("font_size must be >= 8")
    if len(options.charset) < 2:
        raise ValueError("charset must contain at least 2 characters")
    if len(options.codec) != 4:
        raise ValueError("codec must be exactly 4 characters (e.g. mp4v, avc1)")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        raise RuntimeError(f"Failed to open video: {input_path}")

    source_fps = capture.get(cv2.CAP_PROP_FPS) or 0.0
    fps = options.fps if options.fps and options.fps > 0 else source_fps
    if not fps or fps <= 0:
        fps = 24.0

    source_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    source_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if source_width <= 0 or source_height <= 0:
        capture.release()
        raise RuntimeError("Could not read video dimensions from input file.")

    font = _load_font(options.font_path, options.font_size)
    bbox = font.getbbox("M")
    char_width = max(1, bbox[2] - bbox[0])
    char_height = max(1, bbox[3] - bbox[1])

    out_cols = options.columns
    out_rows = max(1, int((source_height / source_width) * out_cols * (char_width / char_height)))

    out_width = _normalize_even(out_cols * char_width)
    out_height = _normalize_even(out_rows * char_height)

    temp_output: Path | None = None
    target_output = output_path

    if options.keep_audio:
        temp_file = tempfile.NamedTemporaryFile(suffix=output_path.suffix, delete=False)
        temp_output = Path(temp_file.name)
        temp_file.close()
        target_output = temp_output

    fourcc = cv2.VideoWriter_fourcc(*options.codec)
    writer = cv2.VideoWriter(str(target_output), fourcc, fps, (out_width, out_height))
    if not writer.isOpened():
        capture.release()
        raise RuntimeError("Failed to create output video writer. Try a different codec.")

    chars = np.array(list(options.charset))

    progress_kwargs = {"desc": "Converting", "unit": "frame"}
    if total_frames > 0:
        progress_kwargs["total"] = total_frames

    with tqdm(**progress_kwargs) as progress:
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            ascii_frame = _render_ascii_frame(
                gray,
                chars,
                out_cols,
                out_rows,
                font,
                (out_width, out_height),
                options.fg_color,
                options.bg_color,
                options.invert,
            )
            writer.write(ascii_frame)
            progress.update(1)

    capture.release()
    writer.release()

    if options.keep_audio and temp_output:
        merged = _merge_audio_with_ffmpeg(input_path, temp_output, output_path)
        if merged:
            temp_output.unlink(missing_ok=True)
        else:
            temp_output.replace(output_path)

    return output_path


__all__ = ["ConversionOptions", "convert_video_to_ascii", "_hex_to_rgb"]
