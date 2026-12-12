import os
import sys
import tempfile
from contextlib import contextmanager

from transcriber.feedback.constants import NATIVE_STDERR_DESCRIPTOR


@contextmanager
def quiet_native_initialization():
    """Capture native import-time chatter before providers expose logging controls.

    Used only for initialization in this single-job CLI, never around progress or
    inference. Captured diagnostics are temporary and never exported as user errors.
    """
    descriptor = NATIVE_STDERR_DESCRIPTOR
    sys.stderr.flush()
    saved_descriptor = os.dup(descriptor)
    try:
        with tempfile.TemporaryFile() as capture:
            os.dup2(capture.fileno(), descriptor)
            try:
                yield
            finally:
                sys.stderr.flush()
                os.dup2(saved_descriptor, descriptor)
    finally:
        os.close(saved_descriptor)
