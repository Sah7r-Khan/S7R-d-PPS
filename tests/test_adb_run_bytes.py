import subprocess
from unittest.mock import patch, MagicMock
from core.adb import AdbBridge, AdbError


def test_run_bytes_success():
    bridge = AdbBridge()
    bridge.adb_path = "/usr/bin/adb"
    fake = subprocess.CompletedProcess(
        args=["adb"], returncode=0, stdout=b"PNGDATA\r\r\n", stderr=b""
    )
    with patch("subprocess.run", return_value=fake), patch.object(
        bridge, "available", return_value=True
    ):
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
