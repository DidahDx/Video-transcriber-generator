"""Start a single job with model downloads disabled before any Hub imports."""

import os


def run():
    os.environ["HF_HUB_OFFLINE"] = "1"
    from transcriber.agent.runner import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
