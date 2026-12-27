import os
import tempfile
import unittest

import numpy as np
from moviepy import ColorClip, VideoFileClip
from moviepy.audio.AudioClip import AudioArrayClip
from pydub import AudioSegment
from pydub.generators import Sine

from core.silence_remover import (
    SilenceRemoverError,
    pad_and_merge_ranges,
    remove_silence_from_audio,
    remove_silence_from_video,
    unique_path,
)

PARAMETERS = {"min_silence_len": 500, "silence_thresh": -35, "padding": 100}


def tone(duration):
    return Sine(440, sample_rate=44100).to_audio_segment(duration=duration, volume=-10)


def silence(duration):
    return AudioSegment.silent(duration=duration, frame_rate=44100)


class PadAndMergeRangesTest(unittest.TestCase):
    def test_padding_is_clamped_to_the_recording(self):
        self.assertEqual(pad_and_merge_ranges([(50, 950)], 100, 1000), [(0, 1000)])

    def test_overlapping_ranges_are_merged(self):
        ranges = [(1000, 2000), (2600, 3000)]
        self.assertEqual(pad_and_merge_ranges(ranges, 350, 5000), [(650, 3350)])

    def test_distant_ranges_stay_separate(self):
        ranges = [(1000, 2000), (4000, 4500)]
        self.assertEqual(
            pad_and_merge_ranges(ranges, 100, 5000), [(900, 2100), (3900, 4600)]
        )


class ProcessingTest(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.folder = temp_dir.name

    def path(self, name):
        return os.path.join(self.folder, name)

    def write_wav(self, audio):
        audio.export(self.path("in.wav"), format="wav").close()
        return self.path("in.wav")

    def test_audio_silence_is_removed(self):
        source = self.write_wav(tone(1000) + silence(2000) + tone(1000))
        remove_silence_from_audio(source, self.path("out.wav"), **PARAMETERS)
        # Two 1000 ms tones, each keeping 100 ms of padding next to the silence
        result = AudioSegment.from_wav(self.path("out.wav"))
        self.assertAlmostEqual(len(result), 2200, delta=30)

    def test_large_padding_does_not_lengthen_audio(self):
        source = self.write_wav(tone(1000) + silence(600) + tone(1000))
        remove_silence_from_audio(
            source, self.path("out.wav"),
            min_silence_len=500, silence_thresh=-35, padding=350,
        )
        self.assertEqual(len(AudioSegment.from_wav(self.path("out.wav"))), 2600)

    def test_silent_audio_is_reported(self):
        source = self.write_wav(silence(2000))
        with self.assertRaises(SilenceRemoverError):
            remove_silence_from_audio(source, self.path("out.wav"), **PARAMETERS)

    def test_video_silence_is_removed(self):
        for extension in (".mp4", ".mov", ".mkv"):
            with self.subTest(extension=extension):
                source, output = self.path("in" + extension), self.path("out" + extension)
                audio = tone(1000) + silence(2000) + tone(1000)
                samples = np.array(audio.get_array_of_samples()) / 32768
                samples = np.column_stack([samples, samples])
                clip = ColorClip((64, 64), color=(255, 0, 0), duration=4)
                clip = clip.with_audio(AudioArrayClip(samples, fps=44100))
                clip.write_videofile(
                    source, fps=25, codec="libx264", audio_codec="aac", logger=None
                )

                remove_silence_from_video(source, output, **PARAMETERS, logger=None)
                with VideoFileClip(output) as result:
                    self.assertAlmostEqual(result.duration, 2.2, delta=0.15)
                    self.assertIsNotNone(result.audio)

    def test_video_without_audio_is_reported(self):
        source = self.path("in.mp4")
        ColorClip((64, 64), color=(255, 0, 0), duration=1).write_videofile(
            source, fps=25, logger=None
        )
        with self.assertRaises(SilenceRemoverError):
            remove_silence_from_video(
                source, self.path("out.mp4"), **PARAMETERS, logger=None
            )

    def test_unique_path_skips_existing_files(self):
        source = self.write_wav(silence(10))
        self.assertEqual(unique_path(source), self.path("in_2.wav"))


if __name__ == "__main__":
    unittest.main()
