import wave
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from transcriber.audio.constants import (
    ENHANCEMENT_BLOCK_FRAMES,
    PCM_CHANNELS,
    PCM_DTYPE,
    PCM_FORMAT,
    PCM_LAYOUT,
    PCM_SAMPLE_WIDTH,
    RUMBLE_CUTOFF_HZ,
    RUMBLE_FILTER_POLES,
    SAMPLE_RATE,
)
from transcriber.audio.statistics import SignalStatistics
from transcriber.diagnostics.messages import AUDIO_ENHANCEMENT_FAILED
from transcriber.errors import TranscriptionError

TIME_BASE = Fraction(1, SAMPLE_RATE)


def rumble_filter() -> av.filter.Graph:
    graph = av.filter.Graph()
    source = graph.add_abuffer(
        sample_rate=SAMPLE_RATE, format=PCM_FORMAT, layout=PCM_LAYOUT, time_base=TIME_BASE
    )
    highpass = graph.add("highpass", f"f={RUMBLE_CUTOFF_HZ}:p={RUMBLE_FILTER_POLES}")
    output_format = graph.add("aformat", f"sample_fmts={PCM_FORMAT}")
    graph.link_nodes(source, highpass, output_format, graph.add("abuffersink")).configure()
    return graph


def drain_filter(graph: av.filter.Graph):
    while True:
        try:
            yield graph.pull()
        except (av.error.BlockingIOError, av.error.EOFError):
            return


def filtered_frames(source: wave.Wave_read):
    if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (
        PCM_CHANNELS,
        PCM_SAMPLE_WIDTH,
        SAMPLE_RATE,
    ):
        raise TranscriptionError(AUDIO_ENHANCEMENT_FAILED)
    graph = rumble_filter()
    for offset in range(0, source.getnframes(), ENHANCEMENT_BLOCK_FRAMES):
        block = source.readframes(ENHANCEMENT_BLOCK_FRAMES)
        samples = np.frombuffer(block, dtype=PCM_DTYPE).astype(np.int16, copy=False)
        frame = av.AudioFrame.from_ndarray(samples.reshape(1, -1), PCM_FORMAT, PCM_LAYOUT)
        frame.sample_rate, frame.time_base, frame.pts = SAMPLE_RATE, TIME_BASE, offset
        graph.push(frame)
        yield from drain_filter(graph)
    graph.push(None)
    yield from drain_filter(graph)


def filter_rumble(source_path: Path, destination: Path) -> dict:
    """Filter normalized PCM without cutting, inserting, or shifting sample positions."""
    stats = SignalStatistics()
    try:
        with (
            wave.open(str(source_path), "rb") as source,
            wave.open(str(destination), "wb") as output,
        ):
            output.setnchannels(PCM_CHANNELS)
            output.setsampwidth(PCM_SAMPLE_WIDTH)
            output.setframerate(SAMPLE_RATE)
            for frame in filtered_frames(source):
                if frame.pts is None or frame.time_base is None:
                    raise TranscriptionError(AUDIO_ENHANCEMENT_FAILED)
                if frame.pts * frame.time_base != stats.samples * TIME_BASE:
                    raise TranscriptionError(AUDIO_ENHANCEMENT_FAILED)
                values = frame.to_ndarray().reshape(-1)
                stats.observe(values)
                output.writeframesraw(values.astype(PCM_DTYPE, copy=False).tobytes())
            if stats.samples != source.getnframes() or not stats.samples:
                raise TranscriptionError(AUDIO_ENHANCEMENT_FAILED)
    except (OSError, ValueError, EOFError, wave.Error, av.FFmpegError) as exc:
        raise TranscriptionError(AUDIO_ENHANCEMENT_FAILED) from exc
    return {
        "preset": "reduce_rumble",
        "filter": "ffmpeg_highpass",
        "cutoff_hz": RUMBLE_CUTOFF_HZ,
        "poles": RUMBLE_FILTER_POLES,
        "libavfilter_version": ".".join(map(str, av.library_versions["libavfilter"])),
        "signal": {**stats.metadata(), "signal_statistics_basis": "rumble_filtered_mono_16khz_pcm"},
    }
