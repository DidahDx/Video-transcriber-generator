from transcriber.ingestion.extraction_errors import classify_message


class PrivateExtractorLogger:
    """Retain only a classified safe hint; never retain or echo raw upstream text."""

    def __init__(self):
        self.hint = None

    def debug(self, message):
        pass

    def warning(self, message):
        self.hint = classify_message(message) or self.hint

    def error(self, message):
        self.hint = classify_message(message) or self.hint
