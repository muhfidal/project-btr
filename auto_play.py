import pyautogui
import time

def click_play_button_by_image(image_path='img/play_button.png', confidence=0.8):
    """
    Cari gambar tombol di layar dan klik jika ditemukan.
    :param image_path: path file gambar tombol (PNG)
    :param confidence: tingkat kecocokan (0.0-1.0)
    :return: True jika klik berhasil, False jika tidak ditemukan
    """
    time.sleep(1)  # Tunggu UI stabil
    location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
    if location is not None:
        pyautogui.moveTo(location)
        time.sleep(0.2)
        pyautogui.click()
        print(f"[INFO] Tombol Play diklik otomatis di {location}!")
        return True
    else:
        print(f"[WARNING] Gambar tombol {image_path} tidak ditemukan di layar.")
        return False


def click_ok_if_session_popup(image_path='img/session_popup.png', confidence=0.8):
    """
    Deteksi popup session terlalu lama dan klik tombol OK (atau tekan Enter) jika ditemukan.
    :param image_path: path file gambar popup (PNG)
    :param confidence: tingkat kecocokan (0.0-1.0)
    :return: True jika popup ditemukan dan diatasi, False jika tidak ditemukan
    """
    time.sleep(1)
    location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
    if location is not None:
        pyautogui.moveTo(location)
        time.sleep(0.2)
        pyautogui.click()  # Klik di tengah popup (biasanya tombol OK)
        print(f"[INFO] Popup session detected dan tombol OK diklik di {location}!")
        # Atau bisa juga tekan Enter:
        # pyautogui.press('enter')
        return True
    else:
        print(f"[INFO] Popup session tidak ditemukan di layar.")
        return False


def click_close_ad_by_image(image_path='img/close_ad.png', confidence=0.8, y_min=100, y_max=800):
    """
    Cari tombol close popup di layar dan klik jika ditemukan, 
    tapi hanya jika posisi Y di antara y_min dan y_max (bukan di pojok browser).
    :param image_path: path file gambar tombol close (PNG)
    :param confidence: tingkat kecocokan (0.0-1.0)
    :param y_min: batas atas area klik (hindari pojok browser)
    :param y_max: batas bawah area klik
    :return: True jika klik berhasil, False jika tidak ditemukan
    """
    time.sleep(1)
    location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
    if location is not None:
        x, y = location
        if y_min < y < y_max:
            pyautogui.moveTo(x, y)
            time.sleep(0.2)
            pyautogui.click()
            print(f"[INFO] Tombol close ad diklik otomatis di {location}!")
            return True
        else:
            print(f"[WARNING] Tombol close ditemukan di {location} (kemungkinan close browser, tidak diklik).")
            return False
    else:
        print(f"[INFO] Tombol close ad tidak ditemukan di layar.")
        return False 