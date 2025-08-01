import pyautogui
import time
import os
from colorama import init, Fore, Style
import pygetwindow as gw

init(autoreset=True)

TEMPLATE_DIR = 'templates'
CONFIDENCE = 0.85
GAME_WINDOW_TITLE = 'Beat The Rug'  # Ganti sesuai judul window game/browser Anda

def get_game_region():
    windows = [w for w in gw.getAllTitles() if GAME_WINDOW_TITLE.lower() in w.lower()]
    if not windows:
        print(Fore.RED + f"❌ Tidak menemukan window game dengan judul: {GAME_WINDOW_TITLE}")
        return None
    win = gw.getWindowsWithTitle(windows[0])[0]
    if not win.visible:
        print(Fore.RED + "❌ Window ditemukan tapi tidak terlihat.")
        return None
    region = (win.left, win.top, win.width, win.height)
    print(Fore.CYAN + f"✅ Region window game: {region}")
    return region

# Ambil semua file gambar di folder templates
templates = [f for f in os.listdir(TEMPLATE_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]

print(Fore.CYAN + Style.BRIGHT + f"AUTO IMAGE CLICKER (TEMPLATES ONLY) - {len(templates)} template(s) loaded")
print(Fore.YELLOW + "Script ini hanya akan klik gambar yang ada di folder 'templates/'!")

region = get_game_region()
if not region:
    print(Fore.RED + "Tutup script dan pastikan window game sudah terbuka!")
    exit(1)

while True:
    for fname in templates:
        path = os.path.join(TEMPLATE_DIR, fname)
        try:
            matches = list(pyautogui.locateAllOnScreen(path, confidence=CONFIDENCE, region=region))
        except Exception:
            matches = []
        for btn in matches:
            center = pyautogui.center(btn)
            # Filter: jangan klik jika terlalu dekat atas window (misal, close tab browser)
            if center.y - region[1] < 50:
                print(Fore.LIGHTRED_EX + f"Lewati klik {fname} di ({center.x}, {center.y}) karena terlalu dekat atas window.")
                continue
            print(Fore.GREEN + f"Klik otomatis: {fname} di ({center.x}, {center.y})")
            pyautogui.moveTo(center.x, center.y, duration=0.2)
            pyautogui.click()
            time.sleep(0.5)  # Hindari double click
    time.sleep(0.5) 