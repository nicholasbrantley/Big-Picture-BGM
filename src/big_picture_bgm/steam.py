from pathlib import Path
import re
import time
import winreg

# App modules
from .windows import foreground_window_title

_steam_scale_cache = {"checked": 0.0, "mtime": None, "ratio": 1.0}

# Get Steam's active game ID (0 = no game running)
def running_app_id():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            return winreg.QueryValueEx(key, "RunningAppID")[0]
    except OSError:
        return 0

# Big Picture's Display Scaling relative to Steam's automatic scaling for the current display (1.0 if unknown)
def steam_scale_ratio():
    cache = _steam_scale_cache
    now = time.monotonic()
    if now - cache["checked"] < 1.0:
        return cache["ratio"]
    cache["checked"] = now
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            steam_dir = Path(winreg.QueryValueEx(key, "SteamPath")[0])
        path = steam_dir / "config" / "config.vdf"
        mtime = path.stat().st_mtime
        if mtime == cache["mtime"]:
            return cache["ratio"]
        cache["mtime"] = mtime
        text = path.read_text(encoding="utf-8", errors="replace")
        block = re.search(r'"display"\s*\{\s*"Current"\s*\{(.*?)\}', text, re.DOTALL).group(1)
        scale = float(re.search(r'"ScaleFactor"\s+"([\d.]+)"', block).group(1))
        auto = float(re.search(r'"AutoScaleFactor"\s+"([\d.]+)"', block).group(1))
        cache["ratio"] = scale / auto if scale > 0 and auto > 0 else 1.0
    except (OSError, AttributeError, ValueError):
        cache["ratio"] = 1.0
    return cache["ratio"]


# Check if foreground window is the Steam Big Picture menu and no game is running
def in_menu(window_title):
    return foreground_window_title() == window_title and running_app_id() == 0