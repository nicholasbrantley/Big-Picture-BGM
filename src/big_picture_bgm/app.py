# ---------------------------------------------------------------------------
# Big Picture BGM
# ---------------------------------------------------------------------------
# A small utility that plays bgm in Steam Big Picture Mode's menus.
# For Windows only.
#
# Created by Nicholas Brantley.
# 

import ctypes
import sys
import threading
import time
from pathlib import Path
import pygame

# App modules
from big_picture_bgm.steam import running_app_id, steam_scale_ratio, in_menu
from big_picture_bgm.settings import DEFAULTS, load_settings
from big_picture_bgm.windows import notify
from big_picture_bgm.audio import fade
from big_picture_bgm.playlist import Playlist
from big_picture_bgm.overlay import Overlay
from big_picture_bgm.tray import make_tray

# Current App directory and bundle directory for PyInstaller
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(sys._MEIPASS)
else:
    APP_DIR = Path(__file__).resolve().parents[2]
    BUNDLE_DIR = APP_DIR
    
# Windows user32 DLL for GUI interactions
user32 = ctypes.windll.user32
# Report real screen pixels so the overlay lines up on scaled displays
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass
# icons for MessageBox
MB_ICONERROR = 0x10

muted = False

# Applies loaded settings to global variables
def apply_settings(settings):
    global SETTINGS, MUSIC_DIR, WINDOW_TITLE, VOLUME, RESUME_DELAY_MS, FADE_DURATION_MS, CROSSFADE_DURATION_MS
    SETTINGS = settings
    MUSIC_DIR = APP_DIR / settings["music_folder"]
    WINDOW_TITLE = settings["window_title"]
    VOLUME = settings["volume"]
    RESUME_DELAY_MS = settings["resume_delay_ms"]
    FADE_DURATION_MS = settings["fade_duration_ms"]
    CROSSFADE_DURATION_MS = settings["crossfade_duration_ms"]

# Threading events
event__quit = threading.Event()
event__skip = threading.Event()
event__scan = threading.Event()
event__reload = threading.Event()

# Reload settings from the settings.json
def reload_settings(playlist):
    new_settings = load_settings(SETTINGS, APP_DIR, notify)
    folder = APP_DIR / new_settings["music_folder"]

    # keep the previous music folder if the new one is invalid
    if folder != playlist.folder and not playlist.set_folder(folder):
        notify(f"No music found in {folder}. Keeping the previous music folder.")
        new_settings["music_folder"] = SETTINGS["music_folder"]

    apply_settings(new_settings)


def toggle_mute(icon, item):
    global muted
    muted = not muted

def main():
    # Apply settings
    apply_settings(load_settings(DEFAULTS, APP_DIR, notify))

    pygame.mixer.init() # Initialize the pygame mixer for audio playback
    overlay = Overlay(lambda: SETTINGS) # Song name banner
    playlist = Playlist(MUSIC_DIR, overlay)  # Create a playlist object for the music directory

    if not playlist.tracks:
        # no music found in the music directory, show error and exit the program
        raise SystemExit(f"No music found in {MUSIC_DIR}")

    # Create the system tray icon
    tray = make_tray(
        BUNDLE_DIR, event__quit, event__skip, event__scan, event__reload,
        toggle_mute, lambda: muted,
    )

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
                    fade(pygame.mixer.music.get_volume(), 0, FADE_DURATION_MS)
                    playlist.play_next()
                elif started:
                    skip_pending = True  # next track starts when the menu returns
            if in_menu(WINDOW_TITLE):
                # BPM Menu is currently open
                menu_since = menu_since or time.monotonic()

                if not playing and time.monotonic() - menu_since >= RESUME_DELAY_MS / 1000:
                    # Resume playback if the menu has been open long enough
                    pygame.mixer.music.set_volume(0)
                    if started and not skip_pending:
                        # Unpause the current track if it was previously started and no skip is pending
                        pygame.mixer.music.unpause()
                        playlist.overlay.show(playlist.label)
                    else:
                        # Start playing the next track if no track is currently playing or a skip is pending
                        playlist.play_next()
                        started = True
                        skip_pending = False
                    # Fade in the volume to the desired level
                    fade(0, playlist.volume(VOLUME, CROSSFADE_DURATION_MS, muted), FADE_DURATION_MS)
                    playing = True
                elif playing and not pygame.mixer.music.get_busy():
                    # Current track finished playing, move to the next track
                    playlist.play_next()
                elif playing:
                    # Menu is open and track is playing, ensure volume is set correctly
                    pygame.mixer.music.set_volume(playlist.volume(VOLUME, CROSSFADE_DURATION_MS, muted))
            else:
                # BPM Menu is currently closed
                menu_since = None
                if playing:
                    # Fade out the current track and pause playback when the menu is closed
                    fade(pygame.mixer.music.get_volume(), 0, FADE_DURATION_MS)
                    pygame.mixer.music.pause()
                    overlay.hide()
                    playing = False
            # sleep for a short duration to avoid busy-waiting
            # time.sleep(0.05 if playing else 0.5)
            
            # sleep for a short duration to avoid busy-waiting; wakes immediately on Quit
            event__quit.wait(0.05 if playing else 0.5)
    finally:
        # Stop the system tray icon and overlay before exiting the program
        overlay.stop()
        tray.stop()

# Entry point for script
def run():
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

if __name__ == "__main__":
    run()