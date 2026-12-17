"""Explicit platform selection. Never discover third-party or file backends."""

import sys


def backend():
    if sys.platform == "darwin":
        from transcriber.providers import macos

        return macos
    if sys.platform == "win32":
        from transcriber.providers import windows

        return windows
    if sys.platform == "linux":
        from transcriber.providers import linux

        return linux
    raise RuntimeError("No supported system credential store")
