"""Start a single job with model downloads disabled before any Hub imports."""

import os
import sys

from transcriber.credentials import discard_provider_keys


def run():
    discard_provider_keys()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from transcriber.agent.runner import main
    from transcriber.cli import providers

    if sys.argv[1:2] == [providers.COMMAND]:
        return providers.run(sys.argv[2:], status_only=True)

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
