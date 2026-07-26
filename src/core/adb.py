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
