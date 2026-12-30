import ctypes
import threading

user32 = ctypes.windll.user32
MB_ICONWARNING = 0x30
# MB_ICONERROR = 0x10

# Notification
def notify(text):
    # shows a non-blocking popup message.
    # Args: MessageBox owner window (none), message, caption, icon
    threading.Thread(target=user32.MessageBoxW, args=(None, text, "Big Picture BGM", MB_ICONWARNING), daemon=True).start()

# Get the foreground window's title
def foreground_window_title():
    hwnd = user32.GetForegroundWindow() # Get handle of the foreground window
    buf = ctypes.create_unicode_buffer(256) # Buffer to store the window title
    user32.GetWindowTextW(hwnd, buf, 256) # Get the window title into the buffer
    return buf.value 