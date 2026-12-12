import wave

from transcriber.audio.range_statistics import report_selected_audio


def test_selected_signal_preserves_whole_track_scope(tmp_path):
    path = tmp_path / "selected.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(32000) + bytes.fromhex("0010") * 16000)
    with wave.open(str(path), "rb") as audio:
        result = report_selected_audio(audio, {"digitally_silent": False}, 0, 16000)
    assert result["digitally_silent"] is False
    assert result["selected_signal"]["digitally_silent"] is True
    assert result["selected_signal"]["duration_seconds"] == 1
    assert result["transcription_range"] == {"start_seconds": 0, "end_seconds": 1}
