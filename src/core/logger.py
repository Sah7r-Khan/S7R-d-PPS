"""
Logging setup for S7R-d[PPS].
Wraps Python logging and configures file + console handlers.
"""

import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logging(log_path: Path, level=logging.INFO):
    logger = logging.getLogger("s7rd")
    logger.setLevel(level)
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")

    # Console
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # Rotating file
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = RotatingFileHandler(
        log_path, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Silence some verbose third-party logs
    logging.getLogger("urllib3").setLevel(logging.WARNING)
