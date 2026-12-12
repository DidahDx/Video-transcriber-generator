"""Exercise real decoding and inference on a sparse one- or four-hour recording."""

import argparse
import hashlib
import json
import os
import resource
import subprocess
import sys
import tempfile
import time
import wave
from contextlib import suppress
from pathlib import Path

from tests.reference_audio.metrics import edit_distance
from tests.reference_audio.references import normalized_tokens
from transcriber.exporting.verify import verify_bundle

SECONDS_PER_HOUR = 3600
SILENCE_BLOCK_SECONDS = 30
FIRST_SPEECH_SECONDS = 115
BOUNDARY_MARGIN_SECONDS = 5
DISK_SAMPLE_SECONDS = 0.1
KIB = 1024
PUBLIC_REFERENCE = Path(__file__).with_name("public_speech.json")


def make_long_wav(source: Path, destination: Path, duration: int) -> list[int]:
    with wave.open(str(source), "rb") as audio:
        params = audio.getparams()
        speech = audio.readframes(params.nframes)
    samples = params.framerate
    positions = [
        FIRST_SPEECH_SECONDS,
        duration // 2 - BOUNDARY_MARGIN_SECONDS,
        duration - (params.nframes // samples + BOUNDARY_MARGIN_SECONDS),
    ]
    block_frames = samples * SILENCE_BLOCK_SECONDS
    silence = bytes(block_frames * params.sampwidth * params.nchannels)
    position = 0
    with wave.open(str(destination), "wb") as out:
        out.setparams(params)
        for stop in [*positions, duration]:
            remaining = stop * samples - position
            while remaining:
                frames = min(remaining, block_frames)
                out.writeframesraw(silence[: frames * params.sampwidth * params.nchannels])
                remaining -= frames
            position = stop * samples
            if stop != duration:
                out.writeframesraw(speech)
                position += params.nframes
    return positions


def measure(arguments: list[str], work: Path) -> tuple[Path, dict]:
    started = time.monotonic()
    peak_prepared = 0
    with subprocess.Popen(
        arguments,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "HF_HUB_OFFLINE": "1"},
    ) as child:
        while child.poll() is None:
            for candidate in work.glob("*/*.wav"):
                with suppress(FileNotFoundError):
                    peak_prepared = max(peak_prepared, candidate.stat().st_size)
            time.sleep(DISK_SAMPLE_SECONDS)
        stdout, stderr = child.communicate()
        if child.returncode:
            raise RuntimeError(stderr)
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return Path(stdout.strip()), {
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "child_peak_rss_bytes": rss if sys.platform == "darwin" else rss * KIB,
        "sampled_peak_prepared_wav_bytes": peak_prepared,
    }


def measure_words(transcript: dict, positions: list[int], expected_text: str) -> list[dict]:
    expected = normalized_tokens(expected_text)
    words = [word for segment in transcript["segments"] for word in segment["words"]]
    report = []
    for index, position in enumerate(positions):
        start = (positions[index - 1] + position) / 2 if index else 0
        stop = (positions[index + 1] + position) / 2 if index + 1 < len(positions) else float("inf")
        owned = [word for word in words if start <= word["start"] < stop]
        observed = normalized_tokens(" ".join(word["text"] for word in owned))
        report.append(
            {
                "source_position_seconds": position,
                "recognized_words": len(observed),
                "word_errors": edit_distance(expected, observed),
                "first_word_seconds": owned[0]["start"] if owned else None,
            }
        )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("speech_wav", type=Path, help="The public CI speech sample")
    parser.add_argument("--hours", type=int, choices=(1, 4), required=True)
    args = parser.parse_args()
    reference = json.loads(PUBLIC_REFERENCE.read_text(encoding="utf-8"))
    with args.speech_wav.open("rb") as incoming:
        if hashlib.file_digest(incoming, "sha256").hexdigest() != reference["source_sha256"]:
            parser.error("The speech WAV must match the public CI fixture hash.")
    with tempfile.TemporaryDirectory(prefix="transcriber-long-") as directory:
        folder = Path(directory)
        media = folder / "sparse.wav"
        work = folder / "work"
        positions = make_long_wav(args.speech_wav, media, args.hours * SECONDS_PER_HOUR)
        command = [
            sys.executable,
            "-m",
            "transcriber",
            str(media),
            "--language",
            "en",
            "--model",
            "small",
            "--model-revision",
            reference["model_revision"],
            "--formats",
            "json",
            "--progress",
            "none",
            "--work-dir",
            str(work),
            "--output-dir",
            str(folder),
        ]
        path, measurements = measure(command, work)
        verify_bundle(path.with_suffix(".manifest"), ["json"])
        transcript = json.loads(path.read_text(encoding="utf-8"))
        words = measure_words(transcript, positions, reference["text"])
        assert transcript["audio"]["duration_seconds"] == args.hours * SECONDS_PER_HOUR
        assert all(row["recognized_words"] > 0 for row in words)
        assert all(
            abs(row["first_word_seconds"] - row["source_position_seconds"])
            <= BOUNDARY_MARGIN_SECONDS
            for row in words
        )
        assert not list(work.iterdir())
        print(json.dumps({"hours": args.hours, **measurements, "speech_blocks": words}, indent=2))


if __name__ == "__main__":
    main()
