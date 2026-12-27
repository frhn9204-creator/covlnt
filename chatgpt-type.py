import pyautogui
import pygetwindow as gw
import time
import sys

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.3

wins = gw.getWindowsWithTitle("ChatGPT")
target = None
for w in wins:
    if "NEXUS" in w.title or "Chrome" in w.title or "Edge" in w.title:
        continue
    target = w
    break

if not target:
    print("ERROR: No standalone ChatGPT window found")
    for w in wins:
        print("  [%s] left=%d top=%d w=%d h=%d" % (w.title, w.left, w.top, w.width, w.height))
    sys.exit(1)

print("Found: [%s] left=%d top=%d w=%d h=%d" % (target.title, target.left, target.top, target.width, target.height))

if target.isMinimized:
    target.restore()
    time.sleep(1)

try:
    target.activate()
except Exception as e:
    print("activate error: %s" % e)
    import ctypes
    ctypes.windll.user32.SetForegroundWindow(target._hWnd)
    time.sleep(0.5)

time.sleep(1)

click_x = target.left + int(target.width * 0.50)
click_y = target.top + int(target.height * 0.92)
print("Clicking at: (%d, %d)" % (click_x, click_y))
pyautogui.click(click_x, click_y)
time.sleep(0.8)

text = "what is a lion"
print("Typing: %s" % text)
pyautogui.write(text, interval=0.06)
time.sleep(0.5)

screenshot_path = r"D:\open claw\workspace\chatgpt-screenshot.png"
pyautogui.screenshot(screenshot_path)
print("Screenshot saved to: %s" % screenshot_path)
print("DONE - text typed, NOT sent")