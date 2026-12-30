import pystray
from PIL import Image

# Create the system tray icon
def make_tray(bundle_dir, quit_event, skip_event, scan_event, reload_event, toggle_mute, is_muted):
    img = Image.open(bundle_dir / "assets/tray_icon.png")

    menu = pystray.Menu(
        pystray.MenuItem("Skip song", lambda icon, item: skip_event.set()),
        pystray.MenuItem("Mute", toggle_mute, checked=lambda item: is_muted()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Scan music folder", lambda icon, item: scan_event.set()),
        pystray.MenuItem("Reload settings", lambda icon, item: reload_event.set()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda icon, item: quit_event.set()),
    )

    icon = pystray.Icon("BigPictureBGM", img, "Big Picture BGM", menu)

    # start the tray icon in a detached thread
    icon.run_detached()
    return icon