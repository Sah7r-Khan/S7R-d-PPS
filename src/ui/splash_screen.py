"""
Simple Tkinter splash screen with a small animation.
Used on first-run or regular startup before main window shows.
"""

import tkinter as tk
import time
from typing import Callable

BG = "#050816"
CARD = "#0b1220"
ACCENT = "#00E5FF"
TEXT = "#F8FAFC"


class SplashScreen(tk.Toplevel):
    def __init__(self, parent: tk.Tk, duration: float = 2.5, on_close: Callable = None):
        super().__init__(parent)
        self.parent = parent
        self.duration = duration
        self.on_close = on_close
        self.overrideredirect(True)
        self.configure(bg=BG)
        self._build_ui()
        self.center_window(560, 260)
        self.after(10, self._start_animation)

    def _build_ui(self):
        self.card = tk.Frame(self, bg=CARD, bd=0, relief="flat")
        self.card.place(relx=0.5, rely=0.5, anchor="center", width=520, height=200)

        canvas = tk.Canvas(
            self.card, width=120, height=120, bg=CARD, highlightthickness=0
        )
        canvas.place(x=24, y=40)
        canvas.create_rectangle(4, 4, 116, 116, outline=ACCENT, width=3)
        canvas.create_line(18, 80, 54, 80, fill=ACCENT, width=6)
        canvas.create_line(72, 20, 72, 100, fill="#8B5CF6", width=6)
        canvas.create_line(72, 52, 104, 52, fill="#00FFA3", width=6)

        title = tk.Label(
            self.card,
            text="S7R-d [PPS]",
            bg=CARD,
            fg=TEXT,
            font=("Orbitron", 20, "bold"),
        )
        title.place(x=160, y=48)
        subtitle = tk.Label(
            self.card,
            text="Phone â€¢ PC â€¢ Screen Control Center",
            bg=CARD,
            fg="#9CA3AF",
            font=("Inter", 11),
        )
        subtitle.place(x=160, y=86)

        self.pbar = tk.Canvas(
            self.card, width=360, height=12, bg="#0b1220", highlightthickness=0
        )
        self.pbar.place(x=80, y=140)
        self._bar_rect = self.pbar.create_rectangle(0, 0, 0, 12, fill=ACCENT, width=0)

        self.status = tk.Label(
            self.card, text="Initializing...", bg=CARD, fg="#C7D2FE", font=("Inter", 9)
        )
        self.status.place(x=160, y=160)

    def center_window(self, w: int, h: int):
        self.update_idletasks()
        ws = self.winfo_screenwidth()
        hs = self.winfo_screenheight()
        x = (ws // 2) - (w // 2)
        y = (hs // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _start_animation(self):
        steps = 100
        delay = self.duration / steps
        for i in range(1, steps + 1):
            frac = i / steps
            self.pbar.coords(self._bar_rect, 0, 0, int(360 * frac), 12)
            if i % 10 == 0:
                self.status.configure(text=f"Loading... {int(frac * 100)}%")
            self.update_idletasks()
            time.sleep(delay)
        try:
            if self.on_close:
                self.on_close()
        finally:
            self.destroy()
