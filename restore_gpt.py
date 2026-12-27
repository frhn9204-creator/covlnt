import ctypes, time
from ctypes import wintypes

u32 = ctypes.windll.user32
SW_RESTORE = 9
SW_MAXIMIZE = 3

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
    import sys; sys.exit(1)

print(f"hwnd={hwnd} iconic={u32.IsIconic(hwnd)}")

u32.ShowWindow(hwnd, SW_RESTORE)
time.sleep(1.0)
print(f"after restore: iconic={u32.IsIconic(hwnd)}")
u32.ShowWindow(hwnd, SW_MAXIMIZE)
time.sleep(1.0)
print(f"after maximize: iconic={u32.IsIconic(hwnd)}")

r = wintypes.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
print(f"rect=({r.left},{r.top})-({r.right},{r.bottom})")
