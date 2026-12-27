import pyautogui
import time

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.2

# Select all text in the input box and delete it
pyautogui.hotkey('ctrl', 'a')
time.sleep(0.3)
pyautogui.press('backspace')
time.sleep(0.3)

# Type the clean text
text = "what is a lion"
print("Typing: %s" % text)
pyautogui.write(text, interval=0.06)
time.sleep(0.5)

print("DONE - typed cleanly, NOT sent")
