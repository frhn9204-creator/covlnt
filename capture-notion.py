import ctypes
from ctypes import wintypes
from PIL import ImageGrab

user32 = ctypes.windll.user32

class RECT(ctypes.Structure):
    _fields_ = [("Left", ctypes.c_long), ("Top", ctypes.c_long),
                ("Right", ctypes.c_long), ("Bottom", ctypes.c_long)]

# Find the Notion window by title
hwnd = user32.FindWindowW(None, "Event Calendar")
print("FindWindow Event Calendar => HWND:", hwnd)

if hwnd == 0:
    # Fallback: enumerate windows
    import ctypes.wintypes as wintypes
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    found = {}
    def callback(hwnd, lParam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                try:
                    import psutil
                    p = psutil.Process(pid.value)
                    if p.name().lower() == "notion.exe":
                        found[hwnd.value] = buff.value
                except:
                    pass
        return True
    user32.EnumWindows(EnumWindowsProc(callback), 0)
    print("Notion windows found:", found)
    if found:
        hwnd = list(found.keys())[0]
    else:
        print("No Notion window found")
        raise SystemExit(1)

# Restore if minimized, then bring to foreground
if user32.IsIconic(hwnd):
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
user32.SetForegroundWindow(hwnd)

import time
time.sleep(0.5)

# Get window rect
rect = RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
width = rect.Right - rect.Left
height = rect.Bottom - rect.Top
print("Window rect: L=%d T=%d W=%d H=%d" % (rect.Left, rect.Top, width, height))

# Capture the window region
bbox = (rect.Left, rect.Top, rect.Right, rect.Bottom)
img = ImageGrab.grab(bbox=bbox)

out_path = r"D:\open claw\workspace\notion-shot.png"
img.save(out_path)
print("Saved:", out_path)

import os
if os.path.exists(out_path):
    size = os.path.getsize(out_path)
    print("File size:", size, "bytes")
else:
    print("FILE NOT SAVED")
