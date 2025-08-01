import json
import websocket
import requests
import time
import os
import threading
import base64
import sys # Import sys for flushing
import struct # Import struct for parsing binary data
import binascii # Tambahkan impor binascii di sini
import pandas as pd # Tambahkan impor pandas

# Define the target URL globally
TARGET_URL = "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749349939%26signature%3DUUT-8XXcr0o0Z6qXxZHj8KkZBdGHFNzkxBnWQ1jjdf5sBRH4bcTE3XfGSQfcMDBDvt64AHsvjq2tGXZngV_bCA%26hash%3Daf7b7ea8c54cbb07f3eaf0baf39b97ad18f08f8f3850a0a72b58e61a387bf3e2&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D"

# Define the directory for saving game data
GAME_DATA_DIR = "game_data"

def parse_game_data(hex_string):
    """
    Menganalisis string heksadesimal data game berdasarkan pola yang diamati:
    [0x32] [0x08] [0x08] [integer_varint] [0x15] [float_4_byte]
    """
    try:
        raw_bytes = binascii.unhexlify(hex_string)

        if not raw_bytes or raw_bytes[0] != 0x32:
            return {"error": "Byte awal tidak valid (bukan 0x32)."}

        # Mengasumsikan header tetap 0x32 0x08 0x08
        # Kemudian diikuti oleh integer (varint)
        # Cari akhir varint (byte yang tidak memiliki MSB set)
        varint_start_index = 3
        varint_end_index = varint_start_index
        while varint_end_index < len(raw_bytes) and (raw_bytes[varint_end_index] & 0x80):
            varint_end_index += 1
        varint_end_index += 1 # Termasuk byte terakhir tanpa MSB

        varint_bytes = raw_bytes[varint_start_index:varint_end_index]
        
        # Dekode varint Protobuf (little-endian)
        integer_value = 0
        shift = 0
        for byte in varint_bytes:
            integer_value |= (byte & 0x7F) << shift
            shift += 7
        
        # Float diasumsikan 4 byte setelah varint dan byte 0x15
        # Posisi byte 0x15 adalah setelah varint_end_index
        # Jadi, float dimulai 1 byte setelah varint_end_index (untuk byte 0x15 itu sendiri)
        float_start_index = varint_end_index + 1
        float_bytes = raw_bytes[float_start_index : float_start_index + 4]

        if len(float_bytes) != 4:
            return {"error": "Tidak cukup byte untuk nilai float."}

        # Menggunakan struct.unpack untuk mendekode sebagai float little-endian ('<f')
        float_value = struct.unpack('<f', float_bytes)[0]

        return {
            "counter_or_id": integer_value, # Ini adalah nilai integer yang meningkat
            "graph_value": float_value      # Ini adalah nilai float grafik
        }

    except Exception as e:
        return {"error": str(e)}

class ChromeCDP:
    def __init__(self, debugger_url="http://localhost:9222"):
        self.debugger_url = debugger_url
        self.ws = None
        self.target_id = None
        self.network_events_listener_thread = None
        self._response_data = {}
        self._response_events = {}
        self._command_id_counter = 0
        self._lock = threading.Lock()
        self._page_load_event = threading.Event() # Event for Page.loadEventFired
        self._frame_stopped_loading_event = threading.Event() # New event for Page.frameStoppedLoading
        self.recorded_network_events = [] # New: list to store network events
        self.current_game_data = [] # New: list to store data for the current game
        self.historical_game_data = [] # New: list to store historical game data (Pandas DataFrames)

    def _get_next_command_id(self):
        with self._lock:
            self._command_id_counter += 1
            return self._command_id_counter

    def connect(self):
        # Always create a new tab for a clean slate
        print("Mencoba membuat tab baru untuk koneksi CDP...")
        try:
            new_tab_response = requests.put(f"{self.debugger_url}/json/new").json()
            page_target = new_tab_response
            print(f"Tab baru berhasil dibuat: {page_target.get('url', 'URL tidak tersedia')}")
        except Exception as e:
            raise ConnectionError(f"Gagal membuat tab baru: {e}. Pastikan Chrome berjalan dengan --remote-debugging-port=9222 dan tidak ada masalah firewall/izin.")

        self.target_id = page_target['id']
        ws_url = page_target['webSocketDebuggerUrl']

        if not ws_url:
            raise Exception(f"Tidak dapat menemukan webSocketDebuggerUrl untuk target baru {page_target.get('url', 'unknown')}. Ini mungkin bukan target yang bisa dikendalikan.")

        self.ws = websocket.create_connection(ws_url)
        print(f"Terhubung ke Chrome DevTools Protocol untuk target: {page_target['url']}")
        time.sleep(0.5) # Beri waktu singkat untuk koneksi stabil

        # Page.enable, Network.enable, and Page.bringToFront are now handled in main() for more control
        
    def send_command(self, method, params=None, timeout=10):
        if params is None:
            params = {}

        command_id = self._get_next_command_id()
        command = {
            "id": command_id,
            "method": method,
            "params": params
        }

        event = threading.Event()
        with self._lock:
            self._response_events[command_id] = event
            self._response_data[command_id] = None

        self.ws.send(json.dumps(command))

        if not event.wait(timeout=timeout):
            with self._lock:
                if command_id in self._response_events:
                    del self._response_events[command_id]
                if command_id in self._response_data:
                    del self._response_data[command_id]
            raise TimeoutError(f"Timeout waiting for response to command {command_id} ({method})")

        with self._lock:
            response = self._response_data.pop(command_id)
            self._response_events.pop(command_id)
        return response
    
    def _listen_for_events(self):
        while True:
            try:
                message = self.ws.recv()
                data = json.loads(message)

                if "id" in data:
                    # This is a response to a command
                    command_id = data["id"]
                    with self._lock:
                        if command_id in self._response_events:
                            self._response_data[command_id] = data
                            self._response_events[command_id].set()
                elif "method" in data:
                    # This is an unsolicited event (e.g., Network, Page, DOM events)
                    if data["method"] == "Page.loadEventFired":
                        print("Menerima event Page.loadEventFired.")
                        self._page_load_event.set() # Set the event when load event fires
                    
                    if data["method"] == "Page.frameStoppedLoading":
                        print("Menerima event Page.frameStoppedLoading.")
                        self._frame_stopped_loading_event.set() # Set the event when frame stops loading

                    if data["method"].startswith("Network."):
                        # Record the network event
                        self.recorded_network_events.append(data)
                        # Filter to only log WebSocket events
                        
                        payload_data_str = None
                        if data["method"] == "Network.webSocketFrameReceived" and "response" in data["params"]:
                            payload_data_str = data["params"]["response"].get("payloadData")
                        elif data["method"] == "Network.webSocketFrameSent" and "payloadData" in data["params"]:
                            payload_data_str = data["params"].get("payloadData")

                        if payload_data_str:
                            try:
                                decoded_bytes = base64.b64decode(payload_data_str)
                                # Check if the first byte of the decoded binary data is 0x32 (decimal 50)
                                if decoded_bytes and decoded_bytes[0] == 0x32:
                                    # Analisis data WebSocket
                                    hex_payload = decoded_bytes.hex()
                                    analysis_result = parse_game_data(hex_payload)
                                    
                                    print(f"\nWebSocket Event: {data['method']}")
                                    if "error" in analysis_result:
                                        # Jika ada error analisis (artinya bukan pesan grafik normal),
                                        # dan ada data game yang terkumpul, anggap ini sebagai akhir game.
                                        # Ini lebih umum untuk menangani berbagai sinyal kontrol akhir game.
                                        if self.current_game_data:
                                            print("  Sinyal Akhir Game Terdeteksi!")
                                            timestamp = int(time.time())
                                            filename = f"game_data_{timestamp}.parquet"
                                            self.save_game_data(filename)
                                            self.current_game_data = [] # Reset untuk game berikutnya
                                        
                                        print(f"  Error Analisis: {analysis_result['error']}")
                                        print(f"  Payload Mentah (Base64): {payload_data_str}")
                                    else:
                                        # Jika ID/Counter adalah 1, ini mungkin awal game baru
                                        if analysis_result['counter_or_id'] == 1:
                                            print("  --- Awal Game Baru Terdeteksi (ID/Counter: 1) ---")
                                            # Kita tidak perlu reset current_game_data di sini,
                                            # karena sudah direset saat akhir game
                                        
                                        self.current_game_data.append({
                                            "ID/Counter": analysis_result['counter_or_id'],
                                            "Nilai Grafik": analysis_result['graph_value']
                                        })
                                        print(f"  ID/Counter: {analysis_result['counter_or_id']}")
                                        print(f"  Nilai Grafik: {analysis_result['graph_value']:.6f}")
                                    sys.stdout.flush() # Explicitly flush the output
                            except Exception:
                                # Ignore decoding errors for non-binary or malformed base64 payloads
                                pass

                    # Add more event handlers here if needed for other domains
                # else: ignore other message types

            except websocket.WebSocketConnectionClosedException:
                print("WebSocket connection closed in listener thread.")
                sys.stdout.flush() # Flush on close message
                break
            except Exception as e:
                print(f"Error in listener thread: {e}")
                sys.stdout.flush() # Flush on error message
                break

    def start_network_events_listener(self):
        if self.network_events_listener_thread is None or not self.network_events_listener_thread.is_alive():
            self.network_events_listener_thread = threading.Thread(target=self._listen_for_events, daemon=True)
            self.network_events_listener_thread.start()
            print("Memulai monitoring network events di latar belakang.")

    def enable_network_tracking(self):
        # This method is now handled more precisely in main() after page load
        print("Network tracking will be activated after page load.")
        
    def get_network_requests(self):
        # This command is often not what you want for full network capture.
        # Instead, rely on the _listen_for_events capturing Network.* events.
        # However, for the sake of completeness, it will still use send_command.
        return self.send_command("Network.getRequestId")
    
    def execute_javascript(self, script):
        return self.send_command("Runtime.evaluate", {
            "expression": script,
            "returnByValue": True
        })
    
    def get_cookies(self):
        return self.send_command("Network.getAllCookies")
    
    def take_screenshot(self):
        result = self.send_command("Page.captureScreenshot")
        if "result" in result and "data" in result["result"]:
            screenshot_data = base64.b64decode(result["result"]["data"])
            filename = f"screenshot_{int(time.time())}.png"
            with open(filename, "wb") as f:
                f.write(screenshot_data)
            print(f"Screenshot disimpan sebagai {filename}")
            return filename
        return None
    
    def navigate_to_url(self, url):
        print(f"Menavigasi ke: {url}")
        self._frame_stopped_loading_event.clear() # Clear event before new navigation
        self.send_command("Page.navigate", {"url": url})
        print("Menunggu Page.frameStoppedLoading...")
        if not self._frame_stopped_loading_event.wait(timeout=30):
            print("Peringatan: Timeout menunggu Page.frameStoppedLoading untuk navigasi baru.")
        else:
            print("Page.frameStoppedLoading diterima untuk navigasi baru.")
        
    def get_page_source(self):
        # To get the frameId for getResourceContent
        history = self.send_command("Page.getNavigationHistory")
        if "result" in history and "entries" in history["result"] and history["result"]["entries"]:
            current_entry = history["result"]["entries"][-1]
            frame_id = current_entry["frameId"]
            url = current_entry["url"]
            return self.send_command("Page.getResourceContent", {"frameId": frame_id, "url": url})
        return {"error": "Could not get page source: no navigation history or frameId found.", "result": {}}

    def get_response_body(self, request_id):
        # Mendapatkan body respons untuk request_id tertentu
        result = self.send_command("Network.getResponseBody", {"requestId": request_id})
        if "result" in result:
            body = result["result"]["body"]
            if result["result"].get("base64Encoded", False):
                body = base64.b64decode(body).decode('utf-8')
            return body
        return "Tidak dapat mengambil body respons."

    def click_element_by_selector(self, selector):
        """
        Mengklik elemen di halaman berdasarkan CSS selector.
        Menggunakan Runtime.evaluate untuk menjalankan JavaScript di browser.
        """
        script = f"""
        const element = document.querySelector('{selector}');
        if (element) {{
            element.click();
            return true;
        }} else {{
            return false;
        }}
        """
        print(f"Mencoba mengklik elemen dengan selector: {selector}")
        result = self.execute_javascript(script)
        if result and "result" in result and "value" in result["result"]:
            if result["result"]["value"]:
                print(f"Berhasil mengklik elemen: {selector}")
            else:
                print(f"Gagal mengklik: Elemen dengan selector '{selector}' tidak ditemukan.")
            return result["result"]["value"]
        else:
            print(f"Gagal mengklik elemen: {selector}. Respon tidak valid.")
            return False

    def click_at_position(self, x, y):
        """
        Mensimulasikan klik mouse pada koordinat tertentu di halaman.
        Menggunakan Input.dispatchMouseEvent untuk mensimulasikan klik.
        """
        try:
            # Pertama, aktifkan domain Input jika belum
            self.send_command("Input.enable")
            
            # Simulasi mouse down
            self.send_command("Input.dispatchMouseEvent", {
                "type": "mousePressed",
                "x": x,
                "y": y,
                "button": "left",
                "clickCount": 1
            })
            
            # Simulasi mouse up
            self.send_command("Input.dispatchMouseEvent", {
                "type": "mouseReleased",
                "x": x,
                "y": y,
                "button": "left",
                "clickCount": 1
            })
            
            print(f"Berhasil mensimulasikan klik pada koordinat ({x}, {y})")
            return True
        except Exception as e:
            print(f"Gagal mensimulasikan klik: {str(e)}")
            return False

    def get_canvas_size(self):
        """
        Mendapatkan ukuran canvas di halaman.
        """
        script = """
        const canvas = document.querySelector('canvas');
        if (canvas) {
            return {
                width: canvas.width,
                height: canvas.height,
                offsetX: canvas.getBoundingClientRect().left,
                offsetY: canvas.getBoundingClientRect().top
            };
        }
        return null;
        """
        result = self.execute_javascript(script)
        if result and "result" in result and "value" in result["result"]:
            return result["result"]["value"]
        return None

    def save_recorded_events(self, filename="network_events.json"):
        with open(filename, 'w') as f:
            json.dump(self.recorded_network_events, f, indent=2)
        print(f"Rekaman network events disimpan ke: {filename}")

    def save_game_data(self, filename="game_data.parquet"):
        """
        Menyimpan data game saat ini ke file Parquet.
        """
        try:
            if not self.current_game_data:
                print("Tidak ada data game untuk disimpan.")
                return

            # Konversi data ke DataFrame
            df = pd.DataFrame(self.current_game_data)
            
            # Buat path lengkap
            full_path = os.path.join(GAME_DATA_DIR, filename)
            
            # Langsung simpan ke file Parquet
            df.to_parquet(full_path, index=False)
            print(f"Data game disimpan ke: {full_path} ({len(self.current_game_data)} titik data).")
            
            # Reset data game saat ini
            self.current_game_data = []
            
        except Exception as e:
            print(f"Gagal menyimpan data game ke Parquet: {e}")

    def clear_recorded_events(self):
        self.recorded_network_events = []
        print("Rekaman network events dihapus.")

    def close(self):
        if self.ws:
            self.ws.close()
            print("Koneksi ditutup")

    def load_historical_game_data(self):
        print(f"Memuat data game historis dari folder '{GAME_DATA_DIR}'...")
        count = 0
        for f_name in os.listdir(GAME_DATA_DIR):
            if f_name.endswith(".parquet"):
                file_path = os.path.join(GAME_DATA_DIR, f_name)
                try:
                    df = pd.read_parquet(file_path)
                    self.historical_game_data.append(df)
                    count += 1
                except Exception as e:
                    print(f"Peringatan: Gagal membaca file Parquet {f_name}: {e}")
        print(f"Selesai memuat {count} data game historis.")

def main():
    # Buat folder data jika belum ada
    os.makedirs(GAME_DATA_DIR, exist_ok=True)

    chrome = ChromeCDP()
    try:
        chrome.load_historical_game_data() # Muat data historis saat startup
        chrome.connect() # This now handles creating a new tab and connecting
        chrome.start_network_events_listener() # Start listener thread
        time.sleep(1) # Tambah sedikit delay agar listener thread benar-benar aktif
        
        # Initial setup: enable Page domain, navigate to about:blank, then target URL, then enable Network
        try:
            chrome.send_command("Page.enable") # Activate Page domain
            print("Page domain diaktifkan.")

            chrome.send_command("Page.bringToFront") # Bring tab to front
            print("Tab dibawa ke depan.")

            # Now navigate to the target URL and wait for frameStoppedLoading
            chrome.navigate_to_url(TARGET_URL) # Navigate to the specific URL and wait for frameStoppedLoading
            
            # Try to enable Network domain with retries
            MAX_NETWORK_ENABLE_RETRIES = 5
            for i in range(MAX_NETWORK_ENABLE_RETRIES):
                try:
                    print(f"Mencoba mengaktifkan Network tracking (Percobaan {i+1}/{MAX_NETWORK_ENABLE_RETRIES})...")
                    chrome.send_command("Network.enable") # Activate Network domain after page is stable
                    print("Network tracking diaktifkan.")
                    break # Exit loop if successful
                except TimeoutError:
                    print(f"Timeout mengaktifkan Network tracking. Mencoba lagi...")
                    if i == MAX_NETWORK_ENABLE_RETRIES - 1:
                        raise # Re-raise if all retries fail
                time.sleep(2) # Jeda sebelum coba lagi

            print("\n[*] Sekarang memantau aktivitas jaringan. Tekan Ctrl+C untuk keluar.")
            while True:
                time.sleep(1) # Keep the main thread alive

        except ConnectionError as e:
            print(f"Kesalahan koneksi: {e}")
        except TimeoutError as e:
            print(f"Kesalahan timeout: {e}. Pastikan Chrome berjalan dan port debugging terbuka.")
        except Exception as e:
            print(f"Terjadi kesalahan: {e}")

    finally:
        chrome.close()
        print("Skrip selesai.")

if __name__ == "__main__":
    main()