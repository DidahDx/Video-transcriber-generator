from transcriber.captions.selection import ranked_tracks


def select_track(info, language):
    return next(ranked_tracks(info, language), None)


def formats(language="en", translated=False):
    suffix = "&tlang=en" if translated else ""
    return [
        {"ext": "json3", "url": f"https://www.youtube.com/api/timedtext?lang={language}{suffix}"}
    ]


def test_non_asr_caption_track_is_preferred():
    info = {"subtitles": {"en": formats()}, "automatic_captions": {"en": formats()}}
    assert select_track(info, "en").method == "youtube-captions"


def test_requested_language_does_not_silently_use_another_language():
    info = {"subtitles": {"fr": formats("fr")}, "automatic_captions": {"en": formats()}}
    assert select_track(info, "en").method == "youtube-auto-captions"
    assert select_track(info, "sw") is None


def test_translated_tracks_are_not_selected_as_original_captions():
    info = {"automatic_captions": {"en": formats("fr", translated=True)}}
    assert select_track(info, "en") is None


def test_native_automatic_track_precedes_unrequested_foreign_manual_track():
    info = {
        "language": "en",
        "subtitles": {"fr": formats("fr")},
        "automatic_captions": {"en": formats()},
    }
    assert select_track(info, None).language == "en"
