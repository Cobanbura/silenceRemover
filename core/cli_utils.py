"""Helpers shared by the command line scripts."""

import os
import sys

DATA_FOLDER = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
)


def select_file(extensions, kind):
    """Let the user pick a file with one of `extensions` from the data folder."""
    os.makedirs(DATA_FOLDER, exist_ok=True)
    files = sorted(
        name for name in os.listdir(DATA_FOLDER) if name.lower().endswith(extensions)
    )
    if not files:
        sys.exit(
            f"No {kind} files found in '{DATA_FOLDER}'. "
            f"Please add some files to process ({', '.join(extensions)})."
        )

    print(f"Available {kind} files:")
    for index, name in enumerate(files, start=1):
        print(f"{index}: {name}")

    while True:
        try:
            choice = int(input(f"Enter the number of the {kind} file you want to process: "))
        except ValueError:
            print("Invalid input. Please enter a valid number.")
            continue
        if 1 <= choice <= len(files):
            return os.path.join(DATA_FOLDER, files[choice - 1])
        print(f"Invalid number. Please select a number between 1 and {len(files)}.")
