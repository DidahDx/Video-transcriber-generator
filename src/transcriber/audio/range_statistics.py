import wave

import numpy as np

from transcriber.audio.constants import PCM_DTYPE, PCM_SAMPLE_WIDTH, SAMPLE_RATE
from transcriber.audio.statistics import SignalStatistics, analysis_signal
from transcriber.diagnostics.messages import DECODE_FAILED
from transcriber.errors import TranscriptionError

RANGE_STATISTICS_BLOCK_SECONDS = 1


def report_selected_audio(prepared: wave.Wave_read, metadata: dict, start: int, end: int) -> dict:
    stats = SignalStatistics()
    prepared.setpos(start)
    block_size = RANGE_STATISTICS_BLOCK_SECONDS * SAMPLE_RATE
    for offset in range(start, end, block_size):
        count = min(end - offset, block_size)
        block = prepared.readframes(count)
        if len(block) != count * PCM_SAMPLE_WIDTH:
            raise TranscriptionError(DECODE_FAILED)
        stats.observe(np.frombuffer(block, dtype=PCM_DTYPE))
    signal = stats.metadata()
    signal["signal_statistics_basis"] = analysis_signal(metadata).get(
        "signal_statistics_basis", signal["signal_statistics_basis"]
    )
    return {
        **metadata,
        "transcription_range": {
            "start_seconds": start / SAMPLE_RATE,
            "end_seconds": end / SAMPLE_RATE,
        },
        "selected_signal": {
            **signal,
            "low_level_block_seconds": RANGE_STATISTICS_BLOCK_SECONDS,
        },
    }
