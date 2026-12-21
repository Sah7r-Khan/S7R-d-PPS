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
