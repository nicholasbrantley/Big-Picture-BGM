# ---------------------------------------------------------------------------
# Big Picture BGM
# ---------------------------------------------------------------------------
# A small utility that plays bgm in Steam Big Picture Mode's menus.
# For Windows only.
#
# Created by Nicholas Brantley.
# 
# Setup:  py -m pip install pygame-ce mutagen pystray pillow
# BUILD command: py -m PyInstaller --onefile --noconsole --hidden-import pystray._win32 --add-data "tray_icon.png;." --icon tray_icon.png --name BigPictureBGM bigpicture_bgm.pyw

import ctypes
import json
import random
import sys
import threading
import time
import winreg
from pathlib import Path
import mutagen
import pygame
import pystray
from PIL import Image

# Current App directory
APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
# Allowed music file extensions
EXTENSIONS = {".mp3", ".ogg", ".flac", ".wav"}
# Windows user32 DLL for GUI interactions
user32 = ctypes.windll.user32
# icons for MessageBox
MB_ICONWARNING = 0x30
MB_ICONERROR = 0x10
# Bundled files live in PyInstaller's temp folder when frozen, next to the script otherwise
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

# Settings.json defaults/fallbacks
DEFAULTS = {
    "music_folder": "music",                    # relative to the .exe (or could be a full path)
    "window_title": "Steam Big Picture Mode",   # BPM's window title (used to match foreground window)
    "volume": 0.4,                              # 0.0 to 1.0
    "resume_delay_seconds": 1.5,                # seconds in the menu before music starts
    "fade_seconds": 0.5,                        # start/pause/resume fade duration
    "crossfade_seconds": 3.0,                   # crossfade duration between songs
}

muted = False

# Notification
def notify(text):
    # shows a non-blocking popup message.
    # Args: MessageBox owner window (none), message, caption, icon
    threading.Thread(target=user32.MessageBoxW, args=(None, text, "Big Picture BGM", MB_ICONWARNING), daemon=True).start()

def load_settings(fallback):
    # Load settings from settings.json; create file if missing; fallback to defaults if invalid
    settings = dict(DEFAULTS)
    path = APP_DIR / "settings.json"
    problems = []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("the top level must be a JSON object")
    except FileNotFoundError:
        try:
            # Create the settings.json file with default settings if it doesn't exist
            path.write_text(json.dumps(DEFAULTS, indent=4), encoding="utf-8")
        except OSError:
            # Failed to create the settings.json file, ignore and continue with defaults
            pass
        return settings
    except (OSError, ValueError) as error:
        # Failed to read the settings.json file, notify the user and continue with fallback settings
        notify(f"Could not read settings.json, keeping the current settings.\n\n{error}")
        return dict(fallback)

    # Process each setting from the loaded data and validate it against the defaults
    for key, value in data.items():
        default = DEFAULTS.get(key)
        if default is None:
            problems.append(f"unknown setting '{key}'")
        elif isinstance(default, str) and isinstance(value, str) and value.strip():
            settings[key] = value
        elif (isinstance(default, float) and isinstance(value, (int, float))
              and not isinstance(value, bool) and value >= 0):
            settings[key] = float(value)
        else:
            problems.append(f"invalid value for '{key}'")
            settings[key] = fallback[key]
    settings["volume"] = min(settings["volume"], 1.0)
    if problems:
        notify("Ignored in settings.json:\n- " + "\n- ".join(problems))
    return settings

# Applies loaded settings to global variables
def apply_settings(settings):
    global SETTINGS, MUSIC_DIR, WINDOW_TITLE, VOLUME, RESUME_DELAY_SECONDS, FADE_SECONDS, CROSSFADE_SECONDS
    SETTINGS = settings
    MUSIC_DIR = APP_DIR / settings["music_folder"]
    WINDOW_TITLE = settings["window_title"]
    VOLUME = settings["volume"]
    RESUME_DELAY_SECONDS = settings["resume_delay_seconds"]
    FADE_SECONDS = settings["fade_seconds"]
    CROSSFADE_SECONDS = settings["crossfade_seconds"]

# Threading events
event__quit = threading.Event()
event__skip = threading.Event()
event__scan = threading.Event()
event__reload = threading.Event()

# Get Steam's active game ID (0 = no game running)
def running_app_id():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            return winreg.QueryValueEx(key, "RunningAppID")[0]
    except OSError:
        return 0

# Get the foreground window's title
def foreground_window_title():
    hwnd = user32.GetForegroundWindow() # Get handle of the foreground window
    buf = ctypes.create_unicode_buffer(256) # Buffer to store the window title
    user32.GetWindowTextW(hwnd, buf, 256) # Get the window title into the buffer
    return buf.value 

# Check if foreground window is the Steam Big Picture menu and no game is running
def in_menu():
    return foreground_window_title() == WINDOW_TITLE and running_app_id() == 0


def fade(start, end):
    for i in range(1, 11):
        pygame.mixer.music.set_volume(start + (end - start) * i / 10)
        time.sleep(FADE_SECONDS / 10)

# Find all music tracks in the given folder and its subfolders
def find_tracks(folder):
    return {p for p in folder.rglob("*") if p.suffix.lower() in EXTENSIONS}

# Playlist class for managing music tracks and playback
class Playlist:
    def __init__(self, folder):
        self.folder = folder
        self.tracks = []
        self.queue = []
        self.length = float("inf")
        self.scan()
        self.current = None

    def set_folder(self, folder):
        # Switch music folders; don't change if the new one has no music.
        try:
            if not find_tracks(folder):
                # No music found in the new folder
                return False
        except OSError:
            # Error accessing the new folder
            return False

        # successfully switched to the new folder
        self.folder = folder
        self.scan()

        return True

    def scan(self):
        # Add/remove tracks from the shuffle order.
        try:
            # Find all tracks in the current folder
            found = find_tracks(self.folder)
        except OSError:
            # Error accessing the current folder
            return
            
        # Determine which tracks are new and which are removed
        new = found - set(self.tracks)
        self.tracks = sorted(found)
        self.queue = [t for t in self.queue if t in found]
        for track in new:  # new songs get a random spot in the current round
            self.queue.insert(random.randint(0, len(self.queue)), track)
            print("Added: ", track.name)

    def play_next(self):
        if not self.tracks:
            # No tracks available to play
            return
        if not self.queue: 
            # reshuffle after every track has played
            self.queue = random.sample(self.tracks, len(self.tracks))
            # don't start the new round with the track that just played
            if len(self.queue) > 1 and self.queue[-1] == self.current:
                i = random.randrange(len(self.queue) - 1)
                self.queue[i], self.queue[-1] = self.queue[-1], self.queue[i]
        
        # Select the next track to play
        track = self.queue.pop()
        self.current = track

        try:
            info = mutagen.File(track)
            length = info.info.length if info else float("inf")
            pygame.mixer.music.set_volume(0)
            pygame.mixer.music.load(track)
            pygame.mixer.music.play()
            self.length = length
            print("Playing: ", track.name)
        except (pygame.error, mutagen.MutagenError, OSError) as error:
            # Skip the track if there is an error loading or playing it
            print("Skipping: ", track.name, error)

    def volume(self):
        # Volume for the current position: ramps up at the start, down at the end.
        pos = max(pygame.mixer.music.get_pos(), 0) / 1000
        ramp = 1.0 if CROSSFADE_SECONDS == 0 else min(pos, self.length - pos) / CROSSFADE_SECONDS
        return 0.0 if muted else VOLUME * max(0.0, min(1.0, ramp))

# Create the system tray icon
def make_tray():
    img = Image.open(BUNDLE_DIR / "tray_icon.png")

    def traymenu__toggle_mute(icon, item):
        global muted
        muted = not muted

    def traymenu__skip_song(icon, item):
        event__skip.set()

    def traymenu__scan_music(icon, item):
        event__scan.set()

    def traymenu__reload_settings(icon, item):
        event__reload.set()

    def traymenu__quit(icon, item):
        event__quit.set()

    menu = pystray.Menu(
        pystray.MenuItem("Skip song", traymenu__skip_song),
        pystray.MenuItem("Mute", traymenu__toggle_mute, checked=lambda item: muted),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Scan music folder", traymenu__scan_music),
        pystray.MenuItem("Reload settings", traymenu__reload_settings),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", traymenu__quit),
    )

    icon = pystray.Icon("BigPictureBGM", img, "Big Picture BGM", menu)

    # start the tray icon in a detached thread
    icon.run_detached()
    return icon

# Reload settings from the settings.json
def reload_settings(playlist):
    new_settings = load_settings(SETTINGS)
    folder = APP_DIR / new_settings["music_folder"]

    # keep the previous music folder if the new one is invalid
    if folder != playlist.folder and not playlist.set_folder(folder):
        notify(f"No music found in {folder}. Keeping the previous music folder.")
        new_settings["music_folder"] = SETTINGS["music_folder"]

    apply_settings(new_settings)


def main():
    # Apply settings
    apply_settings(load_settings(DEFAULTS))

    pygame.mixer.init() # Initialize the pygame mixer for audio playback
    playlist = Playlist(MUSIC_DIR)  # Create a playlist object for the music directory

    if not playlist.tracks:
        # no music found in the music directory, show error and exit the program
        raise SystemExit(f"No music found in {MUSIC_DIR}")

    # Create the system tray icon
    tray = make_tray()

    # Initialize playback state variables
    playing = started = skip_pending = False
    # Track when the menu was last opened
    menu_since = None

    try:
        while not event__quit.is_set():
            if event__reload.is_set():
                # Tray menu event triggered, reload settings for the playlist
                event__reload.clear() # Clear the reload event flag
                reload_settings(playlist)
            if event__scan.is_set():
                # Tray menu event triggered, scan for new tracks in the playlist
                event__scan.clear() # Clear the scan event flag
                playlist.scan()
            if event__skip.is_set():
                # Tray menu event triggered, skip to the next track if possible
                event__skip.clear() # Clear the skip event flag
                if playing:
                    # Fade out the current track before skipping to the next one
                    fade(pygame.mixer.music.get_volume(), 0)
                    playlist.play_next()
                elif started:
                    skip_pending = True  # next track starts when the menu returns
            if in_menu():
                # BPM Menu is currently open
                menu_since = menu_since or time.monotonic()

                if not playing and time.monotonic() - menu_since >= RESUME_DELAY_SECONDS:
                    # Resume playback if the menu has been open long enough
                    pygame.mixer.music.set_volume(0)
                    if started and not skip_pending:
                        # Unpause the current track if it was previously started and no skip is pending
                        pygame.mixer.music.unpause()
                    else:
                        # Start playing the next track if no track is currently playing or a skip is pending
                        playlist.play_next()
                        started = True
                        skip_pending = False
                    # Fade in the volume to the desired level
                    fade(0, playlist.volume())
                    playing = True
                elif playing and not pygame.mixer.music.get_busy():
                    # Current track finished playing, move to the next track
                    playlist.play_next()
                elif playing:
                    # Menu is open and track is playing, ensure volume is set correctly
                    pygame.mixer.music.set_volume(playlist.volume())
            else:
                # BPM Menu is currently closed
                menu_since = None
                if playing:
                    # Fade out the current track and pause playback when the menu is closed
                    fade(pygame.mixer.music.get_volume(), 0)
                    pygame.mixer.music.pause()
                    playing = False
            # sleep for a short duration to avoid busy-waiting
            # time.sleep(0.05 if playing else 0.5)
            
            # sleep for a short duration to avoid busy-waiting; wakes immediately on Quit
            event__quit.wait(0.05 if playing else 0.5)
    finally:
        # Stop the system tray icon before exiting the program
        tray.stop()

# Entry point for script
if __name__ == "__main__":
    try:
        # Ensure only one instance of the application is running using a Windows mutex
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        mutex = kernel32.CreateMutexW(None, False, "BigPictureBGM")  # keep this variable alive
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            raise SystemExit("Big Picture BGM is already running.")

        main()
    except SystemExit as error:
        # None or 0 is a normal exit; any other code or message is worth showing
        if error.code:
            user32.MessageBoxW(None, str(error.code), "Big Picture BGM", MB_ICONERROR)
    except Exception as error:
        user32.MessageBoxW(None, str(error) or type(error).__name__, "Big Picture BGM", MB_ICONERROR)
