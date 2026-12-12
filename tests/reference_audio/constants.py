from pathlib import Path

REFERENCE_DIRECTORY = Path(__file__).resolve().parents[1] / "fixtures" / "references"
CASE_MANIFEST = REFERENCE_DIRECTORY / "cases.json"
REPORT_DIRECTORY = Path("test-results/reference-audio")
ANCHOR_BEFORE_SECONDS = 6
ANCHOR_AFTER_SECONDS = 12
MIN_ANCHOR_TOKEN_RECALL = 0.7
REFERENCE_LINE_PATTERN = r"^\[(\d+(?::[0-5]\d){1,2})\]\s*(.*)$"
ANNOTATION_PATTERN = r"\[[^\]]*\]"
VAD_MODES = {"on": True, "off": False}
