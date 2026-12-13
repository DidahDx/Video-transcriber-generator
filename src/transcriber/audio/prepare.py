import wave
from dataclasses import dataclass
from pathlib import Path

import av

from transcriber.audio.constants import (
    ALLOWED_MEDIA_DEMUXERS,
    ALLOWED_MEDIA_PROTOCOLS,
    CONTAINER_DURATION_TOLERANCE_SECONDS,
    HLS_CLOCK_RECONSTRUCTED_WARNING,
    MPEGTS_DEMUXER,
    PCM_CHANNELS,
    PCM_FORMAT,
    PCM_LAYOUT,
    PCM_SAMPLE_WIDTH,
    SAMPLE_RATE,
    SECONDS_ROUND_DIGITS,
)
from transcriber.audio.timeline import TimelineWriter
from transcriber.diagnostics.messages import (
    DECODE_FAILED,
    DURATION_LIMIT,
    EMPTY_AUDIO,
    NO_AUDIO,
    TRACK_MISSING,
)
from transcriber.errors import TranscriptionError


@dataclass(frozen=True)
class AudioPCM:
    sample_rate: int = SAMPLE_RATE
    layout: str = PCM_LAYOUT
    channels: int = PCM_CHANNELS


RECOGNITION_PCM = AudioPCM()


def select_audio_stream(container, stream_index: int, max_duration: float):
    streams = list(container.streams.audio)
    if not streams:
        raise TranscriptionError(NO_AUDIO)
    if not 0 <= stream_index < len(streams):
        raise TranscriptionError(TRACK_MISSING)
    if (
        container.duration
        and container.duration / av.time_base > max_duration + CONTAINER_DURATION_TOLERANCE_SECONDS
    ):
        raise TranscriptionError(DURATION_LIMIT)
    return streams[stream_index]


def stream_metadata(container, stream, stream_index: int) -> dict:
    return {
        "selected_audio_track": stream_index,
        "audio_track_count": len(container.streams.audio),
        "codec": stream.codec_context.name,
        "original_sample_rate": stream.codec_context.sample_rate,
        "original_channels": stream.codec_context.channels,
        "track_language": stream.metadata.get("language"),
        "container_start_seconds": (container.start_time or 0) / av.time_base,
        "analysis_sample_rate": SAMPLE_RATE,
        "analysis_channels": PCM_CHANNELS,
        "timing": "container_playback_timeline",
    }


def decode_selected_stream(
    container,
    stream,
    destination: Path,
    origin: float,
    max_duration: float,
    progress,
    hls_playback_duration: float | None,
    pcm: AudioPCM,
):
    resampler = av.AudioResampler(format=PCM_FORMAT, layout=pcm.layout, rate=pcm.sample_rate)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(pcm.channels)
        output.setsampwidth(PCM_SAMPLE_WIDTH)
        output.setframerate(pcm.sample_rate)
        writer = TimelineWriter(
            output,
            origin,
            max_duration,
            hls_playback_duration=hls_playback_duration,
            sample_rate=pcm.sample_rate,
            channels=pcm.channels,
        )
        for frame in container.decode(stream):
            for converted in resampler.resample(frame):
                writer.consume(converted)
            total = container.duration / av.time_base if container.duration else None
            progress.update(
                "decoding",
                "Decoding and analyzing audio…",
                writer.statistics.samples / pcm.sample_rate,
                total,
                "audio_seconds",
            )
        for converted in resampler.resample(None):
            writer.consume(converted)
    if not writer.statistics.samples:
        raise TranscriptionError(EMPTY_AUDIO)
    writer.validate_hls_duration()
    return writer


def prepare_audio(
    source: Path,
    destination: Path,
    stream_index: int,
    max_duration: float,
    progress,
    *,
    hls_playback_duration: float | None = None,
    pcm: AudioPCM = RECOGNITION_PCM,
):
    progress.update("decoding", "Decoding and analyzing audio…")
    try:
        with av.open(
            str(source),
            options={
                "protocol_whitelist": ",".join(ALLOWED_MEDIA_PROTOCOLS),
                "format_whitelist": ",".join(ALLOWED_MEDIA_DEMUXERS),
            },
        ) as container:
            stream = select_audio_stream(container, stream_index, max_duration)
            metadata = stream_metadata(container, stream, stream_index)
            writer = decode_selected_stream(
                container,
                stream,
                destination,
                metadata["container_start_seconds"],
                max_duration,
                progress,
                hls_playback_duration if container.format.name == MPEGTS_DEMUXER else None,
                pcm,
            )
    except av.error.FFmpegError as exc:
        raise TranscriptionError(DECODE_FAILED) from exc
    if pcm == RECOGNITION_PCM:
        metadata.update(writer.statistics.metadata())
    metadata.update(analysis_sample_rate=pcm.sample_rate, analysis_channels=pcm.channels)
    metadata.update(
        inserted_timeline_gap_seconds=round(
            writer.gap_samples / pcm.sample_rate, SECONDS_ROUND_DIGITS
        ),
        warnings=writer.warnings,
    )
    if writer.clock_resets:
        metadata["timing"] = "twitch_hls_reconstructed_playback_timeline"
        metadata["timestamp_discontinuities"] = writer.clock_resets
        metadata["warnings"].append(HLS_CLOCK_RECONSTRUCTED_WARNING)
    return metadata
