"""
Feature tabs for S7R-d [PPS]: Dashboard, Scrcpy, ADB Tools, Apps, Files, Media Vault, Firmware.
Mixed into the main window so every tab shares the same bridge, status bar and styling.
"""

import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, filedialog, simpledialog

from core.adb import AdbError
from core.scrcpy import ScrcpyManager, ScrcpyOptions

BG_DARK = "#050816"
BG_CARD = "#111827"
BG_CARD2 = "#1B2436"
ACCENT = "#00E5FF"
ACCENT2 = "#8B5CF6"
TEXT_MAIN = "#F8FAFC"
TEXT_DIM = "#94A3B8"
WARN = "#E0AF68"
OK = "#00FFA3"
DANGER = "#F7768E"

CAPTURE_DIR = Path.home() / "S7R-d Captures"


def make_button(parent, text, command, kind="normal", width=None):
    """Flat button with hover effect. kind: normal | accent | danger."""
    colors = {
        "normal": (BG_CARD2, TEXT_MAIN, "#27324A"),
        "accent": (ACCENT, "#031018", "#5CF0FF"),
        "danger": ("#3A1822", DANGER, "#55202F"),
    }
    bg, fg, hover = colors[kind]
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover,
        activeforeground=fg,
        relief="flat",
        bd=0,
        padx=12,
        pady=7,
        cursor="hand2",
        font=("Inter", 10, "bold"),
        highlightthickness=0,
    )
    if width:
        btn.configure(width=width)
    btn.bind("<Enter>", lambda e: btn.configure(bg=hover))
    btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
    return btn


def card(parent, title=None):
    frame = tk.Frame(
        parent,
        bg=BG_CARD,
        padx=12,
        pady=10,
        highlightthickness=1,
        highlightbackground="#1F2A44",
    )
    if title:
        tk.Label(
            frame, text=title.upper(), bg=BG_CARD, fg=ACCENT, font=("Inter", 9, "bold")
        ).pack(anchor="w", pady=(0, 8))
    return frame


def heading(parent, text, sub=None):
    tk.Label(
        parent, text=text, bg=BG_DARK, fg=TEXT_MAIN, font=("Inter", 15, "bold")
    ).pack(anchor="nw", padx=14, pady=(12, 0))
    if sub:
        tk.Label(parent, text=sub, bg=BG_DARK, fg=TEXT_DIM, font=("Inter", 9)).pack(
            anchor="nw", padx=14, pady=(0, 8)
        )


def styled_listbox(parent, height=8):
    lb = tk.Listbox(
        parent,
        bg=BG_DARK,
        fg=TEXT_MAIN,
        height=height,
        bd=0,
        highlightthickness=0,
        selectbackground=ACCENT,
        selectforeground="#031018",
        activestyle="none",
        font=("Inter", 10),
    )
    return lb


class ToolsMixin:
    # ------------------------------------------------------------------ helpers
    def _bg(self, work, done=None, busy=None, error_title="ADB"):
        """Run work() off the UI thread; call done(result) on the UI thread."""
        if busy:
            self.update_status(busy)

        def task():
            try:
                result = work()
            except (AdbError, OSError, RuntimeError, FileNotFoundError) as e:
                self.run_on_main_thread(lambda e=e: self._fail(error_title, e))
                return
            except Exception as e:  # keep the UI alive on unexpected errors
                self.run_on_main_thread(lambda e=e: self._fail(error_title, e))
                return
            if done:
                self.run_on_main_thread(lambda: done(result))

        threading.Thread(target=task, daemon=True).start()

    def _fail(self, title, err):
        self.update_status(f"{title} error")
        messagebox.showerror(title, str(err))

    def _need_device(self) -> bool:
        if not self.bridge.available():
            messagebox.showerror(
                "ADB missing",
                "ADB was not found. Install platform-tools or place adb in ~/.s7rd_control_center/bin",
            )
            return False
        if not self.bridge.serial:
            messagebox.showinfo("No device", "Select a device on the Dashboard first.")
            return False
        return True

    # ------------------------------------------------------------------ dashboard
    def _build_dashboard(self, parent):
        heading(
            parent,
            "Dashboard",
            "Connect a device, see its health, jump straight to a tool.",
        )
        top = tk.Frame(parent, bg=BG_DARK)
        top.pack(fill="x", padx=12, pady=4)

        dev = card(top, "Devices")
        dev.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.dev_list = styled_listbox(dev, height=5)
        self.dev_list.pack(fill="x")
        self.dev_list.bind("<<ListboxSelect>>", self._on_device_selected)
        row = tk.Frame(dev, bg=BG_CARD)
        row.pack(fill="x", pady=(8, 0))
        make_button(row, "Refresh", self._refresh_device_list, "accent").pack(
            side="left"
        )
        make_button(row, "Restart ADB", self._adb_restart).pack(side="left", padx=6)

        wifi = card(top, "Wireless")
        wifi.pack(side="right", fill="y")
        self.wifi_ip = tk.Entry(
            wifi,
            bg=BG_DARK,
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
            width=18,
        )
        self.wifi_ip.insert(0, "192.168.")
        self.wifi_ip.pack(fill="x", ipady=5)
        make_button(wifi, "Connect", self._wifi_connect, "accent").pack(
            fill="x", pady=(8, 0)
        )
        make_button(wifi, "Disconnect", self._wifi_disconnect).pack(
            fill="x", pady=(4, 0)
        )

        info = card(parent, "Device info")
        info.pack(fill="x", padx=12, pady=8)
        self.info_vars = {}
        grid = tk.Frame(info, bg=BG_CARD)
        grid.pack(fill="x")
        for i, key in enumerate(
            [
                "Model",
                "Brand",
                "Android",
                "SDK",
                "Screen",
                "Battery",
                "Charging",
                "Storage",
            ]
        ):
            cell = tk.Frame(grid, bg=BG_CARD2, padx=10, pady=8)
            cell.grid(row=i // 4, column=i % 4, padx=4, pady=4, sticky="nsew")
            grid.grid_columnconfigure(i % 4, weight=1)
            tk.Label(cell, text=key, bg=BG_CARD2, fg=TEXT_DIM, font=("Inter", 8)).pack(
                anchor="w"
            )
            var = tk.StringVar(value="-")
            tk.Label(
                cell,
                textvariable=var,
                bg=BG_CARD2,
                fg=TEXT_MAIN,
                font=("Inter", 11, "bold"),
            ).pack(anchor="w")
            self.info_vars[key] = var

        quick = card(parent, "Quick actions")
        quick.pack(fill="x", padx=12, pady=(0, 8))
        qrow = tk.Frame(quick, bg=BG_CARD)
        qrow.pack(fill="x")
        make_button(qrow, "Start Mirroring", self._scrcpy_start, "accent").pack(
            side="left", padx=(0, 6)
        )
        make_button(qrow, "Screenshot", self._take_screenshot).pack(side="left", padx=6)
        make_button(qrow, "Install APK", self._install_apk).pack(side="left", padx=6)
        make_button(qrow, "Open Captures", self._open_captures).pack(
            side="left", padx=6
        )

    def _refresh_device_list(self):
        def work():
            return self.bridge.list_devices() if self.bridge.available() else []

        def done(devices):
            self.devices = devices
            self.dev_list.delete(0, tk.END)
            for serial, state, mode in devices:
                self.dev_list.insert(tk.END, f"{serial}   {state}   [{mode}]")
            ready = [d for d in devices if d[1] == "device"]
            if len(ready) == 1:
                self.dev_list.selection_set(0)
                self._select_device(ready[0][0])
            elif not devices:
                self.bridge.set_serial(None)
                self._clear_info()
            self.update_status(f"Found {len(devices)} device(s).")

        self._bg(work, done, "Looking for devices...", "Device refresh")

    def _on_device_selected(self, _evt=None):
        sel = self.dev_list.curselection()
        if sel and sel[0] < len(getattr(self, "devices", [])):
            serial, state, _ = self.devices[sel[0]]
            if state == "device":
                self._select_device(serial)
            else:
                messagebox.showwarning(
                    "Device not ready",
                    f"{serial} is '{state}'. Unlock the phone and accept the USB debugging prompt.",
                )

    def _select_device(self, serial):
        self.bridge.set_serial(serial)
        self.update_status(f"Target: {serial}")

        def work():
            info = self.bridge.device_info()
            info["Storage"] = self.bridge.storage()
            return info

        def done(info):
            for k, var in self.info_vars.items():
                var.set(info.get(k) or "-")

        self._bg(work, done, error_title="Device info")

    def _clear_info(self):
        for var in self.info_vars.values():
            var.set("-")

    def _adb_restart(self):
        self._bg(
            self.bridge.restart_server,
            lambda r: (
                self.update_status("ADB server restarted."),
                self._refresh_device_list(),
            ),
            "Restarting ADB...",
            "ADB restart",
        )

    def _wifi_connect(self):
        target = self.wifi_ip.get().strip()
        if not target:
            return
        host, _, port = target.partition(":")
        self._bg(
            lambda: self.bridge.connect_wifi(host, int(port or 5555)),
            lambda msg: (self.update_status(msg), self._refresh_device_list()),
            f"Connecting to {target}...",
            "Wi-Fi connect",
        )

    def _wifi_disconnect(self):
        self._bg(
            self.bridge.disconnect_wifi,
            lambda msg: (
                self.update_status(msg or "Disconnected."),
                self._refresh_device_list(),
            ),
            error_title="Wi-Fi disconnect",
        )

    def _enable_wireless(self):
        """Switch the USB-connected phone to TCP/IP mode and fill in its IP."""
        if not self._need_device():
            return

        def work():
            ip = self.bridge.device_ip()
            self.bridge.enable_tcpip(5555)
            return ip

        def done(ip):
            if ip:
                self.wifi_ip.delete(0, tk.END)
                self.wifi_ip.insert(0, f"{ip}:5555")
                self.update_status(
                    f"Wireless ready at {ip}:5555. Unplug USB and press Connect."
                )
            else:
                self.update_status(
                    "Wireless mode on. Could not read the phone's Wi-Fi address."
                )

        self._bg(work, done, "Enabling wireless debugging...", "Wireless")

    # ------------------------------------------------------------------ scrcpy
    def _build_scrcpy(self, parent):
        heading(
            parent,
            "Scrcpy Mirror",
            "Low-latency screen mirroring and recording, controlled from your PC.",
        )
        self.scrcpy = ScrcpyManager()

        status = tk.Frame(parent, bg=BG_DARK)
        status.pack(fill="x", padx=14)
        self.scrcpy_state = tk.Label(
            status, text="", bg=BG_DARK, font=("Inter", 10, "bold")
        )
        self.scrcpy_state.pack(side="left")

        body = tk.Frame(parent, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=12, pady=8)

        video = card(body, "Video")
        video.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.sc_size = tk.StringVar(value="Native")
        self.sc_bitrate = tk.StringVar(value="8 Mbps")
        self.sc_fps = tk.StringVar(value="Default")
        for label, var, values in (
            (
                "Resolution",
                self.sc_size,
                ["Native", "1920", "1600", "1280", "1024", "800"],
            ),
            (
                "Bitrate",
                self.sc_bitrate,
                ["2 Mbps", "4 Mbps", "8 Mbps", "16 Mbps", "24 Mbps", "32 Mbps"],
            ),
            ("Max FPS", self.sc_fps, ["Default", "30", "60", "90", "120"]),
        ):
            row = tk.Frame(video, bg=BG_CARD)
            row.pack(fill="x", pady=4)
            tk.Label(
                row, text=label, bg=BG_CARD, fg=TEXT_DIM, width=11, anchor="w"
            ).pack(side="left")
            ttk.Combobox(
                row, textvariable=var, values=values, state="readonly", width=12
            ).pack(side="left")
        tk.Label(video, text="Record to file (optional)", bg=BG_CARD, fg=TEXT_DIM).pack(
            anchor="w", pady=(10, 2)
        )
        rec_row = tk.Frame(video, bg=BG_CARD)
        rec_row.pack(fill="x")
        self.sc_record = tk.Entry(
            rec_row, bg=BG_DARK, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, relief="flat"
        )
        self.sc_record.pack(side="left", fill="x", expand=True, ipady=5)
        make_button(rec_row, "Browse", self._scrcpy_browse_record).pack(
            side="left", padx=(6, 0)
        )

        opts = card(body, "Options")
        opts.pack(side="right", fill="both", expand=True)
        self.sc_flags = {}
        for key, label, default in (
            ("stay_awake", "Keep device awake", True),
            ("turn_screen_off", "Turn phone screen off", False),
            ("show_touches", "Show touches", False),
            ("always_on_top", "Window always on top", False),
            ("fullscreen", "Fullscreen", False),
            ("borderless", "Borderless window", False),
            ("no_audio", "Disable audio forwarding", False),
            ("no_control", "View only (no input)", False),
        ):
            var = tk.BooleanVar(value=default)
            self.sc_flags[key] = var
            tk.Checkbutton(
                opts,
                text=label,
                variable=var,
                bg=BG_CARD,
                fg=TEXT_MAIN,
                selectcolor=BG_DARK,
                activebackground=BG_CARD,
                activeforeground=TEXT_MAIN,
                command=self._scrcpy_preview,
                anchor="w",
                bd=0,
                highlightthickness=0,
            ).pack(fill="x", pady=1)

        for var in (self.sc_size, self.sc_bitrate, self.sc_fps):
            var.trace_add("write", lambda *_: self._scrcpy_preview())

        actions = tk.Frame(parent, bg=BG_DARK)
        actions.pack(fill="x", padx=12)
        make_button(actions, "Start Mirroring", self._scrcpy_start, "accent").pack(
            side="left"
        )
        make_button(actions, "Stop", self._scrcpy_stop, "danger").pack(
            side="left", padx=8
        )
        make_button(actions, "Record Only", self._scrcpy_record_only).pack(side="left")
        make_button(actions, "Re-check scrcpy", self._scrcpy_recheck).pack(side="right")

        self.sc_preview = tk.Label(
            parent,
            text="",
            bg=BG_DARK,
            fg=TEXT_DIM,
            font=("Consolas", 9),
            justify="left",
            wraplength=900,
            anchor="w",
        )
        self.sc_preview.pack(fill="x", padx=14, pady=8)
        self._scrcpy_recheck()

    def _scrcpy_options(self) -> ScrcpyOptions:
        size = self.sc_size.get()
        fps = self.sc_fps.get()
        return ScrcpyOptions(
            max_size=0 if size == "Native" else int(size),
            bitrate_mbps=int(self.sc_bitrate.get().split()[0]),
            max_fps=0 if fps == "Default" else int(fps),
            stay_awake=self.sc_flags["stay_awake"].get(),
            turn_screen_off=self.sc_flags["turn_screen_off"].get(),
            show_touches=self.sc_flags["show_touches"].get(),
            always_on_top=self.sc_flags["always_on_top"].get(),
            fullscreen=self.sc_flags["fullscreen"].get(),
            borderless=self.sc_flags["borderless"].get(),
            no_audio=self.sc_flags["no_audio"].get(),
            no_control=self.sc_flags["no_control"].get(),
            record_path=self.sc_record.get().strip(),
        )

    def _scrcpy_preview(self):
        args = self.scrcpy.build_args(self._scrcpy_options(), self.bridge.serial)
        self.sc_preview.configure(text="scrcpy " + " ".join(args))

    def _scrcpy_recheck(self):
        self.scrcpy.refresh()
        if self.scrcpy.available():
            self.scrcpy_state.configure(
                text=f"READY  -  {self.scrcpy.version() or 'scrcpy'}", fg=OK
            )
        else:
            self.scrcpy_state.configure(
                text="scrcpy NOT FOUND  -  install it or put it in ~/.s7rd_control_center/bin",
                fg=DANGER,
            )
        self._scrcpy_preview()

    def _scrcpy_browse_record(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".mp4",
            filetypes=[("MP4 video", "*.mp4"), ("MKV video", "*.mkv")],
            initialdir=str(CAPTURE_DIR if CAPTURE_DIR.exists() else Path.home()),
        )
        if path:
            self.sc_record.delete(0, tk.END)
            self.sc_record.insert(0, path)
            self._scrcpy_preview()

    def _scrcpy_start(self):
        if not self._need_device():
            return
        if not self.scrcpy.available():
            messagebox.showerror(
                "scrcpy missing",
                "scrcpy was not found. Install it from github.com/Genymobile/scrcpy.",
            )
            return
        opts = self._scrcpy_options()
        self._bg(
            lambda: self.scrcpy.start(opts, self.bridge.serial),
            lambda cmd: self.update_status(
                "Mirroring started. Close the scrcpy window or press Stop to end."
            ),
            "Starting scrcpy...",
            "scrcpy",
        )

    def _scrcpy_record_only(self):
        if not self.sc_record.get().strip():
            self._scrcpy_browse_record()
        if self.sc_record.get().strip():
            self._scrcpy_start()

    def _scrcpy_stop(self):
        self.scrcpy.stop()
        self.update_status("scrcpy stopped.")

    # ------------------------------------------------------------------ ADB tools
    def _build_adb_tools(self, parent):
        heading(parent, "ADB Tools", "One-tap controls for the connected device.")
        body = tk.Frame(parent, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=12)

        left = tk.Frame(body, bg=BG_DARK)
        left.pack(side="left", fill="y", padx=(0, 8))

        nav = card(left, "Navigation")
        nav.pack(fill="x", pady=(0, 8))
        r = tk.Frame(nav, bg=BG_CARD)
        r.pack()
        for text, key in (("Back", "back"), ("Home", "home"), ("Recents", "recents")):
            make_button(r, text, lambda k=key: self._key(k), width=8).pack(
                side="left", padx=3, pady=2
            )

        media = card(left, "Volume & media")
        media.pack(fill="x", pady=(0, 8))
        r1 = tk.Frame(media, bg=BG_CARD)
        r1.pack()
        for text, key in (("Vol -", "vol_down"), ("Mute", "mute"), ("Vol +", "vol_up")):
            make_button(r1, text, lambda k=key: self._key(k), width=8).pack(
                side="left", padx=3, pady=2
            )
        r2 = tk.Frame(media, bg=BG_CARD)
        r2.pack()
        for text, key in (
            ("Prev", "prev"),
            ("Play/Pause", "play_pause"),
            ("Next", "next"),
        ):
            make_button(r2, text, lambda k=key: self._key(k), width=8).pack(
                side="left", padx=3, pady=2
            )

        power = card(left, "Power")
        power.pack(fill="x", pady=(0, 8))
        r3 = tk.Frame(power, bg=BG_CARD)
        r3.pack()
        make_button(r3, "Wake", lambda: self._key("wake"), width=8).pack(
            side="left", padx=3, pady=2
        )
        make_button(r3, "Power", lambda: self._key("power"), width=8).pack(
            side="left", padx=3, pady=2
        )
        make_button(r3, "Reboot", lambda: self._reboot(""), "danger", width=8).pack(
            side="left", padx=3, pady=2
        )

        right = tk.Frame(body, bg=BG_DARK)
        right.pack(side="right", fill="both", expand=True)

        cap = card(right, "Capture & logs")
        cap.pack(fill="x", pady=(0, 8))
        cr = tk.Frame(cap, bg=BG_CARD)
        cr.pack(fill="x")
        make_button(cr, "Screenshot", self._take_screenshot, "accent").pack(
            side="left", padx=(0, 6)
        )
        make_button(cr, "Save Logcat", self._save_logcat).pack(side="left", padx=6)
        make_button(cr, "Open Captures", self._open_captures).pack(side="left", padx=6)
        make_button(cr, "Go Wireless", self._enable_wireless).pack(side="left", padx=6)

        text = tk.Frame(right, bg=BG_DARK)
        text.pack(fill="x", pady=(0, 8))
        t = card(text, "Send text to phone")
        t.pack(fill="x")
        tr = tk.Frame(t, bg=BG_CARD)
        tr.pack(fill="x")
        self.send_text_ent = tk.Entry(
            tr, bg=BG_DARK, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, relief="flat"
        )
        self.send_text_ent.pack(side="left", fill="x", expand=True, ipady=5)
        make_button(tr, "Send", self._send_text).pack(side="left", padx=(6, 0))

        sh = card(right, "ADB shell")
        sh.pack(fill="both", expand=True)
        sr = tk.Frame(sh, bg=BG_CARD)
        sr.pack(fill="x")
        self.shell_ent = tk.Entry(
            sr,
            bg=BG_DARK,
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
            font=("Consolas", 10),
        )
        self.shell_ent.pack(side="left", fill="x", expand=True, ipady=5)
        self.shell_ent.bind("<Return>", lambda e: self._run_shell())
        make_button(sr, "Run", self._run_shell, "accent").pack(side="left", padx=(6, 0))
        self.shell_out = tk.Text(
            sh,
            bg=BG_DARK,
            fg=OK,
            height=8,
            relief="flat",
            font=("Consolas", 9),
            insertbackground=TEXT_MAIN,
        )
        self.shell_out.pack(fill="both", expand=True, pady=(8, 0))

    def _key(self, name):
        if self._need_device():
            self._bg(
                lambda: self.bridge.key(name),
                lambda r: self.update_status(f"Sent {name}."),
                error_title="Key",
            )

    def _send_text(self):
        text = self.send_text_ent.get()
        if text and self._need_device():
            self._bg(
                lambda: self.bridge.type_text(text),
                lambda r: self.update_status("Text sent."),
                error_title="Send text",
            )

    def _reboot(self, mode):
        if not self._need_device():
            return
        label = {
            "": "normally",
            "recovery": "into recovery",
            "bootloader": "into the bootloader",
        }[mode]
        if messagebox.askyesno(
            "Reboot device", f"Reboot {self.bridge.serial} {label}?"
        ):
            self._bg(
                lambda: self.bridge.reboot(mode),
                lambda r: self.update_status("Reboot command sent."),
                error_title="Reboot",
            )

    def _take_screenshot(self):
        if not self._need_device():
            return

        def done(path):
            if path:
                self.update_status(f"Screenshot saved: {path}")
                self._refresh_vault()
            else:
                messagebox.showerror("Screenshot", "Could not capture the screen.")

        self._bg(
            lambda: self.bridge.save_screenshot(str(CAPTURE_DIR)),
            done,
            "Capturing screen...",
            "Screenshot",
        )

    def _save_logcat(self):
        if not self._need_device():
            return

        def work():
            CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
            import time as _t

            out = CAPTURE_DIR / _t.strftime("S7R-d_logcat_%Y%m%d_%H%M%S.txt")
            out.write_text(self.bridge.logcat_snapshot(500), encoding="utf-8")
            return str(out)

        self._bg(
            work,
            lambda p: self.update_status(f"Logcat saved: {p}"),
            "Reading logcat...",
            "Logcat",
        )

    def _run_shell(self):
        cmd = self.shell_ent.get().strip()
        if not cmd or not self._need_device():
            return

        def done(out):
            self.shell_out.insert(tk.END, f"$ {cmd}\n{out}\n")
            self.shell_out.see(tk.END)

        self._bg(lambda: self.bridge.shell(cmd, timeout=30), done, error_title="Shell")

    def _open_captures(self):
        CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
        self._open_path(CAPTURE_DIR)

    @staticmethod
    def _open_path(path):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(path))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as e:
            messagebox.showerror("Open folder", str(e))

    # ------------------------------------------------------------------ apps
    def _build_apps(self, parent):
        heading(parent, "Apps", "Install, launch and manage packages on the device.")
        bar = tk.Frame(parent, bg=BG_DARK)
        bar.pack(fill="x", padx=12, pady=4)
        self.app_filter = tk.StringVar()
        self.app_filter.trace_add("write", lambda *_: self._apply_app_filter())
        tk.Entry(
            bar,
            textvariable=self.app_filter,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
        ).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.app_all = tk.BooleanVar(value=False)
        tk.Checkbutton(
            bar,
            text="Include system apps",
            variable=self.app_all,
            bg=BG_DARK,
            fg=TEXT_MAIN,
            selectcolor=BG_CARD,
            activebackground=BG_DARK,
            activeforeground=TEXT_MAIN,
            bd=0,
            highlightthickness=0,
        ).pack(side="left", padx=6)
        make_button(bar, "Refresh", self._refresh_apps, "accent").pack(side="left")

        body = tk.Frame(parent, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=12, pady=6)
        listf = card(body)
        listf.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.app_list = styled_listbox(listf, height=14)
        self.app_list.pack(fill="both", expand=True)
        self._all_packages = []

        side = tk.Frame(body, bg=BG_DARK)
        side.pack(side="right", fill="y")
        make_button(side, "Install APK", self._install_apk, "accent").pack(
            fill="x", pady=3
        )
        make_button(side, "Launch", lambda: self._app_action("launch")).pack(
            fill="x", pady=3
        )
        make_button(side, "Force Stop", lambda: self._app_action("stop")).pack(
            fill="x", pady=3
        )
        make_button(
            side, "Clear Data", lambda: self._app_action("clear"), "danger"
        ).pack(fill="x", pady=3)
        make_button(
            side, "Uninstall", lambda: self._app_action("uninstall"), "danger"
        ).pack(fill="x", pady=3)

    def _refresh_apps(self):
        if not self._need_device():
            return
        self._bg(
            lambda: self.bridge.list_packages(third_party=not self.app_all.get()),
            lambda pk: (
                setattr(self, "_all_packages", pk),
                self._apply_app_filter(),
                self.update_status(f"{len(pk)} apps."),
            ),
            "Reading apps...",
            "Apps",
        )

    def _apply_app_filter(self):
        q = self.app_filter.get().lower().strip()
        self.app_list.delete(0, tk.END)
        for pkg in self._all_packages:
            if q in pkg.lower():
                self.app_list.insert(tk.END, pkg)

    def _app_action(self, action):
        sel = self.app_list.curselection()
        if not sel or not self._need_device():
            if not sel:
                messagebox.showinfo("Apps", "Select an app first.")
            return
        pkg = self.app_list.get(sel[0])
        if action in ("clear", "uninstall"):
            what = "Delete ALL data of" if action == "clear" else "Uninstall"
            if not messagebox.askyesno("Confirm", f"{what} {pkg}?"):
                return
        work = {
            "launch": lambda: self.bridge.launch(pkg),
            "stop": lambda: self.bridge.force_stop(pkg),
            "clear": lambda: self.bridge.clear_data(pkg),
            "uninstall": lambda: self.bridge.uninstall(pkg),
        }[action]

        def done(_):
            self.update_status(f"{action} OK: {pkg}")
            if action == "uninstall":
                self._refresh_apps()

        self._bg(work, done, error_title="Apps")

    def _install_apk(self):
        if not self._need_device():
            return
        path = filedialog.askopenfilename(
            title="Choose an APK", filetypes=[("Android package", "*.apk")]
        )
        if path:
            self._bg(
                lambda: self.bridge.install_apk(path),
                lambda r: self.update_status(f"Install: {r}"),
                f"Installing {Path(path).name}...",
                "Install APK",
            )

    # ------------------------------------------------------------------ files
    def _build_files(self, parent):
        heading(
            parent, "File Explorer", "Browse the phone's storage, copy files both ways."
        )
        self.remote_path = tk.StringVar(value="/sdcard")
        bar = tk.Frame(parent, bg=BG_DARK)
        bar.pack(fill="x", padx=12, pady=4)
        make_button(bar, "Up", self._files_up).pack(side="left")
        ent = tk.Entry(
            bar,
            textvariable=self.remote_path,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
        )
        ent.pack(side="left", fill="x", expand=True, ipady=6, padx=8)
        ent.bind("<Return>", lambda e: self._files_refresh())
        make_button(bar, "Go", self._files_refresh, "accent").pack(side="left")

        body = tk.Frame(parent, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=12, pady=6)
        listf = card(body)
        listf.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.file_list = styled_listbox(listf, height=14)
        self.file_list.pack(fill="both", expand=True)
        self.file_list.bind("<Double-Button-1>", lambda e: self._files_open())
        self._file_items = []

        side = tk.Frame(body, bg=BG_DARK)
        side.pack(side="right", fill="y")
        make_button(side, "Open", self._files_open).pack(fill="x", pady=3)
        make_button(side, "Pull to PC", self._files_pull, "accent").pack(
            fill="x", pady=3
        )
        make_button(side, "Push file", self._files_push).pack(fill="x", pady=3)
        make_button(side, "New folder", self._files_mkdir).pack(fill="x", pady=3)
        make_button(side, "Delete", self._files_delete, "danger").pack(fill="x", pady=3)

    def _remote_join(self, name):
        return self.remote_path.get().rstrip("/") + "/" + name

    def _files_refresh(self):
        if not self._need_device():
            return

        def done(items):
            self._file_items = items
            self.file_list.delete(0, tk.END)
            for name, is_dir in items:
                self.file_list.insert(tk.END, ("[ ]  " if is_dir else "      ") + name)
            self.update_status(f"{len(items)} item(s) in {self.remote_path.get()}")

        self._bg(
            lambda: self.bridge.list_dir(self.remote_path.get()),
            done,
            error_title="Files",
        )

    def _files_up(self):
        parent = self.remote_path.get().rstrip("/").rsplit("/", 1)[0] or "/"
        self.remote_path.set(parent)
        self._files_refresh()

    def _selected_file(self):
        sel = self.file_list.curselection()
        return self._file_items[sel[0]] if sel else None

    def _files_open(self):
        item = self._selected_file()
        if item and item[1]:
            self.remote_path.set(self._remote_join(item[0]))
            self._files_refresh()

    def _files_pull(self):
        item = self._selected_file()
        if not item or not self._need_device():
            return
        dest = filedialog.askdirectory(title="Save to folder")
        if dest:
            remote = self._remote_join(item[0])
            self._bg(
                lambda: self.bridge.pull(remote, dest),
                lambda r: self.update_status(f"Pulled {item[0]}"),
                f"Pulling {item[0]}...",
                "Pull",
            )

    def _files_push(self):
        if not self._need_device():
            return
        path = filedialog.askopenfilename(title="Choose a file to send")
        if path:
            remote = self.remote_path.get().rstrip("/") + "/"
            self._bg(
                lambda: self.bridge.push(path, remote),
                lambda r: (
                    self.update_status(f"Pushed {Path(path).name}"),
                    self._files_refresh(),
                ),
                f"Pushing {Path(path).name}...",
                "Push",
            )

    def _files_mkdir(self):
        name = simpledialog.askstring("New folder", "Folder name:")
        if name and self._need_device():
            remote = self._remote_join(name)
            self._bg(
                lambda: self.bridge.mkdir_remote(remote),
                lambda r: self._files_refresh(),
                error_title="New folder",
            )

    def _files_delete(self):
        item = self._selected_file()
        if not item or not self._need_device():
            return
        remote = self._remote_join(item[0])
        if messagebox.askyesno(
            "Delete", f"Permanently delete {remote} from the phone?"
        ):
            self._bg(
                lambda: self.bridge.delete_remote(remote),
                lambda r: self._files_refresh(),
                error_title="Delete",
            )

    # ------------------------------------------------------------------ media vault + firmware
    def _build_vault(self, parent):
        heading(parent, "Media Vault", "Everything you captured: screenshots and logs.")
        bar = tk.Frame(parent, bg=BG_DARK)
        bar.pack(fill="x", padx=12, pady=4)
        make_button(bar, "Refresh", self._refresh_vault, "accent").pack(side="left")
        make_button(bar, "Open Folder", self._open_captures).pack(side="left", padx=6)
        listf = card(parent)
        listf.pack(fill="both", expand=True, padx=12, pady=8)
        self.vault_list = styled_listbox(listf, height=14)
        self.vault_list.pack(fill="both", expand=True)
        self._refresh_vault()

    def _refresh_vault(self):
        if not hasattr(self, "vault_list"):
            return
        self.vault_list.delete(0, tk.END)
        if CAPTURE_DIR.exists():
            for f in sorted(CAPTURE_DIR.iterdir(), reverse=True):
                if f.is_file():
                    self.vault_list.insert(tk.END, f.name)
        if self.vault_list.size() == 0:
            self.vault_list.insert(
                tk.END, "No captures yet. Use Screenshot or record with scrcpy."
            )

    def _build_firmware(self, parent):
        heading(
            parent,
            "Firmware & Boot",
            "Boot modes and build details. Be careful: these restart the phone.",
        )
        info = card(parent, "Build")
        info.pack(fill="x", padx=12, pady=6)
        self.fw_build = tk.Label(
            info,
            text="Select a device on the Dashboard.",
            bg=BG_CARD,
            fg=TEXT_MAIN,
            justify="left",
            anchor="w",
        )
        self.fw_build.pack(fill="x")
        make_button(info, "Read build info", self._fw_read).pack(
            anchor="w", pady=(8, 0)
        )
        boot = card(parent, "Boot modes")
        boot.pack(fill="x", padx=12, pady=6)
        row = tk.Frame(boot, bg=BG_CARD)
        row.pack(fill="x")
        make_button(
            row, "Reboot to Recovery", lambda: self._reboot("recovery"), "danger"
        ).pack(side="left", padx=(0, 6))
        make_button(
            row, "Reboot to Bootloader", lambda: self._reboot("bootloader"), "danger"
        ).pack(side="left", padx=6)
        make_button(row, "List Firmwares (Premium)", self._premium_list_firmwares).pack(
            side="left", padx=6
        )

    def _fw_read(self):
        if not self._need_device():
            return

        def done(info):
            self.fw_build.configure(
                text="\n".join(
                    f"{k}: {info.get(k) or '-'}"
                    for k in ("Brand", "Model", "Android", "SDK", "Build", "ABI")
                )
            )

        self._bg(self.bridge.device_info, done, error_title="Build info")
