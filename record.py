import json
import websocket
import requests
import time
import os
import threading
import base64
import sys
import struct
import binascii
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from scipy.signal import find_peaks
from collections import defaultdict
from datetime import datetime # Import datetime for timestamps

# Define colors for Windows
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    MAGENTA = '\033[95m'

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_message(message, color=Colors.ENDC):
    print(f"[{get_timestamp()}] {color}{message}{Colors.ENDC}")
    sys.stdout.flush()

def clear_screen():
    """Membersihkan layar terminal"""
    os.system('cls' if os.name == 'nt' else 'clear')

# Define the target URL globally
TARGET_URL = "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D"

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

        if len(float_bytes) != 4:
            return {"error": "Tidak cukup byte untuk nilai float."}

        float_value = struct.unpack('<f', float_bytes)[0]

        return {
            "counter_or_id": integer_value,
            "graph_value": float_value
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
        self._frame_stopped_loading_event = threading.Event()
        self.current_game_data = []
        self.historical_game_data = []
        self.pattern_model = None
        self.pattern_scaler = None
        self.pattern_groups = None
        self.is_game_in_progress = False
        self.initial_pattern_group_id = None  # Stores the determined pattern group at the start
        self.initial_pattern_characteristics = None # Stores characteristics of the determined pattern
        self.INITIAL_PATTERN_DETERMINATION_THRESHOLD = 50 # Number of data points to collect before determining pattern
        self.initialize_pattern_analysis()

    def initialize_pattern_analysis(self):
        if not self.historical_game_data:
            log_message("Memuat data historis untuk analisis pola...", Colors.YELLOW)
            self.load_historical_game_data()
        
        if self.historical_game_data:
            all_features = []
            for df in self.historical_game_data:
                sequence = df['Nilai Grafik'].values
                # Ensure sequence is not empty or contains NaN before extracting features
                if len(sequence) > 0 and not np.isnan(sequence).all():
                    features = self.extract_pattern_features(sequence)
                    all_features.append(features)
            
            if not all_features: # If no valid features extracted
                log_message("Tidak ada data historis yang valid untuk melatih model pola.", Colors.RED)
                return

            self.pattern_scaler = StandardScaler()
            features_scaled = self.pattern_scaler.fit_transform(all_features)
            
            self.pattern_model = KMeans(n_clusters=5, random_state=42, n_init=10) # Added n_init for modern KMeans
            self.pattern_model.fit(features_scaled)
            
            self.pattern_groups = defaultdict(list)
            for i, df in enumerate(self.historical_game_data):
                sequence = df['Nilai Grafik'].values
                if len(sequence) > 0 and not np.isnan(sequence).all():
                    features = self.extract_pattern_features(sequence)
                    cluster_id = self.pattern_model.predict(features.reshape(1, -1))[0] # Reshape for single prediction
                    self.pattern_groups[cluster_id].append({
                        'values': sequence,
                        'peak_analysis': self.analyze_peak_points(sequence)
                    })
            
            log_message("Model analisis pola berhasil diinisialisasi", Colors.GREEN)

    def extract_pattern_features(self, sequence):
        """Ekstrak fitur-fitur dari pola grafik"""
        # Handle cases where sequence might be too short or contain only one value
        if len(sequence) < 2 or np.all(sequence == sequence[0]):
            # Return a default array of zeros or handle as an error
            return np.zeros(14) # Assuming 14 features

        # Normalisasi sequence
        min_val = np.min(sequence)
        max_val = np.max(sequence)
        if (max_val - min_val) == 0: # Avoid division by zero if all values are the same
            norm_seq = np.zeros_like(sequence, dtype=np.float64)
        else:
            norm_seq = (sequence - min_val) / (max_val - min_val)
        
        # Fitur dasar
        mean = np.mean(norm_seq)
        std = np.std(norm_seq)
        
        # Fitur perubahan
        changes = np.diff(norm_seq)
        positive_changes = np.sum(changes > 0)
        negative_changes = np.sum(changes < 0)
        total_changes = len(changes)
        
        # Handle division by zero for total_changes
        pos_change_ratio = positive_changes / total_changes if total_changes > 0 else 0
        neg_change_ratio = negative_changes / total_changes if total_changes > 0 else 0

        # Fitur tren
        slope = np.polyfit(np.arange(len(norm_seq)), norm_seq, 1)[0]
        
        # Fitur volatilitas
        volatility = np.std(changes)
        
        # Fitur momentum
        momentum = np.mean(changes[-5:]) if len(changes) >= 5 else np.mean(changes)
        
        # Fitur distribusi
        q25, q75 = np.percentile(norm_seq, [25, 75])
        iqr = q75 - q25
        
        # Fitur puncak
        peaks = self.analyze_peak_points(sequence)
        if peaks and peaks['num_peaks'] > 0:
            peak_positions = peaks['top_3_positions']
            peak_values = peaks['top_3_values']
        else:
            peak_positions = [0, 0, 0]
            peak_values = [0, 0, 0]
        
        # Ensure all feature values are finite
        features_array = np.array([
            mean, std,
            pos_change_ratio,
            neg_change_ratio,
            slope,
            volatility,
            momentum,
            iqr,
            peak_positions[0] if len(peak_positions) > 0 else 0,
            peak_positions[1] if len(peak_positions) > 1 else 0,
            peak_positions[2] if len(peak_positions) > 2 else 0,
            peak_values[0] if len(peak_values) > 0 else 0,
            peak_values[1] if len(peak_values) > 1 else 0,
            peak_values[2] if len(peak_values) > 2 else 0
        ], dtype=np.float64)
        
        # Replace any potential NaN or Inf with 0 or a reasonable default
        features_array[np.isnan(features_array)] = 0
        features_array[np.isinf(features_array)] = 0

        return features_array


    def analyze_peak_points(self, sequence):
        # Handle empty or very short sequences
        if len(sequence) < 5: # find_peaks needs at least distance + 1 points
            return None
        
        peaks, properties = find_peaks(sequence, distance=5, prominence=0.5)
        
        if len(peaks) > 0:
            peak_values = sequence[peaks]
            sorted_indices = np.argsort(peak_values)[::-1]
            sorted_peaks = peaks[sorted_indices]
            sorted_values = peak_values[sorted_indices]
            
            top_3_peaks = sorted_peaks[:3] if len(sorted_peaks) >= 3 else sorted_peaks
            top_3_values = sorted_values[:3] if len(sorted_values) >= 3 else sorted_values
            
            sequence_length = len(sequence)
            top_3_positions = [peak / sequence_length for peak in top_3_peaks]
            
            return {
                'peak_indices': sorted_peaks,
                'peak_values': sorted_values,
                'num_peaks': len(peaks),
                'top_3_indices': top_3_peaks,
                'top_3_values': top_3_values,
                'top_3_positions': top_3_positions
            }
        return None

    def analyze_current_game(self, sequence_data):
        # This function is now used to get analysis for a given sequence,
        # primarily for initial pattern determination and game end summary.
        # It no longer relies on self.current_game_data implicitly.
        if not sequence_data or len(sequence_data) < self.INITIAL_PATTERN_DETERMINATION_THRESHOLD:
            log_message(f"[Analyze Current Game] Data tidak cukup ({len(sequence_data)} data poin) untuk analisis pola. Minimal {self.INITIAL_PATTERN_DETERMINATION_THRESHOLD} diperlukan.", Colors.YELLOW)
            return None
        
        # Handle both list of dictionaries and list of floats
        if isinstance(sequence_data[0], dict):
            sequence = np.array([d['Nilai Grafik'] for d in sequence_data])
        else:
            sequence = np.array(sequence_data)
            
        features = self.extract_pattern_features(sequence)
        
        # Check if features are valid after extraction
        if np.isnan(features).any() or np.isinf(features).any():
            log_message("[Analyze Current Game] Fitur yang diekstrak tidak valid (NaN/Inf). Melewatkan analisis pola.", Colors.RED)
            return None

        # Ensure pattern_scaler and pattern_model are initialized
        if self.pattern_scaler is None or self.pattern_model is None:
            log_message("[Analyze Current Game] Model pola atau scaler belum diinisialisasi. Pastikan load_historical_game_data() dan initialize_pattern_analysis() berhasil.", Colors.RED)
            return None

        features_scaled = self.pattern_scaler.transform(features.reshape(1, -1))
        cluster_id = self.pattern_model.predict(features_scaled)[0]
        peak_analysis = self.analyze_peak_points(sequence) # Analyze peaks for the current sequence
        
        # Get historical peak positions for the determined cluster
        group_games_historical = self.pattern_groups[cluster_id]
        historical_peak_positions = [[], [], []]
        for game in group_games_historical:
            if game['peak_analysis']:
                for i, pos in enumerate(game['peak_analysis']['top_3_positions']):
                    if i < 3:
                        historical_peak_positions[i].append(pos)
        
        sell_signals = []
        current_position = len(sequence) / self.INITIAL_PATTERN_DETERMINATION_THRESHOLD # Relative position of current game
        
        for i in range(3):
            if historical_peak_positions[i]:
                early_peaks = sum(1 for pos in historical_peak_positions[i] if pos < 0.33)
                mid_peaks = sum(1 for pos in historical_peak_positions[i] if 0.33 <= pos <= 0.66)
                late_peaks = sum(1 for pos in historical_peak_positions[i] if pos > 0.66)
                
                total_peaks = len(historical_peak_positions[i])
                
                # Avoid division by zero if total_peaks is 0
                early_prob = early_peaks / total_peaks if total_peaks > 0 else 0
                mid_prob = mid_peaks / total_peaks if total_peaks > 0 else 0
                late_prob = late_peaks / total_peaks if total_peaks > 0 else 0
                
                if current_position < 0.33 and early_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': early_prob,
                        'position': 'Awal',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di awal game"
                    })
                elif 0.33 <= current_position <= 0.66 and mid_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': mid_prob,
                        'position': 'Tengah',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di tengah game"
                    })
                elif current_position > 0.66 and late_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': late_prob,
                        'position': 'Akhir',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di akhir game"
                    })
        
        return {
            'pattern_group': cluster_id + 1,
            'sell_signals': sell_signals,
            'current_position': current_position,
            'peak_analysis': peak_analysis # This is for current game's peaks
        }

    def _get_next_command_id(self):
        with self._lock:
            self._command_id_counter += 1
            return self._command_id_counter

    def connect(self):
        log_message("Mencoba membuat tab baru untuk koneksi CDP...", Colors.YELLOW)
        try:
            new_tab_response = requests.put(f"{self.debugger_url}/json/new").json()
            page_target = new_tab_response
            log_message(f"Tab baru berhasil dibuat: {page_target.get('url', 'URL tidak tersedia')}", Colors.GREEN)
        except Exception as e:
            raise ConnectionError(f"{Colors.RED}Gagal membuat tab baru: {e}. Pastikan Chrome berjalan dengan --remote-debugging-port=9222 dan tidak ada masalah firewall/izin.{Colors.ENDC}")

        self.target_id = page_target['id']
        ws_url = page_target['webSocketDebuggerUrl']

        if not ws_url:
            raise Exception(f"{Colors.RED}Tidak dapat menemukan webSocketDebuggerUrl untuk target baru {page_target.get('url', 'unknown')}.{Colors.ENDC}")

        self.ws = websocket.create_connection(ws_url)
        log_message(f"Terhubung ke Chrome DevTools Protocol untuk target: {page_target['url']}", Colors.GREEN)
        time.sleep(0.5)
        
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

    def get_pattern_description(self, cluster_id):
        descriptions = {
            0: {
                "name": "Pola Awal Tinggi",
                "characteristics": [
                    "Titik tertinggi #1 sering muncul di awal game (0-33%)",
                    "Titik tertinggi #2 dan #3 cenderung menurun",
                    "Potensi rug di tengah game",
                    "Sinyal jual terbaik di awal game",
                    "Entry paling tinggi di 0-10% dari durasi game"
                ]
            },
            1: {
                "name": "Pola Tengah Tinggi",
                "characteristics": [
                    "Titik tertinggi #1 sering muncul di tengah game (33-66%)",
                    "Titik tertinggi #2 dan #3 cenderung stabil",
                    "Potensi rug di akhir game",
                    "Sinyal jual terbaik di tengah game",
                    "Entry paling tinggi di 30-50% dari durasi game"
                ]
            },
            2: {
                "name": "Pola Akhir Tinggi",
                "characteristics": [
                    "Titik tertinggi #1 sering muncul di akhir game (66-100%)",
                    "Titik tertinggi #2 dan #3 cenderung naik",
                    "Potensi rug minimal",
                    "Sinyal jual terbaik di akhir game",
                    "Entry paling tinggi di 60-80% dari durasi game"
                ]
            },
            3: {
                "name": "Pola Fluktuatif",
                "characteristics": [
                    "Titik tertinggi tersebar merata",
                    "Banyak fluktuasi nilai",
                    "Potensi rug di setiap fase",
                    "Perlu analisis lebih detail untuk sinyal jual",
                    "Entry paling tinggi sangat bervariasi, hati-hati"
                ]
            },
            4: {
                "name": "Pola Stabil",
                "characteristics": [
                    "Titik tertinggi cenderung stabil",
                    "Perubahan nilai gradual",
                    "Potensi rug minimal",
                    "Sinyal jual berdasarkan tren",
                    "Entry paling tinggi di awal tren naik"
                ]
            }
        }
        return descriptions.get(cluster_id, {
            "name": "Pola Tidak Dikenal",
            "characteristics": ["Karakteristik pola belum teridentifikasi"]
        })

    def _listen_for_events(self):
        while True:
            try:
                message = self.ws.recv()
                data = json.loads(message)

                if "id" in data:
                    command_id = data["id"]
                    with self._lock:
                        if command_id in self._response_events:
                            self._response_data[command_id] = data
                            self._response_events[command_id].set()
                elif "method" in data:
                    if data["method"].startswith("Network."):
                        payload_data_str = None
                        if data["method"] == "Network.webSocketFrameReceived" and "response" in data["params"]:
                            payload_data_str = data["params"].get("response", {}).get("payloadData")
                        elif data["method"] == "Network.webSocketFrameSent" and "payloadData" in data["params"]:
                            payload_data_str = data["params"].get("payloadData")

                        if payload_data_str:
                            try:
                                decoded_bytes = base64.b64decode(payload_data_str)
                                if decoded_bytes and decoded_bytes[0] == 0x32:
                                    hex_payload = decoded_bytes.hex()
                                    analysis_result = parse_game_data(hex_payload)

                                    if "error" in analysis_result:
                                        error_message = analysis_result['error'].strip()

                                        if not self.is_game_in_progress and error_message == "Tidak cukup byte untuk nilai float.":
                                            # Ini adalah error yang diharapkan di awal/akhir game, tidak perlu di-log jika game belum dimulai
                                            continue

                                        if self.is_game_in_progress: # Error ini menandakan akhir game (game aktif, error berarti selesai)
                                            log_message(f"=== GAME SELESAI === (Timestamp: {get_timestamp()})", Colors.YELLOW)
                                            game_duration = "N/A"
                                            if self.current_game_data and len(self.current_game_data) > 0:
                                                game_duration = f"{time.time() - self.current_game_data[0]['timestamp']:.1f} detik"

                                            log_message(f"Game berakhir karena payload tidak valid: '{error_message}'.", Colors.YELLOW)
                                            log_message(f"Durasi Game: {game_duration}", Colors.YELLOW)

                                            if self.initial_pattern_group_id is not None and self.initial_pattern_characteristics is not None:
                                                log_message(f"Kelompok Pola (Awal): {self.initial_pattern_group_id} - {self.initial_pattern_characteristics['name']}", Colors.CYAN)
                                                log_message("\n--- Karakteristik Pola (Awal) ---", Colors.BLUE)
                                                for char in self.initial_pattern_characteristics['characteristics']:
                                                    log_message(f"  - {char}")
                                                log_message("----------------------------------", Colors.BLUE)
                                            else:
                                                log_message("Informasi pola awal tidak tersedia (mungkin data kurang atau game berakhir terlalu cepat).", Colors.YELLOW)

                                            log_message(f"Total Data Points: {len(self.current_game_data)}", Colors.GREEN)

                                            if self.current_game_data:
                                                values = [d['Nilai Grafik'] for d in self.current_game_data]
                                                max_value = max(values)
                                                min_value = min(values)
                                                avg_value = sum(values) / len(values)
                                                log_message("Statistik Game:", Colors.BLUE)
                                                log_message(f"- Nilai Tertinggi: {max_value:.6f}")
                                                log_message(f"- Nilai Terendah: {min_value:.6f}")
                                                log_message(f"- Nilai Rata-rata: {avg_value:.6f}")
                                            else:
                                                log_message("Tidak ada data grafik untuk statistik game.", Colors.YELLOW)

                                            log_message("\n=== EVALUASI POLA AKHIR GAME ===", Colors.HEADER)
                                            if self.current_game_data and len(self.current_game_data) >= self.INITIAL_PATTERN_DETERMINATION_THRESHOLD: # Perlu cukup data untuk analisis
                                                final_game_analysis = self.analyze_current_game(self.current_game_data)
                                                if final_game_analysis:
                                                    final_pattern_group = final_game_analysis['pattern_group']
                                                    final_pattern_info = self.get_pattern_description(final_pattern_group - 1)
                                                    log_message(f"Pola Akhir Game: Kelompok {final_pattern_group} - {final_pattern_info['name']}", Colors.CYAN)

                                                    if self.initial_pattern_group_id is not None:
                                                        if final_pattern_group == self.initial_pattern_group_id:
                                                            log_message("Kesesuaian Pola: Pola akhir game SAMA dengan pola awal yang terdeteksi.", Colors.GREEN)
                                                        else:
                                                            log_message(f"Kesesuaian Pola: Pola akhir game ({final_pattern_group}) BERBEDA dari pola awal ({self.initial_pattern_group_id}). Perubahan pola terdeteksi!", Colors.YELLOW)
                                                    else:
                                                        log_message("Tidak dapat membandingkan dengan pola awal (pola awal tidak terdeteksi).", Colors.YELLOW)

                                                    log_message("Pola ini sesuai dengan salah satu kelompok dalam dataset historis.", Colors.GREEN)
                                                else:
                                                    log_message("Gagal menganalisis pola akhir game. Mungkin data tidak memenuhi syarat analisis.", Colors.RED)
                                            else:
                                                log_message("Tidak ada cukup data game untuk evaluasi pola akhir (minimal {self.INITIAL_PATTERN_DETERMINATION_THRESHOLD} data poin diperlukan).", Colors.YELLOW)

                                            self.save_game_data()
                                            
                                            # Ringkasan akhir game yang lebih informatif
                                            log_message("\n=== RINGKASAN AKHIR GAME ===", Colors.HEADER)
                                            log_message(f"Durasi Total Game: {game_duration}", Colors.INFO)
                                            log_message(f"Total Data Poin Terkumpul: {len(self.current_game_data)}", Colors.INFO)
                                            
                                            # Penentuan pola akhir untuk ringkasan
                                            final_pattern_group_id_summary = None
                                            final_pattern_characteristics_summary = "Tidak Terdeteksi"
                                            if self.current_game_data and len(self.current_game_data) >= self.INITIAL_PATTERN_DETERMINATION_THRESHOLD:
                                                final_analysis_result_summary = self.analyze_current_game(self.current_game_data)
                                                if final_analysis_result_summary:
                                                    final_pattern_group_id_summary = final_analysis_result_summary['pattern_group']
                                                    final_pattern_characteristics_summary = self.get_pattern_description(final_pattern_group_id_summary - 1)['name']

                                            log_message(f"Pola Awal Terdeteksi: Kelompok {self.initial_pattern_group_id}" if self.initial_pattern_group_id else "Pola Awal Terdeteksi: TIDAK DITEMUKAN", Colors.INFO)
                                            log_message(f"Pola Akhir Terdeteksi: Kelompok {final_pattern_group_id_summary} - {final_pattern_characteristics_summary}" if final_pattern_group_id_summary else "Pola Akhir Terdeteksi: TIDAK DITEMUKAN", Colors.INFO)

                                            pattern_change_status = "TETAP" if final_pattern_group_id_summary == self.initial_pattern_group_id and self.initial_pattern_group_id is not None else ("BERUBAH" if self.initial_pattern_group_id is not None else "N/A")
                                            log_message(f"Status Perubahan Pola: {pattern_change_status}", Colors.INFO)

                                            historical_comparison = self.compare_with_historical_data()
                                            log_message(f"Kemiripan dengan Dataset Historis: {historical_comparison['similarity_score']:.2f}%", Colors.INFO)
                                            if historical_comparison['closest_pattern']:
                                                closest_pattern_name = self.get_pattern_description(historical_comparison['closest_pattern'] - 1)['name']
                                                log_message(f"Pola Historis Terdekat: Kelompok {historical_comparison['closest_pattern']} - {closest_pattern_name}", Colors.INFO)
                                            else:
                                                log_message("Pola Historis Terdekat: Tidak Ditemukan.", Colors.INFO)
                                            
                                            self.current_game_data = []
                                            self.is_game_in_progress = False
                                            self.initial_pattern_group_id = None
                                            self.initial_pattern_characteristics = None
                                            
                                            log_message("\n--- SISTEM SIAP UNTUK GAME BARU ---", Colors.HEADER)
                                            log_message("Status: Menunggu Permulaan Game Baru...", Colors.GREEN)
                                            log_message("Sistem: Aktif dan Memonitor", Colors.INFO)
                                            log_message("Analisis: Siap untuk Pola Baru", Colors.INFO)
                                            log_message("Koneksi: Stabil", Colors.INFO)
                                            log_message("=" * 50, Colors.INFO)
                                            
                                            while not self.is_game_in_progress:
                                                time.sleep(0.1)
                                                if self.is_game_in_progress:
                                                    break
                                            
                                            continue
                                        else: # Game TIDAK berlangsung, dan ini error LAIN yang perlu di-log
                                            log_message(f"Error Analisis (Game Tidak Berlangsung): {error_message}", Colors.RED)
                                            continue # Lanjutkan setelah log error lainnya
                                    else: # Tidak ada error, proses data game
                                        if analysis_result['counter_or_id'] == 1:
                                            log_message(f"=== GAME BARU DIMULAI === (Timestamp: {get_timestamp()})", Colors.GREEN)
                                            self.is_game_in_progress = True
                                            self.current_game_data = []
                                            self.initial_pattern_group_id = None
                                            self.initial_pattern_characteristics = None

                                        if self.is_game_in_progress:
                                            self.current_game_data.append({
                                                'timestamp': time.time(),
                                                'Nilai Grafik': analysis_result['graph_value'],
                                                'counter_or_id': analysis_result['counter_or_id']
                                            })

                                            # Tentukan pola awal jika belum ditentukan dan data cukup terkumpul
                                            if self.initial_pattern_group_id is None and len(self.current_game_data) >= self.INITIAL_PATTERN_DETERMINATION_THRESHOLD:
                                                log_message(f"Menentukan pola awal game ({len(self.current_game_data)} data poin terkumpul)...", Colors.CYAN)
                                                initial_analysis = self.analyze_current_game(self.current_game_data)
                                                if initial_analysis:
                                                    self.initial_pattern_group_id = initial_analysis['pattern_group']
                                                    self.initial_pattern_characteristics = self.get_pattern_description(self.initial_pattern_group_id - 1)

                                                    log_message(f"Pola Awal Game Ditemukan: Kelompok {self.initial_pattern_group_id} - {self.initial_pattern_characteristics['name']} (Timestamp: {get_timestamp()})", Colors.CYAN)
                                                    log_message("\n--- Karakteristik Pola Awal ---", Colors.BLUE)
                                                    for char in self.initial_pattern_characteristics['characteristics']:
                                                        log_message(f"  - {char}")
                                                    log_message("-------------------------------", Colors.BLUE)

                                                    # Tambahkan rentang nilai grafik yang digunakan untuk penentuan pola awal
                                                    current_values_for_pattern = [d['Nilai Grafik'] for d in self.current_game_data]
                                                    if current_values_for_pattern:
                                                        log_message(f"Rentang Nilai Grafik (Pola Awal): Min={min(current_values_for_pattern):.6f}, Max={max(current_values_for_pattern):.6f}", Colors.CYAN)

                                                    if self.initial_pattern_group_id == 1:
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Perhatian: Kelompok Pola 1 - Fokus pada sell di awal game!{Colors.ENDC}", "info")
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Rekomendasi Entry: {self.initial_pattern_characteristics['characteristics'][4]}. Pertimbangkan untuk Sell di Counter ID rendah (0-20).{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 2:
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Perhatian: Kelompok Pola 2 - Fokus pada sell di tengah game!{Colors.ENDC}", "info")
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Rekomendasi Entry: {self.initial_pattern_characteristics['characteristics'][4]}. Pertimbangkan untuk Sell di Counter ID menengah (20-40).{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 3:
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Perhatian: Kelompok Pola 3 - Fokus pada sell di akhir game!{Colors.ENDC}", "info")
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Rekomendasi Entry: {self.initial_pattern_characteristics['characteristics'][4]}. Pertimbangkan untuk Sell di Counter ID tinggi (40+).{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 4:
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Perhatian: Kelompok Pola 4 - Sangat fluktuatif, hati-hati saat sell!{Colors.ENDC}", "info")
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Rekomendasi Entry: {self.initial_pattern_characteristics['characteristics'][4]}. Waspada terhadap perubahan cepat.{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 5:
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Perhatian: Kelompok Pola 5 - Sell berdasarkan tren naik!{Colors.ENDC}", "info")
                                                        log_message(f"{Colors.BOLD}{Colors.YELLOW}Rekomendasi Entry: {self.initial_pattern_characteristics['characteristics'][4]}. Ikuti momentum tren naik.{Colors.ENDC}", "info")
                                                    else:
                                                        log_message("Gagal menentukan pola awal game.", Colors.RED)

                                            if self.initial_pattern_group_id is not None:
                                                current_sequence = [d['Nilai Grafik'] for d in self.current_game_data]
                                                sell_signals = self._get_sell_signals_for_fixed_pattern(current_sequence, self.initial_pattern_group_id)
                                                if sell_signals and sell_signals['sell_signals']: # Hanya log jika ada sinyal jual
                                                    log_message(f"=== SINYAL SELL TERDETEKSI === (Timestamp: {get_timestamp()})", Colors.RED)
                                                    log_message(f"Kelompok Pola: {self.initial_pattern_group_id} - {self.initial_pattern_characteristics['name']}", Colors.CYAN)
                                                    log_message(f"Counter ID Saat Ini: {self.current_game_data[-1]['counter_or_id']}", Colors.BLUE)
                                                    log_message(f"Nilai Grafik Saat Ini: {self.current_game_data[-1]['Nilai Grafik']:.6f}", Colors.BLUE)
                                                    log_message("\n--- Karakteristik Pola Terdeteksi ---", Colors.YELLOW)
                                                    for char in self.initial_pattern_characteristics['characteristics']:
                                                        log_message(f"  - {char}")
                                                    log_message("---------------------------------------", Colors.YELLOW)
                                                    log_message("Peluang Sell:", Colors.GREEN)
                                                    for signal in sell_signals['sell_signals']:
                                                        log_message(f"- {signal['message']} (Confidence: {signal['confidence']*100:.1f}%) di posisi {signal['position']}")
                                                    
                                                    # Tambahkan pesan khusus berdasarkan kelompok pola
                                                    if self.initial_pattern_group_id == 1:
                                                        log_message(f"{Colors.BOLD}{Colors.RED}TINDAK SEKARANG: Waktu terbaik untuk sell di Pola Awal Tinggi!{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 2:
                                                        log_message(f"{Colors.BOLD}{Colors.RED}TINDAK SEKARANG: Waktu terbaik untuk sell di Pola Tengah Tinggi!{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 3:
                                                        log_message(f"{Colors.BOLD}{Colors.RED}TINDAK SEKARANG: Waktu terbaik untuk sell di Pola Akhir Tinggi!{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 4:
                                                        log_message(f"{Colors.BOLD}{Colors.RED}TINDAK SEKARANG: Sell segera (Pola Fluktuatif), risiko tinggi!{Colors.ENDC}", "info")
                                                    elif self.initial_pattern_group_id == 5:
                                                        log_message(f"{Colors.BOLD}{Colors.RED}TINDAK SEKARANG: Sell segera (Pola Stabil), ikuti tren!{Colors.ENDC}", "info")
                            except Exception as e_inner:
                                log_message(f"Error dalam pemrosesan payload data ({hex_payload if 'hex_payload' in locals() else 'N/A'}): {e_inner}", Colors.RED)
            except websocket.WebSocketConnectionClosedException:
                log_message("WebSocket connection closed in listener thread. Menghubungkan kembali...", Colors.RED)
                break
            except Exception as e:
                log_message(f"Error dalam event listener (unexpected): {str(e)}", Colors.RED)
    
    def _get_sell_signals_for_fixed_pattern(self, current_sequence, fixed_cluster_id):
        """
        Mengevaluasi sinyal jual berdasarkan pola yang sudah ditentukan (fixed_cluster_id)
        dan posisi saat ini di current_sequence.
        """
        if self.pattern_groups is None or fixed_cluster_id not in self.pattern_groups:
            return None
        
        group_games_historical = self.pattern_groups[fixed_cluster_id]
        if not group_games_historical: # Handle empty group
            return None

        historical_peak_positions = [[], [], []]
        for game in group_games_historical:
            if game['peak_analysis']:
                for i, pos in enumerate(game['peak_analysis']['top_3_positions']):
                    if i < 3:
                        historical_peak_positions[i].append(pos)
        
        sell_signals = []
        current_position = len(current_sequence) / 100 # Relative position of current game
        
        for i in range(3):
            if historical_peak_positions[i]:
                early_peaks = sum(1 for pos in historical_peak_positions[i] if pos < 0.33)
                mid_peaks = sum(1 for pos in historical_peak_positions[i] if 0.33 <= pos <= 0.66)
                late_peaks = sum(1 for pos in historical_peak_positions[i] if pos > 0.66)
                
                total_peaks = len(historical_peak_positions[i])
                
                # Avoid division by zero if total_peaks is 0
                early_prob = early_peaks / total_peaks if total_peaks > 0 else 0
                mid_prob = mid_peaks / total_peaks if total_peaks > 0 else 0
                late_prob = late_peaks / total_peaks if total_peaks > 0 else 0
                
                if current_position < 0.33 and early_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': early_prob,
                        'position': 'Awal',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di awal game"
                    })
                elif 0.33 <= current_position <= 0.66 and mid_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': mid_prob,
                        'position': 'Tengah',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di tengah game"
                    })
                elif current_position > 0.66 and late_prob > 0.5:
                    sell_signals.append({
                        'type': f'Titik Tertinggi #{i+1}',
                        'confidence': late_prob,
                        'position': 'Akhir',
                        'message': f"Peluang tinggi titik tertinggi #{i+1} di akhir game"
                    })
        
        return {
            'sell_signals': sell_signals,
            'current_position': current_position,
        }

    def start_network_events_listener(self):
        if self.network_events_listener_thread is None or not self.network_events_listener_thread.is_alive():
            self.network_events_listener_thread = threading.Thread(target=self._listen_for_events, daemon=True)
            self.network_events_listener_thread.start()
            log_message("Memulai monitoring network events di latar belakang.", Colors.CYAN)

    def navigate_to_url(self, url):
        log_message(f"Menavigasi ke: {url}", Colors.BLUE)
        self._frame_stopped_loading_event.clear()
        self.send_command("Page.navigate", {"url": url})
        log_message("Menunggu Page.frameStoppedLoading...", Colors.YELLOW)
        if not self._frame_stopped_loading_event.wait(timeout=30):
            log_message("Peringatan: Timeout menunggu Page.frameStoppedLoading untuk navigasi baru.", Colors.YELLOW)
        else:
            log_message("Page.frameStoppedLoading diterima untuk navigasi baru.", Colors.GREEN)

    def save_game_data(self, filename="game_data.parquet"):
        try:
            if not self.current_game_data:
                log_message("Tidak ada data game untuk disimpan.", Colors.YELLOW)
                return

            df = pd.DataFrame(self.current_game_data)
            full_path = os.path.join(GAME_DATA_DIR, filename)
            df.to_parquet(full_path, index=False)
            log_message(f"Data game disimpan ke: {full_path} ({len(self.current_game_data)} titik data).", Colors.GREEN)
            
        except Exception as e:
            log_message(f"Gagal menyimpan data game ke Parquet: {e}", Colors.RED)

    def close(self):
        if self.ws:
            self.ws.close()
            log_message("Koneksi ditutup", Colors.YELLOW)

    def load_historical_game_data(self):
        log_message(f"Memuat data game historis dari folder '{GAME_DATA_DIR}'...", Colors.YELLOW)
        count = 0
        for f_name in os.listdir(GAME_DATA_DIR):
            if f_name.endswith(".parquet"):
                file_path = os.path.join(GAME_DATA_DIR, f_name)
                try:
                    df = pd.read_parquet(file_path)
                    self.historical_game_data.append(df)
                    count += 1
                except Exception as e:
                    log_message(f"Peringatan: Gagal membaca file Parquet {f_name}: {e}", Colors.RED)
        log_message(f"Selesai memuat {count} data game historis.", Colors.GREEN)

    def compare_with_historical_data(self):
        """Membandingkan data game saat ini dengan dataset historis"""
        if not self.current_game_data or len(self.current_game_data) == 0:
            return {
                'similarity_score': 0,
                'closest_pattern': None
            }
        
        # Ekstrak nilai grafik dari data saat ini
        current_values = [d['Nilai Grafik'] for d in self.current_game_data]
        
        # Hitung fitur untuk data saat ini
        current_features = self.extract_pattern_features(np.array(current_values))
        
        # Bandingkan dengan setiap game dalam dataset historis
        best_similarity = 0
        closest_pattern = None
        
        for cluster_id, games in self.pattern_groups.items():
            for game in games:
                if 'values' in game and len(game['values']) > 0:
                    # Hitung fitur untuk game historis
                    historical_features = self.extract_pattern_features(game['values'])
                    
                    # Hitung similarity score (cosine similarity)
                    similarity = np.dot(current_features, historical_features) / (
                        np.linalg.norm(current_features) * np.linalg.norm(historical_features)
                    )
                    
                    if similarity > best_similarity:
                        best_similarity = similarity
                        closest_pattern = cluster_id + 1  # +1 karena cluster_id dimulai dari 0
        
        return {
            'similarity_score': best_similarity * 100,  # Convert to percentage
            'closest_pattern': closest_pattern
        }

def main():
    os.makedirs(GAME_DATA_DIR, exist_ok=True)

    chrome = ChromeCDP()
    try:
        chrome.load_historical_game_data()
        chrome.connect()
        chrome.start_network_events_listener()
        time.sleep(1)
        
        try:
            chrome.send_command("Page.enable")
            log_message("Page domain diaktifkan.", Colors.GREEN)

            chrome.send_command("Page.bringToFront")
            log_message("Tab dibawa ke depan.", Colors.GREEN)

            chrome.navigate_to_url(TARGET_URL)
            
            MAX_NETWORK_ENABLE_RETRIES = 5
            for i in range(MAX_NETWORK_ENABLE_RETRIES):
                try:
                    log_message(f"Mencoba mengaktifkan Network tracking (Percobaan {i+1}/{MAX_NETWORK_ENABLE_RETRIES})...", Colors.YELLOW)
                    chrome.send_command("Network.enable")
                    log_message("Network tracking diaktifkan.", Colors.GREEN)
                    break
                except TimeoutError:
                    log_message(f"Timeout mengaktifkan Network tracking. Mencoba lagi...", Colors.RED)
                    if i == MAX_NETWORK_ENABLE_RETRIES - 1:
                        raise
                time.sleep(2)

            log_message("[*] Sekarang memantau aktivitas jaringan. Tekan Ctrl+C untuk keluar.", Colors.CYAN)
            while True:
                time.sleep(1)

        except ConnectionError as e:
            log_message(f"Kesalahan koneksi: {e}", Colors.RED)
        except TimeoutError as e:
            log_message(f"Kesalahan timeout: {e}. Pastikan Chrome berjalan dan port debugging terbuka.", Colors.RED)
        except Exception as e:
            log_message(f"Terjadi kesalahan: {e}", Colors.RED)

    finally:
        chrome.close()
        log_message("Skrip selesai.", Colors.YELLOW)

if __name__ == "__main__":
    main()