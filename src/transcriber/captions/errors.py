class CaptionUnavailable(Exception):
    """A fixed safe caption failure reason without upstream tokens or raw response bodies."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)
