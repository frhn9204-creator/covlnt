import ctypes, subprocess, sys
from ctypes import wintypes

u32 = ctypes.windll.user32
SW_SHOW = 5
SW_RESTORE = 9
SW_MAXIMIZE = 3
SetForegroundWindow = u32.SetForegroundWindow
ShowWindow = u32.ShowWindow

targets = []
CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def cb(h, l):
    buf = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(h, buf, 512)
    cls = ctypes.create_unicode_buffer(256)
    u32.GetClassNameW(h, cls, 256)
    targets.append((h, cls.value, buf.value))
    return True

u32.EnumWindows(CB(cb), 0)

out = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True, text=True).stdout
names = {}
for line in out.splitlines()[1:]:
    parts = [p.strip('"') for p in line.split('","')]
    if len(parts) >= 2:
        try:
            names[int(parts[1])] = parts[0]
        except ValueError:
            pass

shown = 0
for h, cls, t in targets:
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    name = names.get(pid.value, "")
    if name.lower() == "chatgpt.exe" and cls == "Chrome_WidgetWin_1" and t == "ChatGPT":
        u32.ShowWindow(h, SW_RESTORE)
        time.sleep(0.6) if (time := __import__("time")) else None
        u32.ShowWindow(h, SW_SHOW)
        __import__("time").sleep(0.8)
        u32.SetWindowPos = u32.SetWindowPos
        # HWND_TOPMOST= -1, then NOTOPMOST to force foreground raise
        u32.SetWindowPos(h, -1, 0, 0, 0, 0, 0x0001 | 0x0002)  # SWP_NOSIZE|SWP_NOMOVE
        u32.SetWindowPos(h, -2, 0, 0, 0, 0, 0x0001 | 0x0002)
        SetForegroundWindow(h)
        __import__("time").sleep(0.4)
        print(f"shown hwnd={h}")
        shown += 1

print("done, shown:", shown)
