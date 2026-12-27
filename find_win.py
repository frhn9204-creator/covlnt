import ctypes
from ctypes import wintypes

u32 = ctypes.windll.user32
res = []
CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def cb(h, l):
    buf = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(h, buf, 512)
    cls = ctypes.create_unicode_buffer(256)
    u32.GetClassNameW(h, cls, 256)
    vis = u32.IsWindowVisible(h)
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    res.append((h, vis, cls.value, buf.value, pid.value))
    return True

u32.EnumWindows(CB(cb), 0)

# map pids to process names
import subprocess
names = {}
out = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True, text=True).stdout
for line in out.splitlines()[1:]:
    parts = [p.strip('"') for p in line.split('","')]
    if len(parts) >= 2:
        try:
            names[int(parts[1])] = parts[0]
        except ValueError:
            pass

for h, vis, cls, t, pid in res:
    name = names.get(pid, "?")
    show = vis and (t or cls)
    if vis and t:
        print(f"hwnd={h} pid={pid} proc={name} class={cls} title={t!r}")
