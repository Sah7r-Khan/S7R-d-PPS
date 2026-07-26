# create_s7rd_project.ps1
# Generates the S7R-d-PPS project tree, initializes git, and zips the project.
# Run in an empty directory. Requires PowerShell and Git on PATH.

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-FileUtf8($path, $content) {
    $dir = Split-Path $path -Parent
    if ($dir -and -not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $content | Out-File -FilePath $path -Encoding utf8 -Force
    Write-Host "Wrote $path"
}

Write-Host "Starting project generation..."

# Top-level files
Write-FileUtf8 ".gitignore" @'
# Python
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.pyc
*.pdb
venv/
.env
.env.*
.venv/
instance/
build/
dist/
*.egg-info/
pip-wheel-metadata/

# Virtual environment folders
env/
venv/

# Mac, Windows
.DS_Store
Thumbs.db

# IDEs
.vscode/
.idea/
*.sublime-project
*.sublime-workspace

# PyInstaller
*.spec

# Logs and runtime files
*.log
logs/
.coverage
coverage.xml
htmlcov/

# Data, downloads, binaries
assets/icons/*.png
assets/icons/*.ico
assets/*.db
downloads/

# GitHub Actions caches
.github/.cache/

# Local packaging
dist/
wheelhouse/
'@

Write-FileUtf8 "LICENSE" @'
MIT License

Copyright (c) 2026 Sah7r-Khan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
'@

Write-FileUtf8 "README.md" @'
# S7R-d[PPS] â€” Phone â€¢ PC â€¢ Screen Control Center

S7R-d[PPS] is a cross-platform desktop application for managing Android devices (ADB) with advanced telemetry, screen mirroring, audio capture, file management, firmware/permissions tooling, and an optional Premium Tools service for firmware/repair workflows.

This repository contains:
- A modular Python/Tkinter desktop client (src/)
- Mock Premium server (mock_server/) for safe testing
- Assets and branding (assets/)
- Documentation (docs/)
- CI workflows (.github/)

Important
- The default development branch is `development`. Do NOT push to `main` or `stable` directly.
- The mock Premium server is for testing only; it does not perform real firmware flashing.

Quickstart (local)
1. Create and activate a Python virtual environment:
   - python3 -m venv .venv
   - source .venv/bin/activate  (Windows: .venv\Scripts\activate)

2. Install dependencies:
   - pip install -r requirements.txt

3. Run mock premium server (optional):
   - cd mock_server
   - FLASK_APP=app.py FLASK_ENV=development flask run

4. Start the app:
   - python -m src.app

See docs/INSTALL.md for full instructions.

License: MIT
Author: Sah7r-Khan
'@

Write-FileUtf8 "requirements.txt" @'
# Core runtime
pillow>=9.0.0
requests>=2.28.0
psutil>=5.9.0
flask>=2.0.0
pyyaml>=6.0
python-dotenv>=1.0

# Optional / recommended
opencv-python>=4.6.0
pytest>=7.0.0
black
ruff
'@

Write-FileUtf8 "DEVELOPMENT.md" @'
# Development workflow â€” S7R-d-PPS

Branching
- Primary development branch: `development`
- Releases are merged into `main` only after CI and code review.
- Create feature branches: `feature/<short-desc>`.

Commits and PRs
- Follow conventional commits style: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`.
- Add tests for new features and update docs.

Environment
- Use a virtualenv and install requirements.txt.
- Use tools: `black`, `ruff` for formatting and linting.

Testing
- Run tests with pytest: `pytest tests/`

Packaging
- Use `pyproject.toml` and `setup.cfg` (included).
- For local builds: `python -m build` then `pip install dist/*.whl`.

Security
- Do NOT commit secrets. Use .env for local configuration and GitHub Secrets for CI.

Code ownership
- All changes must include docstrings and follow PEP8 and project coding standards.
'@

Write-FileUtf8 "pyproject.toml" @'
[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"
'@

Write-FileUtf8 "setup.cfg" @'
[metadata]
name = s7rd-pps
version = 0.1.0
description = S7R-d[PPS] - Phone â€¢ PC â€¢ Screen Control Center
long_description = file: README.md
long_description_content_type = text/markdown
author = Sah7r-Khan

[options]
packages = find:
install_requires =
    -r requirements.txt

[tool:pytest]
addopts = -q
'@

# Create src files
Write-Host "Creating src tree..."
# core/logger.py
Write-FileUtf8 "src/core/logger.py" @'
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
    fh = RotatingFileHandler(log_path, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Silence some verbose third-party logs
    logging.getLogger("urllib3").setLevel(logging.WARNING)
'@

# core/adb.py
Write-FileUtf8 "src/core/adb.py" @'
"""
Minimal AdbBridge wrapper with both text and bytes helpers.
"""
import os
import re
import shutil
import subprocess
from typing import List, Tuple, Dict, Optional
from pathlib import Path

class AdbError(Exception):
    pass

APP_DIR = Path.home() / ".s7rd_control_center"
BIN_DIR = APP_DIR / "bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

class AdbBridge:
    def __init__(self, adb_path: Optional[str] = None):
        self.serial: Optional[str] = None
        self.adb_path = adb_path
        self.refresh_paths()

    def refresh_paths(self):
        self.adb_path = shutil.which("adb") or str(BIN_DIR / ("adb.exe" if os.name == "nt" else "adb"))
        if not os.path.exists(self.adb_path) and not shutil.which("adb"):
            self.adb_path = None

    def available(self) -> bool:
        return self.adb_path is not None and os.path.exists(self.adb_path)

    def run(self, args: List[str], timeout: int = 15) -> str:
        """Run adb command and return decoded text output."""
        if not self.available():
            raise AdbError("ADB binary not found.")
        cmd = [self.adb_path]
        if self.serial:
            cmd.extend(["-s", self.serial])
        cmd.extend(args)
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
            if res.returncode != 0:
                err = (res.stderr or res.stdout).strip()
                raise AdbError(f"ADB Error ({res.returncode}): {err}")
            return res.stdout
        except subprocess.TimeoutExpired:
            raise AdbError("ADB command timed out.")
        except Exception as e:
            raise AdbError(str(e))

    def run_bytes(self, args: List[str], timeout: int = 15) -> bytes:
        """Run adb command and return raw bytes."""
        if not self.available():
            raise AdbError("ADB binary not found.")
        cmd = [self.adb_path]
        if self.serial:
            cmd.extend(["-s", self.serial])
        cmd.extend(args)
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
            if res.returncode != 0:
                err = (res.stderr or res.stdout).decode(errors="ignore").strip()
                raise AdbError(f"ADB Error ({res.returncode}): {err}")
            return res.stdout
        except subprocess.TimeoutExpired:
            raise AdbError("ADB command timed out.")
        except Exception as e:
            raise AdbError(str(e))

    def list_devices(self) -> List[Tuple[str, str, str]]:
        out = self.run(["devices", "-l"])
        devices = []
        for line in out.strip().splitlines()[1:]:
            line = line.strip()
            if not line:
                continue
            parts = re.split(r'\s+', line)
            if len(parts) >= 2:
                serial = parts[0]
                state = parts[1]
                mode = "USB/Wi-Fi"
                if "product:" in line:
                    try:
                        mode = line.split("product:")[1].split()[0]
                    except Exception:
                        mode = "USB/Wi-Fi"
                devices.append((serial, state, mode))
        return devices

    def screenshot_bytes(self) -> Optional[bytes]:
        """Capture a screenshot as raw PNG bytes via adb (screencap -p)."""
        try:
            data = self.run_bytes(["shell", "screencap", "-p"], timeout=12)
            return data.replace(b"\r\r\n", b"\n")
        except AdbError:
            return None

    def get_sdk_int(self) -> int:
        try:
            res = self.run(["shell", "getprop", "ro.build.version.sdk"])
            return int(res.strip())
        except Exception:
            return 30

    def pull(self, remote: str, local: str):
        return self.run(["pull", remote, local], timeout=120)

    def push(self, local: str, remote: str):
        return self.run(["push", local, remote], timeout=120)
'@

# core/config.py
Write-FileUtf8 "src/core/config.py" @'
"""
Simple configuration manager for S7R-d[PPS].
Persists JSON config in APP_DIR/config.json and provides convenient get/set.
"""
import json
from pathlib import Path
from typing import Any, Dict

APP_DIR = Path.home() / ".s7rd_control_center"
CONFIG_FILE = APP_DIR / "config.json"
APP_DIR.mkdir(parents=True, exist_ok=True)

DEFAULTS: Dict[str, Any] = {
    "show_splash": True,
    "last_device": None,
    "premium_base_url": "http://127.0.0.1:5000",
}

class ConfigManager:
    def __init__(self, path: Path = CONFIG_FILE):
        self.path = path
        self._data: Dict[str, Any] = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        for k, v in DEFAULTS.items():
            self._data.setdefault(k, v)

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any):
        self._data[key] = value
        self.save()

    def as_dict(self) -> Dict[str, Any]:
        return dict(self._data)
'@

# app.py (entry point)
Write-FileUtf8 "src/app.py" @'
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
'@

# audio/bridge.py
Write-FileUtf8 "src/audio/bridge.py" @'
"""
Improved AudioBridgeThread that connects to a local sndcpy port and forwards data to ffplay.
Ensures proper socket and process cleanup.
"""
import socket
import subprocess
import threading
import time
import logging
from typing import Optional

LOG = logging.getLogger("s7rd.audio")

class AudioBridgeThread(threading.Thread):
    """PC-side audio bridge (sndcpy fallback) using ffplay process."""

    def __init__(self, port: int):
        super().__init__(daemon=True)
        self.port = port
        self.running = True
        self.proc: Optional[subprocess.Popen] = None
        self._sock: Optional[socket.socket] = None

    def run(self):
        time.sleep(0.5)
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock = sock
            sock.settimeout(5.0)
            LOG.info("Connecting to sndcpy port at 127.0.0.1:%d", self.port)
            sock.connect(("127.0.0.1", self.port))

            cmd = [
                "ffplay", "-nodisp", "-ac", "2", "-ar", "48000",
                "-f", "s16le", "-probesize", "32", "-sync", "ext", "-"
            ]
            LOG.info("Starting ffplay with cmd: %s", " ".join(cmd))
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            while self.running and self.proc and self.proc.poll() is None:
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    continue
                except Exception:
                    break
                if not data:
                    break
                try:
                    if self.proc.stdin:
                        self.proc.stdin.write(data)
                        self.proc.stdin.flush()
                except Exception:
                    break
        except Exception as e:
            LOG.exception("Audio bridge error: %s", e)
        finally:
            self.stop()

    def stop(self):
        self.running = False
        try:
            if self._sock:
                try:
                    self._sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                self._sock.close()
                self._sock = None
        except Exception:
            LOG.debug("Socket close failed", exc_info=True)

        if self.proc:
            try:
                if self.proc.stdin:
                    try:
                        self.proc.stdin.close()
                    except Exception:
                        pass
                self.proc.terminate()
            except Exception:
                LOG.debug("ffplay terminate failed", exc_info=True)
            self.proc = None
        LOG.info("AudioBridge stopped")
'@

# premium client
Write-FileUtf8 "src/premium/client.py" @'
"""
Lightweight Premium service client stub.
"""
import requests
import logging
from typing import Optional, Dict, Any, List

LOG = logging.getLogger("s7rd.premium")

class PremiumClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def verify_license(self, license_key: str) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/license/verify"
        try:
            r = self.session.post(url, json={"license_key": license_key}, timeout=10)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            LOG.exception("License verify failed: %s", e)
            return {"valid": False, "error": str(e)}

    def list_firmwares(self, vendor: str, model: str) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/api/v1/devices/{vendor}/{model}/firmwares"
        try:
            r = self.session.get(url, timeout=10)
            r.raise_for_status()
            return r.json().get("firmwares", [])
        except Exception as e:
            LOG.exception("Firmware list failed: %s", e)
            return []

    def download_firmware(self, firmware_id: str, dest_path: str) -> bool:
        url = f"{self.base_url}/api/v1/firmware/{firmware_id}/download"
        try:
            with self.session.get(url, stream=True, timeout=30) as r:
                r.raise_for_status()
                with open(dest_path, "wb") as f:
                    for chunk in r.iter_content(8192):
                        if chunk:
                            f.write(chunk)
            return True
        except Exception as e:
            LOG.exception("Firmware download failed: %s", e)
            return False
'@

# UI files
Write-FileUtf8 "src/ui/splash_screen.py" @'
"""
Simple Tkinter splash screen with a small animation.
Used on first-run or regular startup before main window shows.
"""
import tkinter as tk
import time
from typing import Callable

BG = "#050816"
CARD = "#0b1220"
ACCENT = "#00E5FF"
TEXT = "#F8FAFC"

class SplashScreen(tk.Toplevel):
    def __init__(self, parent: tk.Tk, duration: float = 2.5, on_close: Callable = None):
        super().__init__(parent)
        self.parent = parent
        self.duration = duration
        self.on_close = on_close
        self.overrideredirect(True)
        self.configure(bg=BG)
        self._build_ui()
        self.center_window(560, 260)
        self.after(10, self._start_animation)

    def _build_ui(self):
        self.card = tk.Frame(self, bg=CARD, bd=0, relief="flat")
        self.card.place(relx=0.5, rely=0.5, anchor="center", width=520, height=200)

        canvas = tk.Canvas(self.card, width=120, height=120, bg=CARD, highlightthickness=0)
        canvas.place(x=24, y=40)
        canvas.create_rectangle(4,4,116,116, outline=ACCENT, width=3)
        canvas.create_line(18, 80, 54, 80, fill=ACCENT, width=6)
        canvas.create_line(72, 20, 72, 100, fill="#8B5CF6", width=6)
        canvas.create_line(72, 52, 104, 52, fill="#00FFA3", width=6)

        title = tk.Label(self.card, text="S7R-d [PPS]", bg=CARD, fg=TEXT, font=("Orbitron", 20, "bold"))
        title.place(x=160, y=48)
        subtitle = tk.Label(self.card, text="Phone â€¢ PC â€¢ Screen Control Center", bg=CARD, fg="#9CA3AF", font=("Inter", 11))
        subtitle.place(x=160, y=86)

        self.pbar = tk.Canvas(self.card, width=360, height=12, bg="#0b1220", highlightthickness=0)
        self.pbar.place(x=80, y=140)
        self._bar_rect = self.pbar.create_rectangle(0, 0, 0, 12, fill=ACCENT, width=0)

        self.status = tk.Label(self.card, text="Initializing...", bg=CARD, fg="#C7D2FE", font=("Inter", 9))
        self.status.place(x=160, y=160)

    def center_window(self, w: int, h: int):
        self.update_idletasks()
        ws = self.winfo_screenwidth()
        hs = self.winfo_screenheight()
        x = (ws // 2) - (w // 2)
        y = (hs // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _start_animation(self):
        steps = 100
        delay = self.duration / steps
        for i in range(1, steps + 1):
            frac = i / steps
            self.pbar.coords(self._bar_rect, 0, 0, int(360 * frac), 12)
            if i % 10 == 0:
                self.status.configure(text=f"Loading... {int(frac * 100)}%")
            self.update_idletasks()
            time.sleep(delay)
        try:
            if self.on_close:
                self.on_close()
        finally:
            self.destroy()
'@

# main_window.py (truncated for brevity; includes key methods)
Write-FileUtf8 "src/ui/main_window.py" @'
"""
Main UI window. Modular, with a Premium tab and improved audio handling.
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import logging
from pathlib import Path
import urllib.request
from core.adb import AdbBridge
from core.config import ConfigManager
from audio.bridge import AudioBridgeThread
from premium.client import PremiumClient

LOG = logging.getLogger("s7rd.ui")

BG_DARK = "#050816"
BG_CARD = "#111827"
ACCENT = "#00E5FF"
ACCENT2 = "#8B5CF6"
TEXT_MAIN = "#F8FAFC"
WARN = "#E0AF68"
OK = "#00FFA3"

APP_DIR = Path.home() / ".s7rd_control_center"
BIN_DIR = APP_DIR / "bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)
SNDCPY_APK_URL = "https://github.com/rom1v/sndcpy/releases/download/v1.1/sndcpy.apk"
SNDCPY_APK_NAME = "sndcpy.apk"
SNDCPY_PORT = 28472

try:
    from PIL import Image, ImageTk  # type: ignore
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

class S7RdControlCenter(tk.Tk):
    def __init__(self, config: ConfigManager = None):
        super().__init__()
        self.title("S7R-d [PPS] v6.0 â€” Control Center")
        self.geometry("1100x720")
        self.configure(bg=BG_DARK)

        self.config_mgr = config or ConfigManager()
        self.bridge = AdbBridge()
        self.audio_thread = None

        base_url = os.environ.get("S7RD_PREMIUM_URL") or self.config_mgr.get("premium_base_url")
        self.premium_client = PremiumClient(base_url)

        self._apply_styles()
        self._build_ui()
        self._telemetry_running = True
        threading.Thread(target=self._telemetry_loop, daemon=True).start()

    def _apply_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(".", background=BG_DARK, foreground=TEXT_MAIN, font=("Inter", 10))
        style.configure("TNotebook", background=BG_DARK)
        style.configure("TNotebook.Tab", padding=[12, 8], font=("Inter", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", ACCENT)])

    def _build_ui(self):
        header = tk.Frame(self, bg=BG_CARD, height=56)
        header.pack(fill="x", side="top")
        tk.Label(header, text="S7R-d [PPS]", bg=BG_CARD, fg=ACCENT, font=("Orbitron", 16, "bold")).pack(side="left", padx=12)
        self.sign_adb = tk.Label(header, text="ADB: CHECKING", bg=BG_CARD, fg=WARN)
        self.sign_adb.pack(side="right", padx=12)
        self.sign_target = tk.Label(header, text="TARGET: None", bg=BG_CARD, fg=ACCENT2)
        self.sign_target.pack(side="right", padx=12)

        main = tk.Frame(self, bg=BG_DARK)
        main.pack(fill="both", expand=True)

        sidebar = tk.Frame(main, bg=BG_CARD, width=180)
        sidebar.pack(side="left", fill="y")
        tk.Button(sidebar, text="Dashboard", bg=BG_CARD, fg=TEXT_MAIN, bd=0, command=lambda: self.tabs.select(0)).pack(fill="x", padx=8, pady=4)
        tk.Button(sidebar, text="Screen & Audio", bg=BG_CARD, fg=TEXT_MAIN, bd=0, command=lambda: self.tabs.select(1)).pack(fill="x", padx=8, pady=4)
        tk.Button(sidebar, text="Files", bg=BG_CARD, fg=TEXT_MAIN, bd=0, command=lambda: self.tabs.select(2)).pack(fill="x", padx=8, pady=4)
        tk.Button(sidebar, text="Premium", bg=BG_CARD, fg=TEXT_MAIN, bd=0, command=lambda: self.tabs.select(6)).pack(fill="x", padx=8, pady=4)

        content = tk.Frame(main, bg=BG_DARK)
        content.pack(side="right", fill="both", expand=True)

        self.tabs = ttk.Notebook(content)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)

        tab_dash = tk.Frame(self.tabs, bg=BG_DARK)
        tab_mirror = tk.Frame(self.tabs, bg=BG_DARK)
        tab_files = tk.Frame(self.tabs, bg=BG_DARK)
        tab_vault = tk.Frame(self.tabs, bg=BG_DARK)
        tab_apps = tk.Frame(self.tabs, bg=BG_DARK)
        tab_fw = tk.Frame(self.tabs, bg=BG_DARK)
        tab_premium = tk.Frame(self.tabs, bg=BG_DARK)

        self.tabs.add(tab_dash, text="Dashboard")
        self.tabs.add(tab_mirror, text="Screen & Audio")
        self.tabs.add(tab_files, text="File Explorer")
        self.tabs.add(tab_vault, text="Media Vault")
        self.tabs.add(tab_apps, text="Apps")
        self.tabs.add(tab_fw, text="Firmware")
        self.tabs.add(tab_premium, text="Premium")

        self._build_dashboard(tab_dash)
        self._build_mirror_audio(tab_mirror)
        self._build_premium(tab_premium)

        footer = tk.Frame(self, bg=BG_CARD, height=26)
        footer.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(footer, text="Ready.", bg=BG_CARD, fg=TEXT_MAIN)
        self.status_lbl.pack(side="left", padx=10)

        self.refresh_environment_ui()

    def _build_dashboard(self, parent):
        tk.Label(parent, text="Dashboard", bg=BG_DARK, fg=TEXT_MAIN, font=("Inter", 14, "bold")).pack(anchor="nw", padx=12, pady=12)
        dev_frame = tk.Frame(parent, bg=BG_CARD, padx=8, pady=8)
        dev_frame.pack(fill="x", padx=12, pady=8)
        self.dev_list = tk.Listbox(dev_frame, bg=BG_DARK, fg=TEXT_MAIN, height=4)
        self.dev_list.pack(fill="x", expand=True)
        tk.Button(dev_frame, text="Refresh", command=self._refresh_device_list).pack(side="right", padx=6)

    def _build_mirror_audio(self, parent):
        left = tk.Frame(parent, bg=BG_CARD, width=220)
        left.pack(side="left", fill="y", padx=10, pady=10)
        tk.Label(left, text="Audio Controls", bg=BG_CARD, fg=TEXT_MAIN).pack(pady=6)
        tk.Button(left, text="Start PC Audio", command=self._audio_setup_and_start).pack(fill="x", padx=8, pady=6)
        tk.Button(left, text="Stop Audio", command=self._audio_stop).pack(fill="x", padx=8, pady=6)
        self.audio_method_var = tk.StringVar(value="auto")
        tk.Radiobutton(left, text="Auto (best)", variable=self.audio_method_var, value="auto", bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", padx=8)
        tk.Radiobutton(left, text="Internal (Android 10+)", variable=self.audio_method_var, value="internal", bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", padx=8)
        tk.Radiobutton(left, text="Microphone (fallback)", variable=self.audio_method_var, value="mic", bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", padx=8)

        display = tk.LabelFrame(parent, text="Fallback Stream Canvas", bg=BG_DARK, fg=TEXT_MAIN)
        display.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        self.mirror_canvas = tk.Canvas(display, bg=BG_DARK, highlightthickness=0)
        self.mirror_canvas.pack(fill="both", expand=True)

    def _build_premium(self, parent):
        tk.Label(parent, text="Premium Tools", bg=BG_DARK, fg=ACCENT, font=("Inter", 14, "bold")).pack(anchor="nw", padx=12, pady=12)
        frame = tk.Frame(parent, bg=BG_CARD, padx=12, pady=12)
        frame.pack(fill="both", padx=12, pady=8)

        tk.Label(frame, text="License Key:", bg=BG_CARD, fg=TEXT_MAIN).grid(row=0, column=0, sticky="w")
        self.license_ent = tk.Entry(frame, bg="#0b1220", fg=TEXT_MAIN, width=36)
        self.license_ent.grid(row=0, column=1, sticky="w", padx=6)
        tk.Button(frame, text="Verify", command=self._premium_verify).grid(row=0, column=2, padx=6)

        self.premium_status_lbl = tk.Label(frame, text="Not verified", bg=BG_CARD, fg=WARN)
        self.premium_status_lbl.grid(row=1, column=0, columnspan=3, pady=(8, 0), sticky="w")

        tk.Button(frame, text="List Firmwares (mock)", command=self._premium_list_firmwares).grid(row=2, column=0, pady=8, sticky="w")

    def update_status(self, text: str):
        self.status_lbl.configure(text=text)

    def refresh_environment_ui(self):
        self.bridge.refresh_paths()
        self.sign_adb.configure(text="READY" if self.bridge.available() else "MISSING", fg=("#00FF9D" if self.bridge.available() else "#F7768E"))
        if self.bridge.available():
            self.update_status("ADB available")
        else:
            self.update_status("ADB missing â€” use Environment tab to download tools")

    def _refresh_device_list(self):
        def task():
            try:
                devices = self.bridge.list_devices() if self.bridge.available() else []
                self.dev_list.delete(0, tk.END)
                for serial, state, mode in devices:
                    self.dev_list.insert(tk.END, f"{serial} {state} [{mode}]")
                self.update_status(f"Found {len(devices)} device(s).")
            except Exception as e:
                LOG.exception("Device refresh failed: %s", e)
                self.update_status("Device refresh error")
        threading.Thread(target=task, daemon=True).start()

    def _audio_setup_and_start(self):
        """Deploy sndcpy (if missing), configure forwarding and launch audio capture."""

        def task():
            try:
                if not self.bridge.available():
                    self.run_on_main_thread(lambda: messagebox.showerror("ADB missing", "ADB not available"))
                    return

                sdk = self.bridge.get_sdk_int()
                method = self.audio_method_var.get()
                if method == "auto":
                    method = "internal" if sdk >= 29 else "mic"
                if method == "internal" and sdk < 29:
                    self.run_on_main_thread(lambda: messagebox.showinfo("Not supported", "Internal capture requires Android 10+ (SDK 29). Using microphone fallback."))
                    method = "mic"

                if method == "mic":
                    if self.audio_thread:
                        self.audio_thread.stop()
                    self.audio_thread = AudioBridgeThread(port=SNDCPY_PORT)
                    self.audio_thread.start()
                    self.run_on_main_thread(lambda: self.update_status("PC Audio (mic fallback) started."))
                    return

                if not self.bridge.is_sndcpy_installed():
                    local_apk = BIN_DIR / SNDCPY_APK_NAME
                    if not local_apk.exists():
                        self.run_on_main_thread(lambda: self.update_status("Downloading sndcpy helper APK..."))
                        try:
                            urllib.request.urlretrieve(SNDCPY_APK_URL, str(local_apk))
                        except Exception as e:
                            self.run_on_main_thread(lambda e=e: messagebox.showerror("Download failed", f"Could not download sndcpy APK: {e}"))
                            return
                    try:
                        self.run_on_main_thread(lambda: self.update_status("Installing sndcpy helper APK..."))
                        self.bridge.install_sndcpy(str(local_apk))
                    except Exception as e:
                        self.run_on_main_thread(lambda e=e: messagebox.showerror("Install failed", f"sndcpy install failed: {e}"))
                        return

                try:
                    self.bridge.forward_sndcpy_port(SNDCPY_PORT)
                except Exception as e:
                    LOG.exception("Forward failed: %s", e)
                    self.run_on_main_thread(lambda e=e: messagebox.showerror("Port forward failed", f"Failed to forward sndcpy port: {e}"))
                    return

                try:
                    self.bridge.start_sndcpy_capture()
                except Exception as e:
                    LOG.exception("Start sndcpy failed: %s", e)
                    self.run_on_main_thread(lambda: messagebox.showwarning("sndcpy start failed", f"Could not start sndcpy activity: {e}"))

                if self.audio_thread:
                    self.audio_thread.stop()
                self.audio_thread = AudioBridgeThread(SNDCPY_PORT)
                self.audio_thread.start()
                self.run_on_main_thread(lambda: self.update_status("PC Audio capture (internal) started."))

            except Exception as e:
                LOG.exception("Audio start failed: %s", e)
                self.run_on_main_thread(lambda e=e: messagebox.showerror("Audio Error", str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _audio_stop(self):
        if self.audio_thread:
            self.audio_thread.stop()
            self.audio_thread = None
            self.update_status("PC Audio stopped.")

    def _premium_verify(self):
        key = self.license_ent.get().strip()
        if not key:
            messagebox.showinfo("License", "Enter a license key to verify.")
            return
        def task():
            res = self.premium_client.verify_license(key)
            def ui():
                if res.get("valid"):
                    self.premium_status_lbl.configure(text=f"Verified ({res.get('plan')})", fg=OK)
                    self.update_status("Premium license verified")
                else:
                    self.premium_status_lbl.configure(text=f"Invalid: {res.get('error', 'Unknown')}", fg=WARN)
                    self.update_status("License check failed")
            self.run_on_main_thread(ui)
        threading.Thread(target=task, daemon=True).start()

    def _premium_list_firmwares(self):
        vendor = simpledialog.askstring("Vendor", "Vendor (e.g., google, samsung):")
        model = simpledialog.askstring("Model", "Model (e.g., pixel_5):")
        if not vendor or not model:
            return
        def task():
            items = self.premium_client.list_firmwares(vendor, model)
            def ui():
                if not items:
                    messagebox.showinfo("Firmwares", "No firmwares found (mock).")
                else:
                    msg = "\n".join([f"{i.get('id')}: {i.get('version')}" for i in items])
                    messagebox.showinfo("Firmwares", msg)
            self.run_on_main_thread(ui)
        threading.Thread(target=task, daemon=True).start()

    def run_on_main_thread(self, func, *args):
        self.after(0, lambda: func(*args))

    def _telemetry_loop(self):
        while getattr(self, "_telemetry_running", False):
            try:
                if self.bridge.serial:
                    self.run_on_main_thread(lambda: self.sign_target.configure(text=self.bridge.serial[:14]))
                else:
                    self.run_on_main_thread(lambda: self.sign_target.configure(text="None"))
            except Exception:
                pass
            finally:
                threading.Event().wait(2.0)

    def destroy(self):
        self._telemetry_running = False
        try:
            if self.audio_thread:
                self.audio_thread.stop()
        except Exception:
            pass
        super().destroy()
'@

# Create mock server
Write-Host "Creating mock_server..."
Write-FileUtf8 "mock_server/app.py" @'
"""
Mock Premium Server for S7R-d[PPS]
Safe local mock used for client integration and UI testing.
"""
import os
import uuid
import json
import hashlib
import threading
import time
from pathlib import Path
from typing import Dict, Any

from flask import Flask, request, jsonify, send_file

from tasks_runner import TaskRunner

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
FIRM_DIR = ROOT / "firmwares"
FIRM_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

runner = TaskRunner()

MANIFEST_PATH = DATA_DIR / "firmwares.json"
if not MANIFEST_PATH.exists():
    sample = {
        "firmwares": [
            {
                "id": "fw-demo-001",
                "vendor": "generic",
                "model": "demo_device",
                "version": "1.0.0-demo",
                "type": "ota",
                "filename": "sample_firmware.bin",
                "description": "Demo firmware package for testing (NO real firmware).",
                "size": os.path.getsize(FIRM_DIR / "sample_firmware.bin") if (FIRM_DIR / "sample_firmware.bin").exists() else 0
            }
        ]
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(sample, f, indent=2)

def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

@app.route("/api/v1/license/verify", methods=["POST"])
def verify_license():
    body = request.get_json() or {}
    key = body.get("license_key", "").strip()
    if not key:
        return jsonify({"valid": False, "error": "No license_key provided"}), 400

    if key == "DEMO-KEY":
        return jsonify({"valid": True, "plan": "trial", "expires": None})
    if key.startswith("PRO-"):
        return jsonify({"valid": True, "plan": "premium", "expires": "2099-12-31T00:00:00Z"})
    return jsonify({"valid": False, "error": "Invalid license key"}), 403

@app.route("/api/v1/devices/<vendor>/<model>/firmwares", methods=["GET"])
def list_firmwares(vendor: str, model: str):
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    firmwares = []
    for item in data.get("firmwares", []):
        if (item.get("vendor", "").lower() == vendor.lower()
                and item.get("model", "").lower() == model.lower()):
            file_path = FIRM_DIR / item.get("filename", "")
            if file_path.exists():
                item_copy = item.copy()
                item_copy["size"] = file_path.stat().st_size
                item_copy["sha256"] = compute_sha256(file_path)
                firmwares.append(item_copy)
    return jsonify({"firmwares": firmwares})

@app.route("/api/v1/firmware/<fw_id>/download", methods=["GET"])
def download_firmware(fw_id: str):
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data.get("firmwares", []):
        if item.get("id") == fw_id:
            file_path = FIRM_DIR / item.get("filename", "")
            if not file_path.exists():
                return jsonify({"error": "Firmware file missing on server"}), 404
            return send_file(
                str(file_path),
                as_attachment=True,
                attachment_filename=item.get("filename", "firmware.bin"),
                mimetype="application/octet-stream"
            )
    return jsonify({"error": "Firmware id not found"}), 404

@app.route("/api/v1/firmware/<fw_id>/flash", methods=["POST"])
def flash_firmware(fw_id: str):
    body = request.get_json() or {}
    device_serial = body.get("device_serial", "UNKNOWN")
    mode = body.get("mode", "adb")
    confirm = body.get("confirm", False)

    if not confirm:
        return jsonify({"started": False, "error": "Operation not confirmed by user (set confirm=true)"}), 400

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    fw_item = None
    for item in data.get("firmwares", []):
        if item.get("id") == fw_id:
            fw_item = item
            break
    if not fw_item:
        return jsonify({"started": False, "error": "Firmware not found"}), 404

    task_id = str(uuid.uuid4())
    runner.create_task(task_id, {
        "fw_id": fw_id,
        "device_serial": device_serial,
        "mode": mode
    })
    runner.start_task_simulation(task_id)
    return jsonify({"started": True, "task_id": task_id})

@app.route("/api/v1/tasks/<task_id>/log", methods=["GET"])
def get_task_log(task_id: str):
    task = runner.get_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({
        "task_id": task_id,
        "status": task["status"],
        "logs": task["logs"]
    })

if __name__ == "__main__":
    print("Mock Premium Server running (development).")
    app.run(host="0.0.0.0", port=5000, debug=True)
'@

Write-FileUtf8 "mock_server/tasks_runner.py" @'
"""
Task runner that simulates long-running firmware flash operations.
Keeps logs in memory. This is intentionally simple and not persistent.
"""
import threading
import time
import logging
from typing import Dict, Any

LOG = logging.getLogger("mock_server.tasks")

class TaskRunner:
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

    def create_task(self, task_id: str, meta: Dict[str, Any]):
        with self.lock:
            self.tasks[task_id] = {
                "meta": meta,
                "logs": [],
                "status": "pending"
            }

    def get_task(self, task_id: str):
        with self.lock:
            return self.tasks.get(task_id)

    def append_log(self, task_id: str, line: str):
        with self.lock:
            t = self.tasks.get(task_id)
            if t is not None:
                t["logs"].append(line)

    def set_status(self, task_id: str, status: str):
        with self.lock:
            if task_id in self.tasks:
                self.tasks[task_id]["status"] = status

    def start_task_simulation(self, task_id: str):
        thread = threading.Thread(target=self._simulate_flash, args=(task_id,), daemon=True)
        thread.start()

    def _simulate_flash(self, task_id: str):
        self.set_status(task_id, "running")
        steps = [
            ("Preparing device", 1.0),
            ("Verifying firmware package", 1.5),
            ("Backing up device data (mock)", 1.2),
            ("Pushing firmware to device (mock)", 2.0),
            ("Flashing partitions (mock)", 3.0),
            ("Verifying flashing result (mock)", 1.0),
            ("Finalizing and rebooting (mock)", 1.0),
        ]
        for desc, delay in steps:
            self.append_log(task_id, f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {desc}...")
            time.sleep(delay)
        self.append_log(task_id, f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Simulation complete. Device should reboot (mock).")
        self.set_status(task_id, "finished")
'@

# sample firmware file
Write-FileUtf8 "mock_server/firmwares/sample_firmware.bin" @'
S7R-d[PPS] MOCK FIRMWARE PACKAGE
This file is a harmless demo payload used by the mock premium server.
DO NOT USE ON REAL DEVICES.
'@

Write-FileUtf8 "mock_server/data/firmwares.json" @'
{
  "firmwares": [
    {
      "id": "fw-demo-001",
      "vendor": "generic",
      "model": "demo_device",
      "version": "1.0.0-demo",
      "type": "ota",
      "filename": "sample_firmware.bin",
      "description": "Demo firmware package for testing (NO real firmware)."
    }
  ]
}
'@

# Docs
Write-Host "Creating docs..."
Write-FileUtf8 "docs/INSTALL.md" @'
INSTALLATION & QUICK START
...
(Refer to repository README for full docs; use the docs/ folder for extended guides.)
'@

Write-FileUtf8 "docs/USER_GUIDE.md" @'
USER GUIDE â€” S7R-d[PPS]
...
'@

Write-FileUtf8 "docs/DEVELOPER_GUIDE.md" @'
DEVELOPER GUIDE â€” Architecture & Extensibility
...
'@

Write-FileUtf8 "docs/CONTRIBUTING.md" @'
CONTRIBUTING
...
'@

Write-FileUtf8 "docs/SECURITY.md" @'
SECURITY POLICY
...
'@

Write-FileUtf8 "docs/CHANGELOG.md" @'
CHANGELOG
Unreleased
- Initial import
'@

# Assets (only core SVGs to keep script size reasonable)
Write-Host "Creating assets..."
Write-FileUtf8 "assets/logo/logo-monogram.svg" @'
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="64" fill="#050816"/>
  <g transform="translate(64,64)">
    <rect width="384" height="384" rx="48" fill="#0b1220" opacity="0.9"/>
    <g transform="translate(48,48)" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke-width="18">
      <path d="M30 220 L110 220 L110 30" stroke="#00E5FF" opacity="0.95"/>
      <path d="M140 30 L140 260" stroke="#8B5CF6" opacity="0.95"/>
      <path d="M140 140 L260 140 L260 30" stroke="#00FFA3" opacity="0.95"/>
    </g>
    <circle cx="336" cy="64" r="18" fill="#00E5FF" opacity="0.12"/>
  </g>
</svg>
'@

Write-FileUtf8 "assets/logo/logo-full.svg" @'
<svg xmlns="http://www.w3.org/2000/svg" width="960" height="200" viewBox="0 0 960 200">
  <rect width="960" height="200" rx="16" fill="#050816"/>
  <g transform="translate(20,20)">
    <rect width="160" height="160" rx="20" fill="#0b1220"/>
    <g transform="translate(20,20)" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke-width="12">
      <path d="M18 108 L66 108 L66 18" stroke="#00E5FF"/>
      <path d="M88 18 L88 120" stroke="#8B5CF6"/>
      <path d="M88 60 L140 60 L140 18" stroke="#00FFA3"/>
    </g>
  </g>
  <g transform="translate(220,60)">
    <text x="0" y="0" font-family="Orbitron, Inter, sans-serif" font-size="36" fill="#F8FAFC" font-weight="700">S7R-d [PPS]</text>
    <text x="0" y="36" font-family="Inter, sans-serif" font-size="14" fill="#9CA3AF">Phone â€¢ PC â€¢ Screen Control Center</text>
  </g>
  <g transform="translate(820,48)">
    <rect width="120" height="104" rx="12" fill="#111827"/>
    <text x="14" y="60" font-family="JetBrains Mono, monospace" font-size="28" fill="#00E5FF">v6.0</text>
  </g>
</svg>
'@

# .github workflows (create minimal CI)
Write-Host "Creating .github workflows..."
Write-FileUtf8 ".github/workflows/ci.yml" @'
name: CI â€” Lint, Test, Build

on:
  push:
    branches:
      - development
  pull_request:
    branches:
      - development

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      - name: Install tools
        run: |
          python -m pip install --upgrade pip
          pip install ruff black pytest
      - name: Lint (ruff)
        run: ruff check src tests || true
      - name: Format check (black)
        run: black --check .

  tests:
    runs-on: ubuntu-latest
    needs: lint
    strategy:
      matrix:
        python-version: [3.10, 3.11]
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest
      - name: Run tests
        run: pytest -q
'@

# tests
Write-Host "Creating tests..."
Write-FileUtf8 "tests/conftest.py" @'
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
'@

Write-FileUtf8 "tests/test_logger.py" @'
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
'@

Write-FileUtf8 "tests/test_adb_run_bytes.py" @'
import subprocess
from unittest.mock import patch, MagicMock
from core.adb import AdbBridge, AdbError

def test_run_bytes_success():
    bridge = AdbBridge()
    bridge.adb_path = "/usr/bin/adb"
    fake = subprocess.CompletedProcess(args=["adb"], returncode=0, stdout=b"PNGDATA\r\r\n", stderr=b"")
    with patch("subprocess.run", return_value=fake):
        data = bridge.run_bytes(["shell", "screencap", "-p"])
        assert isinstance(data, (bytes, bytearray))
        with patch.object(bridge, "run_bytes", return_value=b"a\r\r\nb"):
            out = bridge.screenshot_bytes()
            assert out == b"a\nb"

def test_run_bytes_no_adb():
    bridge = AdbBridge()
    bridge.adb_path = None
    try:
        bridge.run_bytes(["devices"])
    except AdbError:
        assert True
    else:
        assert False, "Expected AdbError when adb_path is None"
'@

Write-FileUtf8 "tests/test_premium_client.py" @'
from unittest.mock import MagicMock, patch
from premium.client import PremiumClient

def test_verify_license_success():
    client = PremiumClient("http://127.0.0.1:5000")
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"valid": True, "plan": "trial"}
    mock_resp.raise_for_status = MagicMock()
    with patch.object(client.session, "post", return_value=mock_resp):
        res = client.verify_license("DEMO-KEY")
        assert res.get("valid") is True
'@

# scripts
Write-Host "Creating scripts..."
Write-FileUtf8 "scripts/run_mock_server.bat" @'
@echo off
REM Run mock server in a venv
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r mock_server\requirements.txt
set FLASK_APP=mock_server\app.py
flask run
'@

Write-FileUtf8 "scripts/start_app.bat" @'
@echo off
python -m src.app
'@

Write-FileUtf8 "scripts/export_icons.bat" @'
@echo off
REM Requires inkscape in PATH
if exist "%ProgramFiles%\Inkscape\bin\inkscape.exe" (
  set INK="%ProgramFiles%\Inkscape\bin\inkscape.exe"
) else (
  set INK=inkscape
)
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-256.png --export-width=256 --export-height=256
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-128.png --export-width=128 --export-height=128
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-64.png --export-width=64 --export-height=64
echo Icons exported.
'@

# .github issue templates
Write-FileUtf8 ".github/ISSUE_TEMPLATE/bug_report.md" @'
---
name: Bug report
about: Report a bug or unexpected behaviour
---

**Describe the bug**
A clear and concise description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '...'
3. See error

**Expected behavior**
A clear and concise description of what you expected to happen.

**Screenshots / Logs**
If applicable, add screenshots or log snippets.

**Environment (please complete the following information):**
 - OS: [e.g. Windows 11, Ubuntu 22.04]
 - Python version: [e.g. 3.11]
 - App version: [e.g. v6.0-development]

**Additional context**
Add any other context about the problem here.
'@

Write-FileUtf8 ".github/ISSUE_TEMPLATE/feature_request.md" @'
---
name: Feature request
about: Suggest an idea for this project
---

**Is your feature request related to a problem? Please describe.**
A clear and concise description of what the problem is.

**Describe the solution you''d like**
Describe the desired behavior and any UI/UX flows.

**Alternatives considered**
List other approaches or solutions you considered.

**Additional context**
Add any other context or screenshots about the feature request here.
'@

Write-FileUtf8 ".github/PULL_REQUEST_TEMPLATE.md" @'
## Description

Please include a summary of the change and which issue is fixed. Include relevant motivation and context.

## Type of change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactor
- [ ] CI / Build

## Checklist
- [ ] My code follows the project coding style
- [ ] I have added tests that prove my fix is effective or that my feature works
- [ ] I have added necessary documentation (docs/ or README)
- [ ] I have updated CHANGELOG.md

## Related issues
Closes: #
'@

# Finalize: initialize git, commit, create development branch, zip
Write-Host "Initializing git repository..."
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Warning: git not found on PATH. Skipping git initialization."
} else {
    git init | Out-Null
    git add -A
    git commit -m "Initial import: S7R-d-PPS project" | Out-Null
    git branch -M development
    Write-Host "Git repo initialized and committed on 'development' branch."
}

Write-Host "Creating zip archive S7R-d-PPS.zip..."
# Exclude .git directory if present
$items = Get-ChildItem -Path . -Force | Where-Object { $_.Name -ne ".git" }
$tempZip = Join-Path -Path (Get-Location) -ChildPath "S7R-d-PPS.zip"
if (Test-Path $tempZip) { Remove-Item $tempZip -Force }
Compress-Archive -Path * -DestinationPath $tempZip -Force
Write-Host "Archive created: $tempZip"

Write-Host "Project generation complete."
