"""Start the local transcription website using the shared launcher."""

import sys

from start import main

if __name__ == "__main__":
    raise SystemExit(main(["--web", *sys.argv[1:]]))
