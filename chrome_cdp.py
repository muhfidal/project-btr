# chrome_cdp_signal_final.py

import json, websocket, requests, time, os, threading, base64, sys, struct, binascii
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

# Final version of chrome_cdp.py with SELL signal detection added
# Changes:
# - After "Nilai Grafik" masuk, cek jika panjang >= 30 dan lakukan deteksi sinyal jual
# - Deteksi jual sederhana: jika skor kemiripan > 0.92 terhadap pola historis

TARGET_URL = "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749772998%26signature%3D1k0NDOJLsdTPQpaXnYK2c57KxO8E9_X2RKGfdzcc2ZDxdaWQhPHaO_hmYFp7X_hOwQaOGXQMZZgelqb4SlfGCg%26hash%3D08938cd46da23c94f2c9eadf5bdf2ec8ac970c54b080d81b5fe017368cd8d847&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D"  # shortened for clarity
GAME_DATA_DIR = "game_data"
POLA_HISTORIS_FILE = "rug_analysis_20250613_093455/pola_menuju_puncak_20250613_093455.csv"

def parse_game_data(hex_string):
    try:
        raw_bytes = binascii.unhexlify(hex_string)
        if not raw_bytes or raw_bytes[0] != 0x32: return {"error": "Byte awal tidak valid"}
        varint_start_index = 3
        varint_end_index = varint_start_index
        while varint_end_index < len(raw_bytes) and (raw_bytes[varint_end_index] & 0x80):
            varint_end_index += 1
        varint_end_index += 1
        varint_bytes = raw_bytes[varint_start_index:varint_end_index]
        integer_value = 0
        shift = 0
        for byte in varint_bytes:
            integer_value |= (byte & 0x7F) << shift
            shift += 7
        float_start_index = varint_end_index + 1
        float_bytes = raw_bytes[float_start_index : float_start_index + 4]
        if len(float_bytes) != 4: return {"error": "Float tidak lengkap"}
        float_value = struct.unpack('<f', float_bytes)[0]
        return {"counter_or_id": integer_value, "graph_value": float_value}
    except Exception as e:
        return {"error": str(e)}

def normalize_window(window):
    if len(window) == 0: return window
    min_val = min(window)
    max_val = max(window)
    return [(v - min_val) / (max_val - min_val) if max_val != min_val else 0 for v in window]

def _calculate_pattern_similarity(data_window, pola_historis):
    if len(data_window) < 30: return 0.0 # Return 0.0 if not enough data
    
    window = np.array(normalize_window(data_window[-30:])).reshape(1, -1)
    
    if not isinstance(pola_historis, pd.DataFrame) or pola_historis.empty:
        return 0.0 # Return 0.0 if historical patterns are not loaded or empty
    
    # Drop 'cluster' column as it's not part of the pattern
    pola_hist_cleaned = pola_historis.drop(columns=[col for col in pola_historis.columns if col.startswith("cluster")], errors='ignore')
    
    if pola_hist_cleaned.empty:
        return 0.0

    pola_hist_scaled = MinMaxScaler().fit_transform(pola_hist_cleaned)

    # Check if historical patterns are 30 points long
    if pola_hist_scaled.shape[1] != 30:
        print(f"[WARNING] Pola historis tidak memiliki 30 titik. Dimensi: {pola_hist_scaled.shape[1]}. Mengabaikan deteksi sinyal.")
        return 0.0
    
    sim = cosine_similarity(window, pola_hist_scaled).flatten()
    skor_maks = sim.max()
    return skor_maks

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
        self._page_load_event = threading.Event()
        self._frame_stopped_loading_event = threading.Event()
        self.recorded_network_events = []
        self.current_game_data = [] # Stores dicts {"ID/Counter": ..., "Nilai Grafik": ...}
        self.pola_hist = None # Will be loaded in load_pola_historis
        self.sell_signal_logged = False  # New: To ensure only log 1x per game
        self.last_similarity_score = 0.0  # New: Simpan skor terakhir

        # Load historical patterns during initialization
        self.load_pola_historis()

    def _get_next_command_id(self):
        with self._lock:
            self._command_id_counter += 1
            return self._command_id_counter

    def connect(self):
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
    
    # New method: detect_sell_signal
    def detect_sell_signal(self):
        if len(self.current_game_data) < 30 or self.pola_hist is None:
            return None

        # Extract only 'Nilai Grafik' for pattern detection
        values = [d['Nilai Grafik'] for d in self.current_game_data if 'Nilai Grafik' in d]
        if len(values) < 30:
            return None

        max_sim = _calculate_pattern_similarity(values, self.pola_hist)
        self.last_similarity_score = max_sim

        if max_sim is not None and max_sim > 0.92 and not self.sell_signal_logged:
            self.sell_signal_logged = True
            return f"!!! SINYAL JUAL TERDETEKSI (Similarity: {max_sim:.2f}) !!!"
        return None

    def _listen(self):
        while True:
            try:
                message = self.ws.recv()
                print(f"[DEBUG] Raw Message from WS: {message[:100]}...") # Log raw message
                sys.stdout.flush()

                try:
                    data = json.loads(message)
                except json.JSONDecodeError as jde:
                    print(f"[ERROR] JSONDecodeError: {jde} - Raw message was not valid JSON. Message: {message[:200]}...")
                    sys.stdout.flush()
                    continue # Skip to next message if it's not valid JSON

                if "id" in data:
                    command_id = data["id"]
                    with self._lock:
                        if command_id in self._response_events:
                            self._response_data[command_id] = data
                            self._response_events[command_id].set()
                elif "method" in data:
                    if data["method"] == "Page.loadEventFired":
                        print("Menerima event Page.loadEventFired.")
                        self._page_load_event.set()
                    
                    if data["method"] == "Page.frameStoppedLoading":
                        print("Menerima event Page.frameStoppedLoading.")
                        self._frame_stopped_loading_event.set()

                    if data["method"].startswith("Network."):
                        self.recorded_network_events.append(data)
                        
                        payload_data_str = None
                        if data["method"] == "Network.webSocketFrameReceived" and "response" in data["params"]:
                            payload_data_str = data["params"]["response"].get("payloadData")
                        elif data["method"] == "Network.webSocketFrameSent" and "payloadData" in data["params"]:
                            payload_data_str = data["params"].get("payloadData")

                        if payload_data_str:
                            print(f"[DEBUG] Type of payload_data_str: {type(payload_data_str)}")
                            sys.stdout.flush()

                            try:
                                decoded_bytes = base64.b64decode(payload_data_str)
                            except binascii.Error as be:
                                print(f"[ERROR] binascii.Error decoding WebSocket payload: {be} - Raw payload_data_str: {payload_data_str[:200]}...")
                                sys.stdout.flush()
                                continue
                                
                            print(f"[DEBUG] Raw WS Payload: {binascii.hexlify(decoded_bytes).decode()}")
                            sys.stdout.flush()

                            if decoded_bytes and decoded_bytes[0] == 0x32:
                                hex_payload = decoded_bytes.hex()
                                analysis_result = parse_game_data(hex_payload)
                                
                                print(f"\nWebSocket Event: {data['method']}")
                                if "error" in analysis_result:
                                    # Game end or malformed packet that's not a graph value
                                    if self.current_game_data:
                                        print("  Sinyal Akhir Game Terdeteksi!")
                                        print(f"[DEBUG] Isi current_game_data sebelum save: {self.current_game_data[-5:]} (5 item terakhir)") # New debug print
                                        sys.stdout.flush() # Flush immediately
                                        timestamp = int(time.time())
                                        filename = f"game_data_{timestamp}.parquet"
                                        self.save_game_data(filename) # Let save_game_data handle filtering and saving
                                        # self.current_game_data, sell_signal_logged, last_similarity_score are reset by save_game_data
                                    
                                    print(f"  Error Analisis: {analysis_result['error']}")
                                    print(f"  Payload Mentah (Base64): {payload_data_str}")
                                else:
                                    # If ID/Counter is 1, this might be a new game start
                                    if analysis_result['counter_or_id'] == 1 and self.current_game_data:
                                        # This means a new game started while previous game data exists.
                                        # Save previous game data before resetting for new game.
                                        print("  --- Awal Game Baru Terdeteksi (ID/Counter: 1). Menyimpan game sebelumnya. ---\n")
                                        print(f"[DEBUG] Isi current_game_data sebelum save (awal game baru): {self.current_game_data[-5:]} (5 item terakhir)") # New debug print
                                        sys.stdout.flush() # Flush immediately
                                        timestamp = int(time.time())
                                        filename = f"game_data_{timestamp}.parquet"
                                        self.save_game_data(filename) # Let save_game_data handle filtering and saving
                                        # self.current_game_data, sell_signal_logged, last_similarity_score are reset by save_game_data
                                    elif analysis_result['counter_or_id'] == 1:
                                        print("  --- Awal Game Baru Terdeteksi (ID/Counter: 1) ---\n")
                                        self.current_game_data = [] # Ensure it's clean if it's the very first game
                                        self.sell_signal_logged = False # Reset flag for new game
                                        self.last_similarity_score = 0.0 # Reset similarity score
                                    
                                    # CRITICAL FIX: Append full dictionary, not just graph_value
                                    self.current_game_data.append({
                                        "ID/Counter": analysis_result['counter_or_id'],
                                        "Nilai Grafik": analysis_result['graph_value']
                                    })
                                    print(f"  ID/Counter: {analysis_result['counter_or_id']}")
                                    print(f"  Nilai Grafik: {analysis_result['graph_value']:.6f}")

                                    # Add the sell signal detection call
                                    sell_signal_message = self.detect_sell_signal()
                                    if sell_signal_message:
                                        print(sell_signal_message)
                                    
                                sys.stdout.flush()

            except websocket.WebSocketConnectionClosedException:
                print("WebSocket connection closed in listener thread.")
                sys.stdout.flush()
                break
            except Exception as e:
                print(f"Error in listener thread: {type(e).__name__}: {e}")
                sys.stdout.flush()
                break

    def start_network_events_listener(self):
        if self.network_events_listener_thread is None or not self.network_events_listener_thread.is_alive():
            self.network_events_listener_thread = threading.Thread(target=self._listen, daemon=True)
            self.network_events_listener_thread.start()
            print("Memulai monitoring network events di latar belakang.")

    def load_pola_historis(self):
        if os.path.exists(POLA_HISTORIS_FILE):
            try:
                df = pd.read_csv(POLA_HISTORIS_FILE)
                hanya_pola = df.drop(columns=[col for col in df.columns if col.startswith("cluster")], errors='ignore')
                self.pola_hist = hanya_pola.dropna()
                if self.pola_hist.empty:
                    print(f"Peringatan: Pola historis dimuat, tetapi tidak ada pola yang valid setelah pembersihan dari {POLA_HISTORIS_FILE}.")
                else:
                    print(f"Pola historis dimuat: {self.pola_hist.shape[0]} pola dari {POLA_HISTORIS_FILE}.")
            except Exception as e:
                print(f"Error memuat pola historis dari {POLA_HISTORIS_FILE}: {e}")
                self.pola_hist = None
        else:
            print(f"File pola historis tidak ditemukan: {POLA_HISTORIS_FILE}. Deteksi sinyal jual mungkin tidak berfungsi.")
            self.pola_hist = None
        
    def enable_network_tracking(self):
        print("Network tracking will be activated after page load.")
        
    def get_network_requests(self):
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
        self._frame_stopped_loading_event.clear()
        self.send_command("Page.navigate", {"url": url})
        print("Menunggu Page.frameStoppedLoading...")
        if not self._frame_stopped_loading_event.wait(timeout=30):
            print("Peringatan: Timeout menunggu Page.frameStoppedLoading untuk navigasi baru.")
        else:
            print("Page.frameStoppedLoading diterima untuk navigasi baru.")
        
    def get_page_source(self):
        history = self.send_command("Page.getNavigationHistory")
        if "result" in history and "entries" in history["result"] and history["result"]["entries"]:
            current_entry = history["result"]["entries"][-1]
            frame_id = current_entry["frameId"]
            url = current_entry["url"]
            return self.send_command("Page.getResourceContent", {"frameId": frame_id, "url": url})
        return {"error": "Could not get page source: no navigation history or frameId found.", "result": {}}

    def get_response_body(self, request_id):
        result = self.send_command("Network.getResponseBody", {"requestId": request_id})
        if "result" in result:
            body = result["result"]["body"]
            if result["result"].get("base64Encoded", False):
                body = base64.b64decode(body).decode('utf-8')
            return body
        return "Tidak dapat mengambil body respons."

    def click_element_by_selector(self, selector):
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
        try:
            self.send_command("Input.enable")
            self.send_command("Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1
            })
            self.send_command("Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1
            })
            print(f"Berhasil mensimulasikan klik pada koordinat ({x}, {y})")
            return True
        except Exception as e:
            print(f"Gagal mensimulasikan klik: {str(e)}")
            return False

    def get_canvas_size(self):
        script = """
        const canvas = document.querySelector('canvas');
        if (canvas) {
            return {
                width: canvas.width, height: canvas.height, offsetX: canvas.getBoundingClientRect().left, offsetY: canvas.getBoundingClientRect().top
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
        try:
            if not self.current_game_data:
                print("Tidak ada data game untuk disimpan.")
                return

            print(f"[DEBUG] Current game data size before saving: {len(self.current_game_data)}")
            
            valid_game_data = []
            for i, item in enumerate(self.current_game_data):
                if isinstance(item, dict) and "ID/Counter" in item and "Nilai Grafik" in item and isinstance(item["Nilai Grafik"], (int, float)):
                    valid_game_data.append(item)
                elif not isinstance(item.get("Nilai Grafik"), (int, float)):
                    print(f"[ERROR] 'Nilai Grafik' for item {i} is not a number. Type: {type(item.get('Nilai Grafik')).__name__}, Value: {item.get('Nilai Grafik')}")
                    sys.stdout.flush()
            sys.stdout.flush()

            if not valid_game_data:
                print("Tidak ada data game yang valid untuk disimpan setelah pembersihan.")
                return

            print(f"[DEBUG] Validated game data before DataFrame: {valid_game_data[-5:]}") # New debug print
            sys.stdout.flush() # Flush immediately

            df = pd.DataFrame(valid_game_data)
            full_path = os.path.join(GAME_DATA_DIR, filename)
            df.to_parquet(full_path, index=False)
            print(f"Data game disimpan ke: {full_path} ({len(valid_game_data)} titik data valid).") # Adjusted length
            self.current_game_data = []
        except Exception as e:
            print(f"Gagal menyimpan data game ke Parquet: {type(e).__name__}: {e}")
            sys.stdout.flush()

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
                    count += 1
                except Exception as e:
                    print(f"Peringatan: Gagal membaca file Parquet {f_name}: {e}")
        print(f"Selesai memuat {count} data game historis.")

def main():
    os.makedirs(GAME_DATA_DIR, exist_ok=True)
    chrome = ChromeCDP()
    try:
        chrome.connect()
        chrome.start_network_events_listener()
        time.sleep(1)

        chrome.send_command("Page.enable")
        print("Page domain diaktifkan.")
        chrome.send_command("Page.bringToFront")
        print("Tab dibawa ke depan.")
        chrome.navigate_to_url(TARGET_URL)
        
        MAX_NETWORK_ENABLE_RETRIES = 5
        for i in range(MAX_NETWORK_ENABLE_RETRIES):
            try:
                print(f"Mencoba mengaktifkan Network tracking (Percobaan {i+1}/{MAX_NETWORK_ENABLE_RETRIES})...")
                chrome.send_command("Network.enable")
                print("Network tracking diaktifkan.")
                break
            except TimeoutError:
                print(f"Timeout mengaktifkan Network tracking. Mencoba lagi...")
                if i == MAX_NETWORK_ENABLE_RETRIES - 1:
                    raise
            time.sleep(2)

        print("\n[*] Sekarang memantau aktivitas jaringan. Tekan Ctrl+C untuk keluar.")
        while True: time.sleep(1)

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
