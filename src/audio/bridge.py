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
                "ffplay",
                "-nodisp",
                "-ac",
                "2",
                "-ar",
                "48000",
                "-f",
                "s16le",
                "-probesize",
                "32",
                "-sync",
                "ext",
                "-",
            ]
            LOG.info("Starting ffplay with cmd: %s", " ".join(cmd))
            self.proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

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
