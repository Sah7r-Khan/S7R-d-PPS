"""
scrcpy manager: locate the binary, build the command line from options, run and stop sessions.
"""

import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

APP_DIR = Path.home() / ".s7rd_control_center"
BIN_DIR = APP_DIR / "bin"


@dataclass
class ScrcpyOptions:
    max_size: int = 0  # 0 = device native
    bitrate_mbps: int = 8
    max_fps: int = 0  # 0 = default
    stay_awake: bool = True
    turn_screen_off: bool = False
    show_touches: bool = False
    always_on_top: bool = False
    fullscreen: bool = False
    borderless: bool = False
    no_audio: bool = False
    no_control: bool = False  # view only
    record_path: str = ""
    window_title: str = "S7R-d [PPS] Mirror"
    extra: List[str] = field(default_factory=list)


class ScrcpyManager:
    def __init__(self, path: Optional[str] = None):
        self.proc: Optional[subprocess.Popen] = None
        self.path = path
        self.refresh()

    def refresh(self):
        local = BIN_DIR / ("scrcpy.exe" if os.name == "nt" else "scrcpy")
        self.path = shutil.which("scrcpy") or (str(local) if local.exists() else None)

    def available(self) -> bool:
        return bool(self.path) and os.path.exists(self.path)

    def version(self) -> str:
        if not self.available():
            return ""
        try:
            out = subprocess.run(
                [self.path, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=10,
            ).stdout
            return out.strip().splitlines()[0] if out.strip() else ""
        except Exception:
            return ""

    def build_args(self, opt: ScrcpyOptions, serial: Optional[str] = None) -> List[str]:
        args: List[str] = []
        if serial:
            args += ["-s", serial]
        if opt.max_size:
            args += ["--max-size", str(opt.max_size)]
        if opt.bitrate_mbps:
            args += ["--video-bit-rate", f"{opt.bitrate_mbps}M"]
        if opt.max_fps:
            args += ["--max-fps", str(opt.max_fps)]
        if opt.stay_awake:
            args.append("--stay-awake")
        if opt.turn_screen_off:
            args.append("--turn-screen-off")
        if opt.show_touches:
            args.append("--show-touches")
        if opt.always_on_top:
            args.append("--always-on-top")
        if opt.fullscreen:
            args.append("--fullscreen")
        if opt.borderless:
            args.append("--window-borderless")
        if opt.no_audio:
            args.append("--no-audio")
        if opt.no_control:
            args.append("--no-control")
        if opt.record_path:
            args += ["--record", opt.record_path]
        if opt.window_title:
            args += ["--window-title", opt.window_title]
        args += list(opt.extra)
        return args

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, opt: ScrcpyOptions, serial: Optional[str] = None) -> List[str]:
        if not self.available():
            raise FileNotFoundError(
                "scrcpy not found. Install it or put it in ~/.s7rd_control_center/bin"
            )
        if self.running():
            raise RuntimeError("scrcpy is already running")
        cmd = [self.path] + self.build_args(opt, serial)
        self.proc = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        time.sleep(0.6)
        if self.proc.poll() not in (None,):
            err = (self.proc.stderr.read() or b"").decode(errors="ignore").strip()
            self.proc = None
            raise RuntimeError(err or "scrcpy exited immediately")
        return cmd

    def stop(self):
        if self.running():
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
