"""
Minimal AdbBridge wrapper with both text and bytes helpers.
"""

import os
import re
import time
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
        self.adb_path = shutil.which("adb") or str(
            BIN_DIR / ("adb.exe" if os.name == "nt" else "adb")
        )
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
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
            )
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
            res = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout
            )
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
            parts = re.split(r"\s+", line)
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

    # ---- device selection / connection -------------------------------------------------
    def set_serial(self, serial: Optional[str]):
        self.serial = serial or None

    def connect_wifi(self, host: str, port: int = 5555) -> str:
        """Connect to a device over TCP/IP (adb connect host:port)."""
        saved, self.serial = self.serial, None
        try:
            return self.run(["connect", f"{host}:{port}"], timeout=20).strip()
        finally:
            self.serial = saved

    def disconnect_wifi(self, target: str = "") -> str:
        saved, self.serial = self.serial, None
        try:
            return self.run(
                ["disconnect", target] if target else ["disconnect"]
            ).strip()
        finally:
            self.serial = saved

    def enable_tcpip(self, port: int = 5555) -> str:
        return self.run(["tcpip", str(port)]).strip()

    def device_ip(self) -> Optional[str]:
        out = self.shell("ip -f inet addr show wlan0")
        m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", out)
        return m.group(1) if m else None

    def restart_server(self):
        saved, self.serial = self.serial, None
        try:
            self.run(["kill-server"])
            return self.run(["start-server"], timeout=30)
        finally:
            self.serial = saved

    def version(self) -> str:
        saved, self.serial = self.serial, None
        try:
            return self.run(["version"]).strip().splitlines()[0]
        finally:
            self.serial = saved

    # ---- shell helpers -----------------------------------------------------------------
    def shell(self, command: str, timeout: int = 15) -> str:
        return self.run(["shell"] + command.split(), timeout=timeout)

    def getprop(self, key: str) -> str:
        try:
            return self.shell(f"getprop {key}").strip()
        except AdbError:
            return ""

    def device_info(self) -> Dict[str, str]:
        """Collect a compact summary of the connected device."""
        info = {
            "Model": self.getprop("ro.product.model"),
            "Brand": self.getprop("ro.product.brand"),
            "Android": self.getprop("ro.build.version.release"),
            "SDK": self.getprop("ro.build.version.sdk"),
            "Build": self.getprop("ro.build.display.id"),
            "ABI": self.getprop("ro.product.cpu.abi"),
        }
        try:
            out = self.shell("wm size")
            m = re.search(r"(\d+x\d+)", out)
            info["Screen"] = m.group(1) if m else ""
        except AdbError:
            info["Screen"] = ""
        info.update(self.battery())
        return info

    def battery(self) -> Dict[str, str]:
        res = {"Battery": "", "Charging": ""}
        try:
            out = self.shell("dumpsys battery")
        except AdbError:
            return res
        level = re.search(r"level:\s*(\d+)", out)
        status = re.search(r"status:\s*(\d+)", out)
        if level:
            res["Battery"] = f"{level.group(1)}%"
        if status:
            res["Charging"] = "Yes" if status.group(1) == "2" else "No"
        return res

    def storage(self) -> str:
        try:
            lines = self.shell("df /data").strip().splitlines()
            if len(lines) >= 2:
                cols = lines[1].split()
                return (
                    f"{cols[2]} used / {cols[1]} total ({cols[4]})"
                    if len(cols) >= 5
                    else lines[1]
                )
        except AdbError:
            pass
        return ""

    # ---- input / power -----------------------------------------------------------------
    KEYS = {
        "home": 3,
        "back": 4,
        "recents": 187,
        "power": 26,
        "vol_up": 24,
        "vol_down": 25,
        "mute": 164,
        "play_pause": 85,
        "next": 87,
        "prev": 88,
        "wake": 224,
        "menu": 82,
        "screenshot": 120,
    }

    def key(self, name: str):
        code = self.KEYS.get(name, name)
        return self.run(["shell", "input", "keyevent", str(code)])

    def tap(self, x: int, y: int):
        return self.run(["shell", "input", "tap", str(int(x)), str(int(y))])

    def swipe(self, x1: int, y1: int, x2: int, y2: int, ms: int = 300):
        return self.run(
            [
                "shell",
                "input",
                "swipe",
                *map(lambda v: str(int(v)), (x1, y1, x2, y2, ms)),
            ]
        )

    def type_text(self, text: str):
        safe = text.replace(" ", "%s")
        return self.run(["shell", "input", "text", safe])

    def reboot(self, mode: str = ""):
        """mode: '' (normal), 'recovery' or 'bootloader'."""
        return self.run(["reboot"] + ([mode] if mode else []), timeout=20)

    # ---- apps ----------------------------------------------------------------------------
    def list_packages(self, third_party: bool = True) -> List[str]:
        out = self.run(
            ["shell", "pm", "list", "packages"] + (["-3"] if third_party else []),
            timeout=30,
        )
        return sorted(
            l.split(":", 1)[1].strip()
            for l in out.splitlines()
            if l.startswith("package:")
        )

    def install_apk(self, path: str, replace: bool = True) -> str:
        args = ["install"] + (["-r"] if replace else []) + [path]
        return self.run(args, timeout=180).strip()

    def uninstall(self, package: str) -> str:
        return self.run(["uninstall", package], timeout=60).strip()

    def launch(self, package: str):
        return self.run(
            [
                "shell",
                "monkey",
                "-p",
                package,
                "-c",
                "android.intent.category.LAUNCHER",
                "1",
            ]
        )

    def force_stop(self, package: str):
        return self.run(["shell", "am", "force-stop", package])

    def clear_data(self, package: str):
        return self.run(["shell", "pm", "clear", package])

    # ---- files ---------------------------------------------------------------------------
    def list_dir(self, remote: str) -> List[Tuple[str, bool]]:
        """Return [(name, is_dir)] for a remote directory (dirs first)."""
        out = self.run(["shell", "ls", "-1p", remote], timeout=20)
        items = []
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            is_dir = line.endswith("/")
            items.append((line.rstrip("/"), is_dir))
        return sorted(items, key=lambda t: (not t[1], t[0].lower()))

    def delete_remote(self, remote: str):
        return self.run(["shell", "rm", "-r", remote])

    def mkdir_remote(self, remote: str):
        return self.run(["shell", "mkdir", "-p", remote])

    # ---- capture -------------------------------------------------------------------------
    def save_screenshot(self, folder: str) -> Optional[str]:
        data = self.screenshot_bytes()
        if not data:
            return None
        Path(folder).mkdir(parents=True, exist_ok=True)
        out = Path(folder) / time.strftime("S7R-d_screenshot_%Y%m%d_%H%M%S.png")
        out.write_bytes(data)
        return str(out)

    def logcat_snapshot(self, lines: int = 200) -> str:
        return self.run(["logcat", "-d", "-t", str(lines)], timeout=30)

    # ---- sndcpy audio helper (used by the Screen & Audio tab) ---------------------------
    SNDCPY_PACKAGE = "com.rom1v.sndcpy"

    def is_sndcpy_installed(self) -> bool:
        try:
            return self.SNDCPY_PACKAGE in self.run(
                ["shell", "pm", "list", "packages", self.SNDCPY_PACKAGE]
            )
        except AdbError:
            return False

    def install_sndcpy(self, apk_path: str):
        return self.run(["install", "-t", "-g", apk_path], timeout=120)

    def forward_sndcpy_port(self, port: int = 28200):
        return self.run(["forward", f"tcp:{port}", "localabstract:sndcpy"])

    def start_sndcpy_capture(self):
        return self.run(["shell", "am", "start", "com.rom1v.sndcpy/.MainActivity"])
