class CaptionUnavailable(Exception):
    """A fixed safe fallback reason, with no upstream tokens or raw response body."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)
