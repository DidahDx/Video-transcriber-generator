"""Start a single job with model downloads disabled before any Hub imports."""

import os

from transcriber.credentials import discard_provider_keys


def run():
    discard_provider_keys()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from transcriber.agent.runner import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
