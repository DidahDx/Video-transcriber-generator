import re
from datetime import UTC, datetime

from transcriber.exporting.naming import RunIdentity, filename_component, output_name

RUN_DATE = datetime(2026, 12, 12, 14, 5, 6, tzinfo=UTC)
RUN_ID = "0123456789abcdef0123456789abcdef"


def test_youtube_name_preserves_case_sensitive_id():
    name = output_name(RunIdentity(RUN_DATE, RUN_ID), {"provider": "youtube", "id": "M403FJRHH34"})
    assert name == "transcript_20261212T140506Z_youtube_M403FJRHH34_audio-asr_r0123456789ab"


def test_twitch_and_local_source_names():
    run = RunIdentity(RUN_DATE, RUN_ID)
    assert "_twitch_123456_" in output_name(run, {"provider": "twitch", "id": "123456"})
    assert "_local_my-recording_" in output_name(run, {"provider": "local", "id": "my recording"})


def test_same_clock_second_can_produce_distinct_runs():
    source = {"provider": "local", "id": "recording"}
    first = output_name(RunIdentity(RUN_DATE, RUN_ID), source)
    second = output_name(RunIdentity(RUN_DATE, "abcdef0123456789abcdef0123456789"), source)
    assert first != second


def test_labels_are_added_without_removing_timestamp_or_source():
    result = output_name(
        RunIdentity(RUN_DATE, RUN_ID),
        {"provider": "youtube", "id": "Ab_C-d"},
        label="../My interview: take 2",
    )
    assert "_youtube_Ab_C-d_audio-asr_My-interview-take-2_" in result
    assert re.fullmatch(r"[A-Za-z0-9_-]+", result)


def test_long_and_non_ascii_names_remain_bounded_and_distinguishable():
    assert len(filename_component("a" * 1000, 96)) == 96
    assert filename_component("a" * 1000, 96) != filename_component("a" * 999 + "b", 96)
    assert filename_component("日本語", 96).startswith("media-")
    assert filename_component("日本語", 96) != filename_component("中文", 96)


def test_run_metadata_keeps_full_id_and_utc_time():
    data = RunIdentity(RUN_DATE, RUN_ID).metadata("transcript_name", "interview")
    assert data["id"] == RUN_ID
    assert data["started_at"] == "2026-12-12T14:05:06Z"
    assert data["label"] == "interview"
