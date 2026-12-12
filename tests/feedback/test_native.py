import os

import pytest

from transcriber.feedback.native import quiet_native_initialization


def test_native_initialization_capture_restores_stderr_after_failure(capfd):
    with pytest.raises(RuntimeError), quiet_native_initialization():
        os.write(2, b"upstream initialization detail\n")
        raise RuntimeError("expected test failure")
    os.write(2, b"visible feedback\n")
    output = capfd.readouterr()
    assert "upstream initialization detail" not in output.err
    assert "visible feedback" in output.err
