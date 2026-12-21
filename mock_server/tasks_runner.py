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
            self.tasks[task_id] = {"meta": meta, "logs": [], "status": "pending"}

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
        thread = threading.Thread(
            target=self._simulate_flash, args=(task_id,), daemon=True
        )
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
            self.append_log(
                task_id, f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {desc}..."
            )
            time.sleep(delay)
        self.append_log(
            task_id,
            f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Simulation complete. Device should reboot (mock).",
        )
        self.set_status(task_id, "finished")
