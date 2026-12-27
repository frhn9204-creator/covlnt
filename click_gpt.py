import ctypes, subprocess, time
from ctypes import wintypes

u32 = ctypes.windll.user32

# find the ChatGPT main window
targets = []
CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def cb(h, l):
    buf = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(h, buf, 512)
    targets.append((h, buf.value))
    return True

u32.EnumWindows(CB(cb), 0)

hwnd = None
for h, t in targets:
    if t == "ChatGPT" and u32.IsWindowVisible(h):
        hwnd = h
        break

if not hwnd:
    print("NO VISIBLE CHATGPT WINDOW")
    sys.exit(1) if (sys := __import__("sys")) else None

r = wintypes.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
W, H = r.right - r.left, r.bottom - r.top
print(f"rect=({r.left},{r.top})-({r.right},{r.bottom}) size={W}x{H}")

# click at 50% x, 92% y
x = r.left + int(W * 0.50)
y = r.top + int(H * 0.92)
print(f"clicking at ({x},{y})")

u32.SetForegroundWindow(hwnd)
time.sleep(0.5)
ctypes.windll.user32.SetCursorPos(x, y)
time.sleep(0.2)
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
u32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
time.sleep(0.05)
u32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
print("clicked")
