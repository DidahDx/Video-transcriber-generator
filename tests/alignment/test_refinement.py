import numpy as np

from transcriber.alignment import service
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Segment, Transcript, Word


def test_refinement_preserves_text_and_keeps_native_timing_for_unmatched_segments(
    wav_file, feedback, monkeypatch
):
    original = Word(" 12", 1.5, 1.9)
    source = Transcript(
        {},
        {"duration_seconds": 3, "warnings": [], "rms_dbfs": -20},
        {"forced_alignment": False},
        "en",
        1.0,
        [Segment(1, 1.5, "A!", [Word("A!", 1.1, 1.3)]), Segment(1.5, 2, "12", [original])],
    )

    class Model:
        vocab = {"<pad>": 0, "|": 1, "A": 2}

        def emissions(self, audio, selected):
            scores = np.log(np.array([[0.96, 0.02, 0.02], [0.02, 0.02, 0.96]]))
            return scores, np.array([selected.start + 200, selected.start + 520])

    monkeypatch.setattr(service, "load_acoustic_model", lambda cache: Model())
    result = service.refine_asr_timings(source, wav_file, RecognitionSettings(), feedback)
    assert [segment.text for segment in result.segments] == ["A!", "12"]
    assert result.segments[0].timing_method == "wav2vec2_ctc_forced_alignment"
    assert result.segments[1].words == [original]
    assert result.engine["forced_alignment"] is True
    assert result.alignment["aligned"] == 1
    assert result.warnings == [service.ASR_ALIGNMENT_PARTIAL]
