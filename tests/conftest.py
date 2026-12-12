import wave

import numpy as np
import pytest

from transcriber.feedback.reporter import ProgressReporter
from transcriber.transcripts.models import Segment, Transcript, Word

TEST_SAMPLE_RATE = 16000


@pytest.fixture
def feedback():
    return ProgressReporter("none")


@pytest.fixture
def wav_file(tmp_path):
    path = tmp_path / "speech with spaces.wav"
    samples = np.zeros(TEST_SAMPLE_RATE * 3, dtype="<i2")
    tone = np.sin(np.arange(TEST_SAMPLE_RATE) * 2 * np.pi * 440 / TEST_SAMPLE_RATE)
    samples[TEST_SAMPLE_RATE : TEST_SAMPLE_RATE * 2] = (tone * 10000).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(TEST_SAMPLE_RATE)
        output.writeframes(samples.tobytes())
    return path


@pytest.fixture
def transcript():
    return Transcript(
        source={"type": "local"},
        audio={"duration_seconds": 3700.0},
        engine={"name": "test"},
        language="en",
        language_probability=1.0,
        segments=[
            Segment(1.0, 2.0, "Hello world.", [Word(" Hello", 1, 1.4), Word(" world.", 1.5, 2)]),
            Segment(
                3601.0,
                3602.0,
                "After a long silence.",
                [
                    Word(" After", 3601, 3601.1),
                    Word(" a", 3601.1, 3601.2),
                    Word(" long", 3601.2, 3601.5),
                    Word(" silence.", 3601.5, 3602),
                ],
            ),
        ],
    )
