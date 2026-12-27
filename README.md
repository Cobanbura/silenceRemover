# Silence Remover

Silence Remover cuts the silent parts out of your audio and video recordings. Use it through a small desktop app or through interactive command line scripts.

## Features

- Removes silence from audio (`.wav`) and video (`.mp4`, `.mov`, `.mkv`) files.
- Adjustable silence threshold, minimum silence length and padding.
- Never overwrites existing files: a number is added to the output name when needed.

## Installation

You need Python 3.9 or later. The desktop app also needs Tkinter, which is included in most Python installations (on Debian/Ubuntu, install `python3-tk`).

```bash
git clone https://github.com/Cobanbura/silenceRemover.git
cd silenceRemover
pip install -r requirements.txt
```

You do not need to install ffmpeg for videos or standard PCM WAV files, because the copy that comes with `moviepy` is used. `pydub` may still print a warning that it could not find ffmpeg; you can ignore it. Less common WAV encodings, such as 32-bit float, do require `ffmpeg` and `ffprobe` on your `PATH`.

## Usage

### Desktop app

```bash
python gui.py
```

1. Choose **Audio** or **Video**.
2. Click **Browse** and select a file.
3. Adjust the parameters if needed and click **Process**.

The result is saved next to the original file as `<name>_processed`, with the same extension.

### Command line scripts

Put your files in the `data` folder in the project root, then run one of the scripts and enter the number of the file to process:

```bash
python core/sound_silence_remover.py
python core/video_silence_remover.py
```

The `data` folder is created on the first run if it does not exist. Results are saved in the same folder as `processed_audio.wav` or `processed_video_<YYYY-MM-DD>` with the extension of the original video.

## Configuration

Set these values in the desktop app, or edit the constants at the top of each script.

| Parameter | Script constant | Desktop app | Audio script | Video script |
| --- | --- | --- | --- | --- |
| Silence threshold (dBFS) | `SILENCE_THRESH` | -50 | -50 | -50 |
| Minimum silence length (ms) | `MIN_SILENCE_LEN` | 500 | 200 | 500 |
| Padding (ms) | `PADDING` | 350 | 200 | 350 |

- **Silence threshold:** anything quieter than this counts as silence. Raise it (for example, from -50 to -45) to remove more, such as background noise. Lower it if quiet speech is being cut.
- **Minimum silence length:** pauses shorter than this are kept.
- **Padding:** how much of the silence to keep before and after each sound, so that cuts do not feel abrupt. Pauses no longer than twice the padding are kept in full.

## Development

Run the tests from the project root:

```bash
python -m unittest
```

| Path | Purpose |
| --- | --- |
| `gui.py` | Desktop app |
| `core/silence_remover.py` | Silence removal logic shared by the app and the scripts |
| `core/sound_silence_remover.py`, `core/video_silence_remover.py` | Command line scripts |
| `core/cli_utils.py` | File selection for the scripts |
| `tests/` | Automated tests |

To build a standalone executable in the `dist` folder:

```bash
pip install pyinstaller
pyinstaller SilenceRemover.spec
```

Pushing a tag that starts with `v` runs a GitHub Actions workflow that builds the app for Windows, macOS and Linux and publishes a release.

## Contributing

Contributions are welcome. Open an issue to report a problem or suggest an idea, or submit a pull request.

## License

This project is licensed under the MIT License.
