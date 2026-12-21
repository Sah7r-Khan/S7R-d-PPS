#!/usr/bin/env python3
"""
Entry point for S7R-d[PPS] desktop client with conditional first-run splash.
Run with: python -m src.app
"""

import logging
import os
import sys
from pathlib import Path
import threading

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.logger import setup_logging
from core.config import ConfigManager
from ui.main_window import S7RdControlCenter
from ui.splash_screen import SplashScreen
import tkinter as tk

LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "app.log"


def main():
    setup_logging(log_path=LOG_FILE)
    logger = logging.getLogger("s7rd")
    logger.info("Starting S7R-d[PPS] application (with splash)")

    config = ConfigManager()

    show_splash = bool(config.get("show_splash", True))

    if show_splash:
        root = tk.Tk()
        root.withdraw()
        splash_done = threading.Event()

        def splash_closed():
            splash_done.set()
            try:
                root.quit()
            except Exception:
                pass

        splash = SplashScreen(root, duration=2.2, on_close=splash_closed)
        try:
            root.mainloop()
        except Exception:
            logger.exception("Splash mainloop error")
        splash_done.wait(timeout=5.0)
        try:
            config.set("show_splash", False)
        except Exception:
            logger.exception("Failed to persist splash flag")

    try:
        app = S7RdControlCenter(config=config)
        app.mainloop()
    except Exception as e:
        logger.exception("Unhandled exception in main: %s", e)
    finally:
        logger.info("Application exiting")


if __name__ == "__main__":
    main()
