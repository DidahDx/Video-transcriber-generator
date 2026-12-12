from transcriber.diagnostics.messages import ErrorMessage


class TranscriptionError(Exception):
    """A safe, actionable failure; raw upstream exception text stays private."""

    def __init__(self, message: ErrorMessage):
        super().__init__(message.summary)
        self.message = message
