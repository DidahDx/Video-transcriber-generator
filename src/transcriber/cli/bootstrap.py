from transcriber.feedback.native import quiet_native_initialization


def prepare_runtime():
    with quiet_native_initialization():
        from transcriber.cli.pipeline import run_job
        from transcriber.feedback.libraries import suppress_library_feedback

        suppress_library_feedback()
    return run_job
