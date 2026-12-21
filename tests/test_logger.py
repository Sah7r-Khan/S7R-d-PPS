import logging
from pathlib import Path
from core.logger import setup_logging


def test_setup_logging_creates_file(tmp_path):
    log_file = tmp_path / "test.log"
    setup_logging(log_file, level=logging.DEBUG)
    logger = logging.getLogger("s7rd")
    logger.debug("testing log write")
    for h in logger.handlers:
        h.flush()
    assert log_file.exists()
    content = log_file.read_text(encoding="utf-8")
    assert "testing log write" in content
