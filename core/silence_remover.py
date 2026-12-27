"""Shared silence removal logic used by the GUI and the command line scripts."""

import os
import subprocess
import tempfile

from imageio_ffmpeg import get_ffmpeg_exe
from moviepy import VideoFileClip, concatenate_videoclips
from pydub import AudioSegment
from pydub.silence import detect_nonsilent

AUDIO_EXTENSIONS = (".wav",)
VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv")


class SilenceRemoverError(Exception):
    """An expected failure whose message can be shown to the user as is."""


def unique_path(path):
    """Return `path`, or the first free "name_2.ext", "name_3.ext", ... variant."""
    base, extension = os.path.splitext(path)
    candidate = path
    counter = 2
    while os.path.exists(candidate):
        candidate = f"{base}_{counter}{extension}"
        counter += 1
    return candidate


def pad_and_merge_ranges(ranges, padding, duration):
    """Extend each (start, end) range by `padding` and merge those that overlap.

    Without merging, two ranges separated by less than twice the padding would
    both contain the gap between them, and that part would be played twice.
    All values are in milliseconds.
    """
    merged = []
    for start, end in ranges:
        start = max(start - padding, 0)
        end = min(end + padding, duration)
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def find_ranges_to_keep(audio, min_silence_len, silence_thresh, padding):
    """Return the padded (start, end) ranges, in milliseconds, that contain sound."""
    if min_silence_len <= 0:
        raise SilenceRemoverError("Minimum silence length must be greater than 0.")
    if padding < 0:
        raise SilenceRemoverError("Padding cannot be negative.")

    nonsilent_ranges = detect_nonsilent(
        audio, min_silence_len=min_silence_len, silence_thresh=silence_thresh
    )
    if not nonsilent_ranges:
        raise SilenceRemoverError(
            "No nonsilent sections detected. Try adjusting the parameters."
        )
    return pad_and_merge_ranges(nonsilent_ranges, padding, len(audio))


def _ignore_status(message, progress):
    """Default status callback that does nothing."""


def remove_silence_from_audio(
    input_path, output_path, min_silence_len, silence_thresh, padding,
    on_status=_ignore_status,
):
    """Write a copy of a WAV file to `output_path` with its silent parts removed."""
    on_status("Loading audio...", 10)
    audio = AudioSegment.from_file(input_path, format="wav")

    on_status("Detecting silence...", 30)
    ranges = find_ranges_to_keep(audio, min_silence_len, silence_thresh, padding)

    on_status("Exporting audio...", 80)
    processed_audio = sum(audio[start:end] for start, end in ranges)
    processed_audio.export(output_path, format="wav").close()


def _load_audio_track(video_path):
    """Decode the audio of a video with the ffmpeg binary that ships with moviepy.

    pydub can only open videos when ffmpeg and ffprobe are installed on the system.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        wav_path = os.path.join(temp_dir, "audio.wav")
        subprocess.run(
            [get_ffmpeg_exe(), "-v", "error", "-i", video_path,
             "-vn", "-c:a", "pcm_s16le", wav_path],
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            # Do not flash a console window when running as a windowed app.
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return AudioSegment.from_file(wav_path, format="wav")


def remove_silence_from_video(
    input_path, output_path, min_silence_len, silence_thresh, padding,
    on_status=_ignore_status, logger="bar",
):
    """Write a copy of a video to `output_path` with its silent parts removed.

    `logger` is passed to moviepy; use None when there is no console to print to.
    """
    on_status("Loading video...", 10)
    with VideoFileClip(input_path) as video:
        if video.audio is None:
            raise SilenceRemoverError("The selected video has no audio track.")
        audio = _load_audio_track(input_path)

        on_status("Detecting silence...", 30)
        ranges = find_ranges_to_keep(audio, min_silence_len, silence_thresh, padding)

        # The audio track can be slightly longer than the video, and moviepy
        # refuses to cut past the end of the video.
        clips = [
            video.subclipped(start / 1000, min(end / 1000, video.duration))
            for start, end in ranges
            if start / 1000 < video.duration
        ]
        if not clips:
            raise SilenceRemoverError("All sound is located after the end of the video.")

        on_status("Exporting video (this can take a while)...", 50)
        with tempfile.TemporaryDirectory() as temp_dir:
            concatenate_videoclips(clips).write_videofile(
                output_path,
                codec="libx264",
                audio_codec="aac",
                temp_audiofile_path=temp_dir,
                logger=logger,
            )
