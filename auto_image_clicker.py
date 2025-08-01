import cv2
import numpy as np
import pyautogui
import time
import os

TEMPLATE_DIR = 'templates'
THRESHOLD = 0.85  # Sesuaikan jika perlu

# Load semua template gambar
templates = []
for fname in os.listdir(TEMPLATE_DIR):
    if fname.lower().endswith(('.png', '.jpg', '.jpeg')):
        path = os.path.join(TEMPLATE_DIR, fname)
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is not None:
            # Konversi ke BGR 3 channel
            if len(img.shape) == 3:
                if img.shape[2] == 4:  # RGBA
                    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                elif img.shape[2] == 1:  # Grayscale
                    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif len(img.shape) == 2:  # Grayscale
                img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            img = img.astype(np.uint8)
            templates.append((fname, img))

print(f"Loaded {len(templates)} template(s) from {TEMPLATE_DIR}")

def find_and_click(template, template_name):
    screenshot = pyautogui.screenshot()
    screen = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    res = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
    if max_val >= THRESHOLD:
        h, w = template.shape[:2]
        center_x = max_loc[0] + w // 2
        center_y = max_loc[1] + h // 2
        print(f"[AUTO CLICK] Detected '{template_name}' at ({center_x}, {center_y}), confidence: {max_val:.2f}")
        pyautogui.click(center_x, center_y)
        time.sleep(0.5)  # Hindari double click
        return True
    return False

if __name__ == "__main__":
    print("[AUTO IMAGE CLICKER] Running... Press Ctrl+C to stop.")
    while True:
        for name, tmpl in templates:
            try:
                found = find_and_click(tmpl, name)
                if found:
                    break  # Hanya klik satu per loop
            except Exception as e:
                print(f"Error processing {name}: {e}")
        time.sleep(1) 