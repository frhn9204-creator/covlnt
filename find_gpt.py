import ctypes, subprocess, time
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
    icon = u32.IsIconic(h)
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    res.append((h, vis, icon, cls.value, buf.value, pid.value))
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

gpt_pids = {pid for pid, n in names.items() if "chatgpt" in n.lower()}
print("ChatGPT pids running:", sorted(gpt_pids))
for h, vis, icon, cls, t, pid in res:
    if pid in gpt_pids or "chatgpt" in (cls + t).lower():
        print(f"hwnd={h} vis={vis} iconic={icon} pid={pid} class={cls} title={t!r}")
