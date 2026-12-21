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
                "size": (
                    os.path.getsize(FIRM_DIR / "sample_firmware.bin")
                    if (FIRM_DIR / "sample_firmware.bin").exists()
                    else 0
                ),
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
        return jsonify(
            {"valid": True, "plan": "premium", "expires": "2099-12-31T00:00:00Z"}
        )
    return jsonify({"valid": False, "error": "Invalid license key"}), 403


@app.route("/api/v1/devices/<vendor>/<model>/firmwares", methods=["GET"])
def list_firmwares(vendor: str, model: str):
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    firmwares = []
    for item in data.get("firmwares", []):
        if (
            item.get("vendor", "").lower() == vendor.lower()
            and item.get("model", "").lower() == model.lower()
        ):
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
                mimetype="application/octet-stream",
            )
    return jsonify({"error": "Firmware id not found"}), 404


@app.route("/api/v1/firmware/<fw_id>/flash", methods=["POST"])
def flash_firmware(fw_id: str):
    body = request.get_json() or {}
    device_serial = body.get("device_serial", "UNKNOWN")
    mode = body.get("mode", "adb")
    confirm = body.get("confirm", False)

    if not confirm:
        return (
            jsonify(
                {
                    "started": False,
                    "error": "Operation not confirmed by user (set confirm=true)",
                }
            ),
            400,
        )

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
    runner.create_task(
        task_id, {"fw_id": fw_id, "device_serial": device_serial, "mode": mode}
    )
    runner.start_task_simulation(task_id)
    return jsonify({"started": True, "task_id": task_id})


@app.route("/api/v1/tasks/<task_id>/log", methods=["GET"])
def get_task_log(task_id: str):
    task = runner.get_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"task_id": task_id, "status": task["status"], "logs": task["logs"]})


if __name__ == "__main__":
    print("Mock Premium Server running (development).")
    app.run(host="0.0.0.0", port=5000, debug=True)
