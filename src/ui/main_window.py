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
from ui.tools_tabs import ToolsMixin, make_button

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


class S7RdControlCenter(ToolsMixin, tk.Tk):
    def __init__(self, config: ConfigManager = None):
        super().__init__()
        self.title("S7R-d [PPS] v7.0 - Control Center")
        self.geometry("1100x720")
        self.configure(bg=BG_DARK)

        self.config_mgr = config or ConfigManager()
        self.bridge = AdbBridge()
        self.audio_thread = None
        self.devices = []

        base_url = os.environ.get("S7RD_PREMIUM_URL") or self.config_mgr.get(
            "premium_base_url"
        )
        self.premium_client = PremiumClient(base_url)

        self._apply_styles()
        self._build_ui()
        self._telemetry_running = True
        threading.Thread(target=self._telemetry_loop, daemon=True).start()

    def _apply_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            ".", background=BG_DARK, foreground=TEXT_MAIN, font=("Inter", 10)
        )
        style.configure("TNotebook", background=BG_DARK)
        style.configure("TNotebook.Tab", padding=[12, 8], font=("Inter", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", ACCENT)])
        style.configure(
            "TCombobox",
            fieldbackground=BG_DARK,
            background="#1B2436",
            foreground=TEXT_MAIN,
            arrowcolor=ACCENT,
            bordercolor="#1F2A44",
            lightcolor=BG_DARK,
            darkcolor=BG_DARK,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", BG_DARK)],
            foreground=[("readonly", TEXT_MAIN)],
            selectbackground=[("readonly", BG_DARK)],
            selectforeground=[("readonly", TEXT_MAIN)],
        )
        self.option_add("*TCombobox*Listbox.background", BG_CARD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT_MAIN)

    def _build_ui(self):
        header = tk.Frame(self, bg=BG_CARD, height=56)
        header.pack(fill="x", side="top")
        tk.Label(
            header,
            text="S7R-d [PPS]",
            bg=BG_CARD,
            fg=ACCENT,
            font=("Orbitron", 16, "bold"),
        ).pack(side="left", padx=12)
        self.sign_adb = tk.Label(header, text="ADB: CHECKING", bg=BG_CARD, fg=WARN)
        self.sign_adb.pack(side="right", padx=12)
        self.sign_target = tk.Label(header, text="TARGET: None", bg=BG_CARD, fg=ACCENT2)
        self.sign_target.pack(side="right", padx=12)

        main = tk.Frame(self, bg=BG_DARK)
        main.pack(fill="both", expand=True)

        sidebar = tk.Frame(main, bg=BG_CARD, width=180)
        sidebar.pack(side="left", fill="y")
        content = tk.Frame(main, bg=BG_DARK)
        content.pack(side="right", fill="both", expand=True)

        self.tabs = ttk.Notebook(content)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)

        names = [
            ("dash", "Dashboard"),
            ("scrcpy", "Scrcpy"),
            ("mirror", "Screen & Audio"),
            ("adb", "ADB Tools"),
            ("files", "File Explorer"),
            ("apps", "Apps"),
            ("vault", "Media Vault"),
            ("fw", "Firmware"),
            ("premium", "Premium"),
        ]
        self.tab_frames = {}
        for key, title in names:
            frame = tk.Frame(self.tabs, bg=BG_DARK)
            self.tabs.add(frame, text=title)
            self.tab_frames[key] = frame

        for key, label in (
            ("dash", "Dashboard"),
            ("scrcpy", "Scrcpy"),
            ("mirror", "Screen & Audio"),
            ("adb", "ADB Tools"),
            ("files", "Files"),
            ("apps", "Apps"),
            ("premium", "Premium"),
        ):
            make_button(
                sidebar, label, lambda k=key: self.tabs.select(self.tab_frames[k])
            ).pack(fill="x", padx=8, pady=3)

        self._build_dashboard(self.tab_frames["dash"])
        self._build_scrcpy(self.tab_frames["scrcpy"])
        self._build_mirror_audio(self.tab_frames["mirror"])
        self._build_adb_tools(self.tab_frames["adb"])
        self._build_files(self.tab_frames["files"])
        self._build_apps(self.tab_frames["apps"])
        self._build_vault(self.tab_frames["vault"])
        self._build_firmware(self.tab_frames["fw"])
        self._build_premium(self.tab_frames["premium"])

        footer = tk.Frame(self, bg=BG_CARD, height=26)
        footer.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(footer, text="Ready.", bg=BG_CARD, fg=TEXT_MAIN)
        self.status_lbl.pack(side="left", padx=10)

        self.refresh_environment_ui()
        self.after(400, self._refresh_device_list)

    def _build_mirror_audio(self, parent):
        left = tk.Frame(parent, bg=BG_CARD, width=220)
        left.pack(side="left", fill="y", padx=10, pady=10)
        tk.Label(left, text="Audio Controls", bg=BG_CARD, fg=TEXT_MAIN).pack(pady=6)
        tk.Button(
            left, text="Start PC Audio", command=self._audio_setup_and_start
        ).pack(fill="x", padx=8, pady=6)
        tk.Button(left, text="Stop Audio", command=self._audio_stop).pack(
            fill="x", padx=8, pady=6
        )
        self.audio_method_var = tk.StringVar(value="auto")
        tk.Radiobutton(
            left,
            text="Auto (best)",
            variable=self.audio_method_var,
            value="auto",
            bg=BG_CARD,
            fg=TEXT_MAIN,
        ).pack(anchor="w", padx=8)
        tk.Radiobutton(
            left,
            text="Internal (Android 10+)",
            variable=self.audio_method_var,
            value="internal",
            bg=BG_CARD,
            fg=TEXT_MAIN,
        ).pack(anchor="w", padx=8)
        tk.Radiobutton(
            left,
            text="Microphone (fallback)",
            variable=self.audio_method_var,
            value="mic",
            bg=BG_CARD,
            fg=TEXT_MAIN,
        ).pack(anchor="w", padx=8)

        display = tk.LabelFrame(
            parent, text="Fallback Stream Canvas", bg=BG_DARK, fg=TEXT_MAIN
        )
        display.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        self.mirror_canvas = tk.Canvas(display, bg=BG_DARK, highlightthickness=0)
        self.mirror_canvas.pack(fill="both", expand=True)

    def _build_premium(self, parent):
        tk.Label(
            parent,
            text="Premium Tools",
            bg=BG_DARK,
            fg=ACCENT,
            font=("Inter", 14, "bold"),
        ).pack(anchor="nw", padx=12, pady=12)
        frame = tk.Frame(parent, bg=BG_CARD, padx=12, pady=12)
        frame.pack(fill="both", padx=12, pady=8)

        tk.Label(frame, text="License Key:", bg=BG_CARD, fg=TEXT_MAIN).grid(
            row=0, column=0, sticky="w"
        )
        self.license_ent = tk.Entry(frame, bg="#0b1220", fg=TEXT_MAIN, width=36)
        self.license_ent.grid(row=0, column=1, sticky="w", padx=6)
        tk.Button(frame, text="Verify", command=self._premium_verify).grid(
            row=0, column=2, padx=6
        )

        self.premium_status_lbl = tk.Label(
            frame, text="Not verified", bg=BG_CARD, fg=WARN
        )
        self.premium_status_lbl.grid(
            row=1, column=0, columnspan=3, pady=(8, 0), sticky="w"
        )

        tk.Button(
            frame, text="List Firmwares (mock)", command=self._premium_list_firmwares
        ).grid(row=2, column=0, pady=8, sticky="w")

    def update_status(self, text: str):
        self.status_lbl.configure(text=text)

    def refresh_environment_ui(self):
        self.bridge.refresh_paths()
        self.sign_adb.configure(
            text="READY" if self.bridge.available() else "MISSING",
            fg=("#00FF9D" if self.bridge.available() else "#F7768E"),
        )
        if self.bridge.available():
            self.update_status("ADB available")
        else:
            self.update_status(
                "ADB missing - install platform-tools or place adb in ~/.s7rd_control_center/bin"
            )

    def _audio_setup_and_start(self):
        """Deploy sndcpy (if missing), configure forwarding and launch audio capture."""

        def task():
            try:
                if not self.bridge.available():
                    self.run_on_main_thread(
                        lambda: messagebox.showerror("ADB missing", "ADB not available")
                    )
                    return

                sdk = self.bridge.get_sdk_int()
                method = self.audio_method_var.get()
                if method == "auto":
                    method = "internal" if sdk >= 29 else "mic"
                if method == "internal" and sdk < 29:
                    self.run_on_main_thread(
                        lambda: messagebox.showinfo(
                            "Not supported",
                            "Internal capture requires Android 10+ (SDK 29). Using microphone fallback.",
                        )
                    )
                    method = "mic"

                if method == "mic":
                    if self.audio_thread:
                        self.audio_thread.stop()
                    self.audio_thread = AudioBridgeThread(port=SNDCPY_PORT)
                    self.audio_thread.start()
                    self.run_on_main_thread(
                        lambda: self.update_status("PC Audio (mic fallback) started.")
                    )
                    return

                if not self.bridge.is_sndcpy_installed():
                    local_apk = BIN_DIR / SNDCPY_APK_NAME
                    if not local_apk.exists():
                        self.run_on_main_thread(
                            lambda: self.update_status(
                                "Downloading sndcpy helper APK..."
                            )
                        )
                        try:
                            urllib.request.urlretrieve(SNDCPY_APK_URL, str(local_apk))
                        except Exception as e:
                            self.run_on_main_thread(
                                lambda e=e: messagebox.showerror(
                                    "Download failed",
                                    f"Could not download sndcpy APK: {e}",
                                )
                            )
                            return
                    try:
                        self.run_on_main_thread(
                            lambda: self.update_status(
                                "Installing sndcpy helper APK..."
                            )
                        )
                        self.bridge.install_sndcpy(str(local_apk))
                    except Exception as e:
                        self.run_on_main_thread(
                            lambda e=e: messagebox.showerror(
                                "Install failed", f"sndcpy install failed: {e}"
                            )
                        )
                        return

                try:
                    self.bridge.forward_sndcpy_port(SNDCPY_PORT)
                except Exception as e:
                    LOG.exception("Forward failed: %s", e)
                    self.run_on_main_thread(
                        lambda e=e: messagebox.showerror(
                            "Port forward failed", f"Failed to forward sndcpy port: {e}"
                        )
                    )
                    return

                try:
                    self.bridge.start_sndcpy_capture()
                except Exception as e:
                    LOG.exception("Start sndcpy failed: %s", e)
                    self.run_on_main_thread(
                        lambda e=e: messagebox.showwarning(
                            "sndcpy start failed",
                            f"Could not start sndcpy activity: {e}",
                        )
                    )

                if self.audio_thread:
                    self.audio_thread.stop()
                self.audio_thread = AudioBridgeThread(SNDCPY_PORT)
                self.audio_thread.start()
                self.run_on_main_thread(
                    lambda: self.update_status("PC Audio capture (internal) started.")
                )

            except Exception as e:
                LOG.exception("Audio start failed: %s", e)
                self.run_on_main_thread(
                    lambda e=e: messagebox.showerror("Audio Error", str(e))
                )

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
                    self.premium_status_lbl.configure(
                        text=f"Verified ({res.get('plan')})", fg=OK
                    )
                    self.update_status("Premium license verified")
                else:
                    self.premium_status_lbl.configure(
                        text=f"Invalid: {res.get('error', 'Unknown')}", fg=WARN
                    )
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
                    msg = "\n".join(
                        [f"{i.get('id')}: {i.get('version')}" for i in items]
                    )
                    messagebox.showinfo("Firmwares", msg)

            self.run_on_main_thread(ui)

        threading.Thread(target=task, daemon=True).start()

    def run_on_main_thread(self, func, *args):
        self.after(0, lambda: func(*args))

    def _telemetry_loop(self):
        while getattr(self, "_telemetry_running", False):
            try:
                if self.bridge.serial:
                    self.run_on_main_thread(
                        lambda: self.sign_target.configure(text=self.bridge.serial[:14])
                    )
                else:
                    self.run_on_main_thread(
                        lambda: self.sign_target.configure(text="None")
                    )
            except Exception:
                pass
            finally:
                threading.Event().wait(2.0)

    def destroy(self):
        self._telemetry_running = False
        try:
            self.scrcpy.stop()
        except Exception:
            pass
        try:
            if self.audio_thread:
                self.audio_thread.stop()
        except Exception:
            pass
        super().destroy()
