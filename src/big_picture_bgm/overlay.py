import ctypes
from ctypes import wintypes
import threading
import time
import tkinter as tk
from tkinter import font as tkfont

# App modules
from .steam import steam_scale_ratio
from .windows import user32

# Click-through, always-on-top banner that shows the current song name
class Overlay:
    KEY_COLOR = "#010101"
    FONT_FAMILIES = ("Motiva Sans Bold", "Motiva Sans")
    FALLBACK_FONT_FAMILY = "Segoe UI"
    FADE_STEP = 0.1

    def __init__(self, get_settings):
        self._get_settings = get_settings

        self._lock = threading.Lock()
        self._text = ""
        self._visible = False
        self._shown_at = 0.0
        self._stop = False
        threading.Thread(target=self._run, daemon=True).start()

    def show(self, text):
        with self._lock:
            self._text = text
            self._visible = True
            self._shown_at = time.monotonic()

    def hide(self):
        with self._lock:
            self._visible = False

    def stop(self):
        self._stop = True

    def _make_click_through(self, root):
        # WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
        user32.GetAncestor.restype = ctypes.c_void_p
        user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        user32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        user32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
        user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
        user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        hwnd = user32.GetAncestor(root.winfo_id(), 2)  # GA_ROOT
        self._hwnd = hwnd
        style = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
        user32.SetWindowLongW(hwnd, -20, style | 0x80 | 0x20 | 0x08000000)

    def _run(self):
        try:
            self._loop()
        except Exception as error:
            # The overlay is cosmetic; never let it take the app down
            print("Overlay disabled: ", error)

    def _load_font(self, root):
        installed = {name.casefold(): name for name in tkfont.families(root)}
        for family in self.FONT_FAMILIES:
            if family.casefold() in installed:
                return installed[family.casefold()]
        return self.FALLBACK_FONT_FAMILY

    def _loop(self):
        root = tk.Tk()
        font_family = self._load_font(root)
        root.withdraw() # Hide the main window on startup
        root.overrideredirect(True) # Remove window decorations (title bar, borders, etc.)
        root.configure(bg=self.KEY_COLOR) # pixels of this color are fully transparent

        # set window on top of all other windows, default window to transparent, set transparent color
        root.attributes("-topmost", True, "-alpha", 0.0, "-transparentcolor", self.KEY_COLOR)

        # get monitor dimensions
        screen_w, screen_h = root.winfo_screenwidth(), root.winfo_screenheight()

        # create text label
        label = tk.Label(root, fg="white", bg=self.KEY_COLOR, padx=int(screen_h / 60), pady=0)
        # center label
        label.place(relx=0.5, rely=0.5, anchor="center")

        state = {"alpha": 0.0, "mapped": False, "text": None, "geometry": None, "height": None}

        def tick():
            with self._lock:
                text, visible, shown_at = self._text, self._visible, self._shown_at
            if self._stop:
                root.destroy()
                return

            settings = self._get_settings()

            expired = settings["overlay_show_duration_ms"] > 0 and time.monotonic() - shown_at >= settings["overlay_show_duration_ms"] / 1000
            want = settings["overlay"] and visible and bool(text) and not expired

            if want:
                # Fixed height (to match Big Picture's bottom bar); the text is sized to fit inside it
                scale = steam_scale_ratio() if settings["overlay_sync_scale"] else 1.0
                h = max(int(screen_h * settings["overlay_height"] / 100 * scale), 16)
                label.place_configure(y=-int(h * settings["overlay_vertical_offset"] / 100))
                if h != state["height"]:
                    label.config(font=(font_family, -(h // 3), "bold"))
                    state["height"] = h
                    state["text"] = None
                if text != state["text"]:
                    label.config(text=text)
                    state["text"] = text
                    root.update_idletasks()
                w = label.winfo_reqwidth()
                x = (screen_w - w) // 2
                y = screen_h - h - int(screen_h * settings["overlay_margin_bottom"] / 100)
                geometry = f"{w}x{h}+{x}+{y}"
                if geometry != state["geometry"]:
                    root.geometry(geometry)
                    state["geometry"] = geometry
                # Tk can leave the window at a stale size/position after changing steam's display scaling; verify against the real window
                if state["mapped"]:
                    rect = wintypes.RECT()
                    user32.GetWindowRect(self._hwnd, ctypes.byref(rect))
                    if (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top) != (x, y, w, h):
                        # HWND_TOPMOST, SWP_NOACTIVATE
                        user32.SetWindowPos(self._hwnd, -1, x, y, w, h, 0x0010)

            target = 1.0 if want else 0.0
            alpha = state["alpha"]
            alpha = min(alpha + self.FADE_STEP, target) if alpha < target else max(alpha - self.FADE_STEP, target)
            state["alpha"] = alpha

            if alpha > 0:
                if not state["mapped"]:
                    root.deiconify()
                    self._make_click_through(root)
                    state["mapped"] = True
                root.attributes("-alpha", alpha, "-topmost", True)
            elif state["mapped"]:
                root.withdraw()
                state["mapped"] = False
            root.after(50, tick)

        tick()
        root.mainloop()

