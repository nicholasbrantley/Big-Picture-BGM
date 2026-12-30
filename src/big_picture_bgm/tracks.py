# Allowed music file extensions
EXTENSIONS = {".mp3", ".ogg", ".flac", ".wav"}

# Build a "♪ Album - Title" label from a track's tags, falling back to the file name
def track_label(track, info):
    title = album = None
    try:
        tags = getattr(info, "tags", None)
        if tags:
            title = (tags.get("title") or [None])[0]
            album = (tags.get("album") or [None])[0]
    except Exception:
        pass
    name = f"{title}".strip() if title else track.stem
    # quote the song title
    name = f'"{name}"' if title else name
    if album and str(album).strip():
        name = f"{str(album).strip()} - {name}"
    return "\u266a " + (name if len(name) <= 90 else name[:87] + "...")


# Find all music tracks in the given folder and its subfolders
def find_tracks(folder):
    return {p for p in folder.rglob("*") if p.suffix.lower() in EXTENSIONS}