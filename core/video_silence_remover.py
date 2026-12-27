"""Interactively remove silence from a video file in the data folder."""

import os
import sys
from datetime import datetime

from cli_utils import DATA_FOLDER, select_file
from silence_remover import (
    VIDEO_EXTENSIONS,
    SilenceRemoverError,
    remove_silence_from_video,
    unique_path,
)

# Parameters for silence detection
MIN_SILENCE_LEN = 500  # ms
SILENCE_THRESH = -50  # dBFS
PADDING = 350  # ms


def main():
    selected_file = select_file(VIDEO_EXTENSIONS, "video")
    extension = os.path.splitext(selected_file)[1]
    current_date = datetime.now().strftime("%Y-%m-%d")
    output_path = unique_path(
        os.path.join(DATA_FOLDER, f"processed_video_{current_date}{extension}")
    )
    try:
        remove_silence_from_video(
            selected_file, output_path, MIN_SILENCE_LEN, SILENCE_THRESH, PADDING,
            on_status=lambda message, progress: print(message),
        )
    except SilenceRemoverError as error:
        sys.exit(str(error))
    print(f"Processed video saved to: {output_path}")


if __name__ == "__main__":
    main()
