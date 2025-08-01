import pyautogui
import pygetwindow as gw
import time
import keyboard

TARGET_TITLE = "Beat The Rug"
SELL_OFFSET_X = 253
SELL_OFFSET_Y = 833

windows = [w for w in gw.getWindowsWithTitle(TARGET_TITLE) if w.visible]
if not windows:
    print("❌ Tidak menemukan window dengan judul mengandung:", TARGET_TITLE)
    exit(1)

win = windows[0]
print(f"✅ Ditemukan window: {win.title}")
print(f"  Posisi window: left={win.left}, top={win.top}, width={win.width}, height={win.height}")
print("Arahkan mouse ke tombol SELL di dalam window ini.")
print("Script akan menampilkan posisi mouse dan offset relatif terhadap pojok kiri atas window.")
print("Tekan Ctrl+C untuk keluar.")
print("Tekan angka 1 pada keyboard untuk melakukan klik otomatis di tombol SELL!\n")

try:
    while True:
        x, y = pyautogui.position()
        offset_x = x - win.left
        offset_y = y - win.top
        print(f"\rMouse: X={x} Y={y} | Offset: X={offset_x} Y={offset_y}   ", end="")
        if keyboard.is_pressed('1'):
            # Fokus ke window
            win.activate()
            time.sleep(0.2)
            # Klik pada posisi SELL
            sell_x = win.left + SELL_OFFSET_X
            sell_y = win.top + SELL_OFFSET_Y
            pyautogui.click(sell_x, sell_y)
            print(f"\n✅ Klik otomatis di tombol SELL pada ({sell_x}, {sell_y})!")
            time.sleep(1)  # Hindari double click jika tombol ditekan lama
        time.sleep(0.05)
except KeyboardInterrupt:
    print("\nSelesai.")
