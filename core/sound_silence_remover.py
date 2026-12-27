"""Interactively remove silence from a WAV file in the data folder."""

import os
import sys

from cli_utils import DATA_FOLDER, select_file
from silence_remover import (
    AUDIO_EXTENSIONS,
    SilenceRemoverError,
    remove_silence_from_audio,
    unique_path,
)

# Parameters for silence detection
MIN_SILENCE_LEN = 200  # ms
SILENCE_THRESH = -50  # dBFS
PADDING = 200  # ms


def main():
    selected_file = select_file(AUDIO_EXTENSIONS, "audio")
    output_path = unique_path(os.path.join(DATA_FOLDER, "processed_audio.wav"))
    try:
        remove_silence_from_audio(
            selected_file, output_path, MIN_SILENCE_LEN, SILENCE_THRESH, PADDING,
            on_status=lambda message, progress: print(message),
        )
    except SilenceRemoverError as error:
        sys.exit(str(error))
    print(f"Processed audio saved to: {output_path}")


if __name__ == "__main__":
    main()
