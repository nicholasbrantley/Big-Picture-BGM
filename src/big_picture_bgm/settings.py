import json

# Settings.json defaults/fallbacks
DEFAULTS = {
    "music_folder": "music",                    # relative to the .exe (or a full path)
    "window_title": "Steam Big Picture Mode",   # BPM's window title (used to match foreground window)
    "volume": 0.4,                              # 0.0 to 1.0
    "resume_delay_ms": 1500,                    # delay before starting/resuming playback in ms
    "fade_duration_ms": 500,                    # start/pause/resume fade duration in ms
    "crossfade_duration_ms": 3000,              # crossfade duration between songs in ms
    "overlay": True,                            # show the overlay
    "overlay_sync_scale": True,                 # scale the overlay with Steam's Big Picture Mode display scaling setting
    "overlay_show_duration_ms": 0,              # how long the overlay stays visible after starting/resuming playback and changing songs in ms (0 = always show while playing)
    "overlay_margin_bottom": 0.0,               # distance from the screen bottom, as a % of screen height
    "overlay_height": 5.28,                     # overlay height (and text size) at Steam's default display scaling, as a % of screen height (5.28 = 114px on 4K)
    "overlay_vertical_offset": 0.0,             # nudges the text up, as a % of the overlay height
}

def load_settings(fallback, app_dir, notify):
    # Load settings from settings.json; create file if missing; fallback to defaults if invalid
    settings = dict(DEFAULTS)
    path = app_dir / "settings.json"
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
        elif isinstance(default, bool) and isinstance(value, bool):
            settings[key] = value
        elif isinstance(default, str) and isinstance(value, str) and value.strip():
            settings[key] = value
        elif (isinstance(default, (int, float)) and not isinstance(default, bool)
              and isinstance(value, (int, float)) and not isinstance(value, bool)
              and value >= 0):
            settings[key] = type(default)(value)
        else:
            problems.append(f"invalid value for '{key}'")
            settings[key] = fallback[key]
    settings["volume"] = min(settings["volume"], 1.0)
    if problems:
        notify("Ignored in settings.json:\n- " + "\n- ".join(problems))
    return settings