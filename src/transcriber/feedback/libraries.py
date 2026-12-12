import logging

import ctranslate2
import onnxruntime
from huggingface_hub.utils import disable_progress_bars
from huggingface_hub.utils.logging import set_verbosity_error

from transcriber.feedback.constants import ONNX_ERROR_LOG_LEVEL


def suppress_library_feedback() -> None:
    """Keep CLI feedback in one channel, including newline-delimited JSON mode."""
    disable_progress_bars()
    set_verbosity_error()
    ctranslate2.set_log_level(logging.ERROR)
    onnxruntime.set_default_logger_severity(ONNX_ERROR_LOG_LEVEL)
    onnxruntime.disable_telemetry_events()
