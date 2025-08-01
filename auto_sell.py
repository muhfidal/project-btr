import pyautogui
import pygetwindow as gw
import time

TARGET_TITLE = "Beat The Rug"
SELL_OFFSET_X = 253
SELL_OFFSET_Y = 833

def click_sell_button_on_beat_the_rug():
    windows = [w for w in gw.getWindowsWithTitle(TARGET_TITLE) if w.visible]
    if not windows:
        print("❌ Tidak menemukan window dengan judul mengandung:", TARGET_TITLE)
        return False
    win = windows[0]
    win.activate()
    time.sleep(0.2)
    sell_x = win.left + SELL_OFFSET_X
    sell_y = win.top + SELL_OFFSET_Y
    pyautogui.click(sell_x, sell_y)
    print(f"✅ Klik otomatis di tombol SELL pada ({sell_x}, {sell_y})!")
    return True 