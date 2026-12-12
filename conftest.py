from transcriber.transcription.constants import DEFAULT_MODEL


def pytest_addoption(parser):
    group = parser.getgroup("actual audio reference tests")
    group.addoption(
        "--reference-artifacts",
        type=str,
        help="Evaluate saved generated ASR artifacts without network or fresh inference",
    )
    group.addoption(
        "--run-live-audio",
        action="store_true",
        help="Download and transcribe both user-supplied YouTube reference videos",
    )
    group.addoption(
        "--audio-test-model", default=DEFAULT_MODEL, help="Whisper model for actual audio tests"
    )
    group.addoption(
        "--audio-test-vad",
        choices=("on", "off", "both"),
        default="both",
        help="Evaluate speech filtering on, off, or compare both",
    )
