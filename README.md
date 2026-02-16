# Video to ASCII

Convert any video file into an ASCII-rendered video.

## Features

- Converts frame-by-frame video to ASCII art
- Adjustable output width (`--columns`), charset, colors, FPS, and codec
- Optional audio passthrough from source video (`--keep-audio`) using `ffmpeg`
- Simple CLI interface

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py input.mp4 output_ascii.mp4
```

## Play in terminal

You can play any video as live ASCII in the terminal, including the generated ASCII output video.

```bash
python -m ascii_video.terminal_player output_ascii.mp4
```

Or via installed script entrypoint:

```bash
video2ascii-play output_ascii.mp4 --columns 140
```

### More examples

```bash
# Increase detail
python main.py input.mp4 output_ascii.mp4 --columns 180 --font-size 10

# Invert mapping and use green text on black background
python main.py input.mp4 output_ascii.mp4 --invert --fg 00ff66 --bg 000000

# Custom charset (dark -> bright)
python main.py input.mp4 output_ascii.mp4 --charset " .:-=+*#%@"

# Keep original audio (requires ffmpeg)
python main.py input.mp4 output_ascii.mp4 --keep-audio

# Play source video as ASCII in terminal
python -m ascii_video.terminal_player input.mp4 --columns 140
```

## CLI options

- `input`: Source video path
- `output`: Output video path (`.mp4` recommended)
- `--columns`: ASCII character columns (default: `120`)
- `--charset`: Characters ordered from darkest to brightest
- `--invert`: Invert brightness mapping
- `--fps`: Output frame rate (default: source fps)
- `--font-size`: Render font size in px (default: `12`)
- `--font-path`: Optional `.ttf` path for custom mono font
- `--codec`: 4-char video codec (default: `mp4v`)
- `--fg`: Foreground color hex (default: `ffffff`)
- `--bg`: Background color hex (default: `000000`)
- `--keep-audio`: Attempts audio passthrough via `ffmpeg`

## Notes

- Very high `--columns` values significantly increase processing time.
- If your codec fails, try `--codec mp4v`.
- For best text alignment, use a monospace font with `--font-path`.
