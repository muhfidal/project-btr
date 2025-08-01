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
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')
import subprocess
from tensorflow.keras.models import load_model
from tensorflow.keras.losses import MeanSquaredError
import csv

# Import prediction pipeline
sys.path.append('advanced_prediction_models_20250705_225339')
from prediction_pipeline import GamePredictionPipeline

# Import auto sell util
try:
    from auto_sell import click_sell_button_on_beat_the_rug
except ImportError as e:
    log_message(f"[ERROR] Gagal import auto_sell: {e}", Colors.RED)
    def click_sell_button_on_beat_the_rug():
        log_message("[WARNING] Auto sell function not available. Pastikan file auto_sell.py ada dan berisi fungsi click_sell_button_on_beat_the_rug.", Colors.RED)
        return False

# Import auto play util
from auto_play import click_play_button_by_image, click_ok_if_session_popup, click_close_ad_by_image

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

# Define the target URL globally
TARGET_URL = "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D"

# Define the directory for saving game data
GAME_DATA_DIR = "game_data"
PREDICTION_RESULTS_DIR = "prediction_results"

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

class RealtimePredictionMonitor:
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
        self.game_start_time = None
        self.last_prediction_time = 0
        self.prediction_interval = 20  # Predict every 20 data points
        
        # Enhanced prediction system
        self.prediction_pipeline = None
        self.improved_prediction_system = None
        self.prediction_history = []
        self.alert_thresholds = {
            'rug_pull_risk': 0.7,  # 70% risk threshold
            'peak_accuracy': 0.95,  # 95% accuracy threshold
            'trend_change': 0.3     # 30% trend change threshold
        }
        
        # New: Stable prediction system
        self.stable_predictions = {
            'peak_prediction': None,
            'confidence_level': 0,
            'prediction_count': 0,
            'last_stable_prediction': None,
            'signal_confirmed': False
        }
        
        # New: Single sell signal system
        self.single_sell_signal = {
            'signal_given': False,
            'best_sell_point': None,
            'best_sell_value': 0,
            'best_sell_reason': "",
            'peak_prediction': None,
            'signal_data_point': 0
        }
        
        # New: Sell tracking system
        self.sell_tracking = {
            'sell_executed': False,
            'sell_price': None,
            'sell_data_point': None,
            'sell_timestamp': None,
            'sell_reason': "",
            'predicted_peak_at_sell': None,
            'actual_peak_after_sell': None,
            'accuracy_percentage': None,
            'profit_loss_percentage': None
        }
        
        # Initialize prediction pipeline
        self.initialize_prediction_system()
        
        # LSTM model
        self.lstm_model = None
        self.lstm_seq_len = 30
        self.load_lstm_model()
        
        # Create directories
        os.makedirs(GAME_DATA_DIR, exist_ok=True)
        os.makedirs(PREDICTION_RESULTS_DIR, exist_ok=True)

    def initialize_prediction_system(self):
        """Initialize prediction pipeline"""
        try:
            model_dir = "advanced_prediction_models_20250723_002411"
            self.prediction_pipeline = GamePredictionPipeline(model_dir)
            log_message("✅ Base prediction pipeline loaded successfully", Colors.GREEN)
            log_message(f"📁 Model directory: {model_dir}", Colors.CYAN)
            log_message(f"🔧 Available models: {list(self.prediction_pipeline.models.keys())}", Colors.CYAN)
            
            # Initialize improved prediction system
            try:
                from improved_prediction_system import ImprovedPredictionSystem
                self.improved_prediction_system = ImprovedPredictionSystem(model_dir)
                log_message("✅ Improved prediction system initialized", Colors.GREEN)
            except Exception as e:
                log_message(f"⚠️ Could not load improved prediction system: {e}", Colors.YELLOW)
                self.improved_prediction_system = None
                
        except Exception as e:
            log_message(f"❌ Failed to load prediction pipeline: {e}", Colors.RED)
            self.prediction_pipeline = None

    def load_lstm_model(self):
        try:
            if os.path.exists('lstm_peak_predictor.h5'):
                self.lstm_model = load_model('lstm_peak_predictor.h5', custom_objects={'mse': MeanSquaredError()})
                log_message("✅ LSTM peak predictor loaded!", Colors.GREEN)
            else:
                log_message("⚠️ LSTM model not found.", Colors.YELLOW)
        except Exception as e:
            log_message(f"❌ Failed to load LSTM model: {e}", Colors.RED)

    def predict_lstm_peak(self, game_values):
        if self.lstm_model is None or len(game_values) < self.lstm_seq_len:
            return None
        import numpy as np
        seq = np.array(game_values[-self.lstm_seq_len:]).reshape(1, self.lstm_seq_len, 1)
        pred = self.lstm_model.predict(seq, verbose=0)
        return float(pred[0][0])

    def predict_game_outcome(self, game_values, game_filename):
        """Predict game outcome using ENSEMBLE (LSTM + tabular)"""
        if self.prediction_pipeline is None or self.lstm_model is None:
            log_message("⚠️ Prediction pipeline atau LSTM tidak tersedia", Colors.YELLOW)
            return None
        try:
            # Tambahkan fitur volatility, drawdown, trend
            volatility = float(np.std(game_values))
            max_so_far = float(np.max(game_values))
            min_so_far = float(np.min(game_values))
            drawdown = float((max_so_far - game_values[-1]) / max_so_far) if max_so_far > 0 else 0
            trend = float(np.polyfit(np.arange(len(game_values)), game_values, 1)[0]) if len(game_values) > 1 else 0

            # Tabular prediction
            tabular_peak = self.prediction_pipeline.predict_peak_value(game_values)
            # LSTM prediction
            lstm_peak = self.predict_lstm_peak(game_values)
            if lstm_peak is not None:
                log_message(f"   🤖 Prediksi LSTM puncak: {lstm_peak:.6f}", Colors.BLUE)
            else:
                log_message("❌ LSTM tidak bisa prediksi (data kurang)", Colors.RED)
                return None
            log_message(f"   📊 Prediksi tabular puncak: {tabular_peak:.6f}", Colors.CYAN)
            # Ensemble
            ensemble_peak = (tabular_peak + lstm_peak) / 2
            log_message(f"   🧠 Prediksi ENSEMBLE puncak: {ensemble_peak:.6f}", Colors.MAGENTA)
            predicted_peak = ensemble_peak

            # Calculate actual values
            actual_max = np.max(game_values)
            current_value = game_values[-1]
            prediction_accuracy = abs(actual_max - predicted_peak) / actual_max * 100
            # Dummy rug_risk dan confidence (bisa pakai pipeline jika ingin)
            rug_risk = 0.0
            confidence = 1.0
            risk_level = "-"
            # Create prediction result
            prediction_result = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'filename': game_filename,
                'data_points': len(game_values),
                'current_value': current_value,
                'actual_max': actual_max,
                'predicted_peak': predicted_peak,
                'lstm_peak': lstm_peak,
                'tabular_peak': tabular_peak,
                'ensemble_peak': ensemble_peak,
                'rug_risk': rug_risk,
                'risk_level': risk_level,
                'prediction_accuracy': prediction_accuracy,
                'confidence': confidence,
                'volatility': volatility,
                'drawdown': drawdown,
                'trend': trend,
                'alerts': []
            }
            
            # Generate alerts
            if rug_risk > self.alert_thresholds['rug_pull_risk']:
                prediction_result['alerts'].append(f"🚨 RISIKO RUG PULL TINGGI: {rug_risk:.1%}")
            
            if prediction_accuracy > (1 - self.alert_thresholds['peak_accuracy']) * 100:
                prediction_result['alerts'].append(f"🎯 PREDIKSI SANGAT BAIK: {prediction_accuracy:.1f}% akurasi")
            
            # Calculate trend change
            if len(game_values) > 10:
                recent_trend = np.polyfit(np.arange(10), game_values[-10:], 1)[0]
                overall_trend = np.polyfit(np.arange(len(game_values)), game_values, 1)[0]
                trend_change = abs(recent_trend - overall_trend) / abs(overall_trend) if overall_trend != 0 else 0
                
                if trend_change > self.alert_thresholds['trend_change']:
                    prediction_result['alerts'].append(f"📈 PERUBAHAN TREND TERDETEKSI: {trend_change:.1%}")
            
            # Log prediction results
            log_message(f"\n🎯 HASIL PREDIKSI untuk {game_filename}:", Colors.MAGENTA)
            log_message(f"   📊 Jumlah data: {len(game_values)}", Colors.CYAN)
            log_message(f"   📈 Nilai saat ini: {current_value:.6f}", Colors.CYAN)
            log_message(f"   �� Prediksi puncak: {predicted_peak:.6f}", Colors.GREEN)
            log_message(f"   📊 Puncak aktual: {actual_max:.6f}", Colors.CYAN)
            log_message(f"   ⚠️  Risiko rug pull: {rug_risk:.1%}", Colors.YELLOW)
            log_message(f"   🚨 Level risiko: {risk_level}", Colors.RED if rug_risk > 0.7 else Colors.YELLOW)
            log_message(f"   📈 Akurasi prediksi: {prediction_accuracy:.2f}%", Colors.GREEN)
            log_message(f"   🎯 Kepercayaan prediksi: {confidence:.1%}", Colors.CYAN)
            
            # Tampilkan informasi sell jika sudah dilakukan
            if self.sell_tracking['sell_executed']:
                log_message(f"\n💰 INFORMASI SELL YANG DILAKUKAN:", Colors.MAGENTA)
                log_message(f"   🎯 Harga sell: {self.sell_tracking['sell_price']:.6f}", Colors.GREEN)
                log_message(f"   📊 Data point sell: {self.sell_tracking['sell_data_point']}", Colors.CYAN)
                log_message(f"   ⏰ Waktu sell: {self.sell_tracking['sell_timestamp']}", Colors.CYAN)
                log_message(f"   📝 Alasan sell: {self.sell_tracking['sell_reason']}", Colors.YELLOW)
                log_message(f"   🎯 Prediksi puncak saat sell: {self.sell_tracking['predicted_peak_at_sell']:.6f}", Colors.GREEN)
                
                # Hitung akurasi dan profit/loss
                if self.sell_tracking['predicted_peak_at_sell']:
                    sell_accuracy = abs(actual_max - self.sell_tracking['predicted_peak_at_sell']) / actual_max * 100
                    profit_loss = ((self.sell_tracking['sell_price'] - game_values[0]) / game_values[0]) * 100
                    
                    log_message(f"   📈 Akurasi prediksi saat sell: {sell_accuracy:.2f}%", Colors.GREEN)
                    log_message(f"   💰 Profit/Loss: {profit_loss:+.2f}%", Colors.GREEN if profit_loss > 0 else Colors.RED)
                    
                    # Evaluasi timing sell
                    if self.sell_tracking['sell_price'] >= actual_max * 0.95:
                        log_message(f"   🏆 TIMING SELL SANGAT BAIK! (95%+ dari puncak)", Colors.GREEN)
                    else:
                        if self.sell_tracking['sell_price'] >= actual_max * 0.90:
                            log_message(f"   ✅ TIMING SELL BAIK! (90%+ dari puncak)", Colors.GREEN)
                        elif self.sell_tracking['sell_price'] >= actual_max * 0.80:
                            log_message(f"   �� TIMING SELL CUKUP! (80%+ dari puncak)", Colors.YELLOW)
                        else:
                            log_message(f"   🔴 TIMING SELL KURANG OPTIMAL! (<80% dari puncak)", Colors.RED)
                        # === LOGGING KASUS GAGAL (threshold <95%) ===
                        try:
                            failed_path = os.path.join(PREDICTION_RESULTS_DIR, "failed_sell_cases.csv")
                            import csv
                            file_exists = os.path.exists(failed_path)
                            with open(failed_path, 'a', newline='') as f:
                                writer = csv.writer(f)
                                if not file_exists:
                                    writer.writerow(["filename", "data_point_sell", "harga_sell", "puncak_aktual", "waktu", "alasan"])
                                writer.writerow([
                                    game_filename,
                                    self.sell_tracking['sell_data_point'],
                                    self.sell_tracking['sell_price'],
                                    actual_max,
                                    self.sell_tracking['sell_timestamp'],
                                    f"Timing sell kurang dari 95% puncak: {self.sell_tracking['sell_reason']}"
                                ])
                            log_message(f"[LOG] Kasus sell kurang optimal (<95%) dicatat ke failed_sell_cases.csv", Colors.YELLOW)
                            # === TRIGGER RETRAIN OTOMATIS ===
                            with open(failed_path, 'r') as f:
                                gagal_count = sum(1 for _ in f) - 1  # minus header
                            if gagal_count > 0 and gagal_count % 5 == 0:
                                log_message("[RETRAIN] 5 kasus gagal tercatat, trigger retrain LSTM...", Colors.YELLOW)
                                subprocess.Popen(['python', 'retrain_lstm_on_failed.py'])
                        except Exception as e:
                            log_message(f"[ERROR] Gagal log kasus sell kurang optimal: {e}", Colors.RED)
            else:
                log_message(f"\n⚠️ TIDAK ADA SELL YANG DILAKUKAN DALAM GAME INI", Colors.YELLOW)
            
            # Show alerts
            if prediction_result['alerts']:
                log_message(f"   🔔 PERINGATAN:", Colors.RED)
                for alert in prediction_result['alerts']:
                    log_message(f"      {alert}", Colors.RED)
            
            # Save prediction result
            self.save_prediction_result(prediction_result)

            # === AUTO CLOSE POPUP ===
            click_close_ad_by_image('img/close_ad.png')
            click_close_ad_by_image('img/close_super_round.png')
            click_ok_if_session_popup('img/session_popup.png')
            # === END AUTO CLOSE POPUP ===

            return prediction_result
            
        except Exception as e:
            log_message(f"❌ Error in prediction: {e}", Colors.RED)
            return None

    def save_prediction_result(self, prediction_result):
        """Save prediction result to file and log failed predictions if not optimal"""
        try:
            # Save to CSV
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            csv_filename = f"prediction_{timestamp}.csv"
            csv_path = os.path.join(PREDICTION_RESULTS_DIR, csv_filename)
            
            # Convert to DataFrame and save
            df = pd.DataFrame([prediction_result])
            df.to_csv(csv_path, index=False)
            
            # Append to history
            self.prediction_history.append(prediction_result)
            
            # Save complete history
            history_path = os.path.join(PREDICTION_RESULTS_DIR, "prediction_history.csv")
            history_df = pd.DataFrame(self.prediction_history)
            history_df.to_csv(history_path, index=False)
            
            log_message(f"💾 Prediksi disimpan ke {csv_filename}", Colors.GREEN)
            
            # === Tambahkan counter prediksi dan retrain otomatis ===
            counter_path = os.path.join(PREDICTION_RESULTS_DIR, "prediction_counter.txt")
            try:
                if os.path.exists(counter_path):
                    with open(counter_path, 'r') as f:
                        count = int(f.read().strip())
                else:
                    count = 0
                count += 1
                with open(counter_path, 'w') as f:
                    f.write(str(count))
                if count % 10 == 0:
                    log_message("🔄 10 game tercapai, melakukan retraining model otomatis...", Colors.YELLOW)
                    subprocess.Popen(['python', 'retrain_model.py'])
            except Exception as e:
                log_message(f"❌ Error update counter/retrain: {e}", Colors.RED)
            # === END ===

            # === Logging kegagalan prediksi ===
            failed = False
            fail_reason = ""
            # Gagal juara 1: prediksi puncak jauh dari aktual (misal >10%)
            if 'actual_max' in prediction_result and 'predicted_peak' in prediction_result:
                pred = prediction_result['predicted_peak']
                actual = prediction_result['actual_max']
                if abs(pred - actual) / actual > 0.10:
                    failed = True
                    fail_reason = f"Prediksi puncak meleset >10% (pred: {pred:.4f}, actual: {actual:.4f})"
            # Rug pull sebelum sell
            if 'risk_level' in prediction_result and prediction_result['risk_level'] == '🔴 HIGH RISK' and not self.sell_tracking['sell_executed']:
                failed = True
                fail_reason = "Rug pull sebelum sell"
            if failed:
                fail_log = prediction_result.copy()
                fail_log['fail_reason'] = fail_reason
                fail_path = os.path.join(PREDICTION_RESULTS_DIR, "failed_predictions.csv")
                if os.path.exists(fail_path):
                    fail_df = pd.read_csv(fail_path)
                    fail_df = pd.concat([fail_df, pd.DataFrame([fail_log])], ignore_index=True)
                else:
                    fail_df = pd.DataFrame([fail_log])
                fail_df.to_csv(fail_path, index=False)
                log_message(f"❌ Prediksi gagal dicatat: {fail_reason}", Colors.RED)
        except Exception as e:
            log_message(f"❌ Error menyimpan prediksi: {e}", Colors.RED)

    def _get_next_command_id(self):
        with self._lock:
            self._command_id_counter += 1
            return self._command_id_counter

    def connect(self):
        log_message("Mencoba membuat tab baru untuk koneksi CDP...", Colors.CYAN)
        try:
            new_tab_response = requests.put(f"{self.debugger_url}/json/new").json()
            page_target = new_tab_response
            log_message(f"Tab baru berhasil dibuat: {page_target.get('url', 'URL tidak tersedia')}", Colors.GREEN)
        except Exception as e:
            raise ConnectionError(f"Gagal membuat tab baru: {e}. Pastikan Chrome berjalan dengan --remote-debugging-port=9222 dan tidak ada masalah firewall/izin.")

        self.target_id = page_target['id']
        ws_url = page_target['webSocketDebuggerUrl']

        if not ws_url:
            raise Exception(f"Tidak dapat menemukan webSocketDebuggerUrl untuk target baru {page_target.get('url', 'unknown')}. Ini mungkin bukan target yang bisa dikendalikan.")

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
    
    def _listen_for_events(self):
        while True:
            try:
                message = self.ws.recv()
                
                # Handle empty or invalid messages
                if not message or message.strip() == "":
                    continue
                
                try:
                    data = json.loads(message)
                except json.JSONDecodeError as e:
                    log_message(f"⚠️ Invalid JSON message: {e}", Colors.YELLOW)
                    continue

                if "id" in data:
                    command_id = data["id"]
                    with self._lock:
                        if command_id in self._response_events:
                            self._response_data[command_id] = data
                            self._response_events[command_id].set()
                elif "method" in data:
                    if data["method"] == "Page.loadEventFired":
                        log_message("📄 Page load event fired", Colors.CYAN)
                    
                    if data["method"] == "Page.frameStoppedLoading":
                        log_message("✅ Frame stopped loading", Colors.GREEN)
                        self._frame_stopped_loading_event.set()

                    if data["method"].startswith("Network."):
                        payload_data_str = None
                        if data["method"] == "Network.webSocketFrameReceived" and "response" in data["params"]:
                            payload_data_str = data["params"]["response"].get("payloadData")
                        elif data["method"] == "Network.webSocketFrameSent" and "payloadData" in data["params"]:
                            payload_data_str = data["params"].get("payloadData")

                        if payload_data_str:
                            try:
                                decoded_bytes = base64.b64decode(payload_data_str)
                                if decoded_bytes and decoded_bytes[0] == 0x32:
                                    hex_payload = decoded_bytes.hex()
                                    analysis_result = parse_game_data(hex_payload)
                                    
                                    if "error" in analysis_result:
                                        # Game end signal detected
                                        if self.current_game_data:
                                            log_message("🎮 Game selesai! Melakukan prediksi...", Colors.MAGENTA)
                                            timestamp = int(time.time())
                                            filename = f"game_data_{timestamp}.parquet"
                                            
                                            # Save game data
                                            self.save_game_data(filename)
                                            
                                            # Extract values for prediction
                                            game_values = [d['Nilai Grafik'] for d in self.current_game_data]
                                            
                                            # Make prediction
                                            prediction_result = self.predict_game_outcome(game_values, filename)
                                            
                                            if prediction_result:
                                                log_message("✅ Prediksi selesai!", Colors.GREEN)
                                            else:
                                                log_message("❌ Prediksi gagal", Colors.RED)
                                            
                                            self.current_game_data = []
                                        
                                        log_message(f"  Error Analisis: {analysis_result['error']}", Colors.YELLOW)
                                    else:
                                        # New game start or data point
                                        if analysis_result['counter_or_id'] == 1 and self.current_game_data:
                                            log_message("🎮 Game baru dimulai! Menyimpan game sebelumnya.", Colors.CYAN)
                                            timestamp = int(time.time())
                                            filename = f"game_data_{timestamp}.parquet"
                                            self.save_game_data(filename)
                                            self.current_game_data = []
                                            self.game_start_time = None  # Reset game start time
                                            # Reset stable prediction for new game
                                            self.stable_predictions = {
                                                'peak_prediction': None,
                                                'confidence_level': 0,
                                                'prediction_count': 0,
                                                'last_stable_prediction': None,
                                                'signal_confirmed': False
                                            }
                                            # Reset single sell signal for new game
                                            self.single_sell_signal = {
                                                'signal_given': False,
                                                'best_sell_point': None,
                                                'best_sell_value': 0,
                                                'best_sell_reason': "",
                                                'peak_prediction': None,
                                                'signal_data_point': 0
                                            }
                                            # Reset sell tracking for new game
                                            self.sell_tracking = {
                                                'sell_executed': False,
                                                'sell_price': None,
                                                'sell_data_point': None,
                                                'sell_timestamp': None,
                                                'sell_reason': "",
                                                'predicted_peak_at_sell': None,
                                                'actual_peak_after_sell': None,
                                                'accuracy_percentage': None,
                                                'profit_loss_percentage': None
                                            }
                                        elif analysis_result['counter_or_id'] == 1:
                                            log_message("🎮 Game baru dimulai!", Colors.CYAN)
                                            self.game_start_time = None  # Reset game start time
                                            # Reset stable prediction for new game
                                            self.stable_predictions = {
                                                'peak_prediction': None,
                                                'confidence_level': 0,
                                                'prediction_count': 0,
                                                'last_stable_prediction': None,
                                                'signal_confirmed': False
                                            }
                                            # Reset single sell signal for new game
                                            self.single_sell_signal = {
                                                'signal_given': False,
                                                'best_sell_point': None,
                                                'best_sell_value': 0,
                                                'best_sell_reason': "",
                                                'peak_prediction': None,
                                                'signal_data_point': 0
                                            }
                                        
                                        self.current_game_data.append({
                                            "ID/Counter": analysis_result['counter_or_id'],
                                            "Nilai Grafik": analysis_result['graph_value']
                                        })
                                        
                                        # Show progress for every 10th data point
                                        if analysis_result['counter_or_id'] % 10 == 0:
                                            log_message(f"  📊 Data point {analysis_result['counter_or_id']}: {analysis_result['graph_value']:.6f}", Colors.CYAN)
                                        
                                        # Real-time prediction every 20 data points
                                        if analysis_result['counter_or_id'] % self.prediction_interval == 0 and analysis_result['counter_or_id'] > 0:
                                            game_values = [d['Nilai Grafik'] for d in self.current_game_data]
                                            if len(game_values) >= 20:  # Minimum data points for prediction
                                                # Check for single sell signal first
                                                signal_result = self.check_single_sell_signal(game_values, analysis_result['counter_or_id'])
                                                if not signal_result:
                                                    # If no signal given, show detailed monitoring
                                                    log_message(f"\n📊 Monitoring game progress (Data point {analysis_result['counter_or_id']}):", Colors.CYAN)
                                                    current_value = game_values[-1]
                                                    max_so_far = max(game_values)
                                                    
                                                    # Calculate current metrics
                                                    if self.prediction_pipeline:
                                                        # Use improved prediction system if available
                                                        if self.improved_prediction_system:
                                                            predicted_peak = self.improved_prediction_system.predict_peak_ensemble(game_values)
                                                            rug_risk = self.improved_prediction_system.predict_rug_pull_risk(game_values)
                                                        else:
                                                            predicted_peak = self.prediction_pipeline.predict_peak_value(game_values)
                                                            rug_risk = self.prediction_pipeline.predict_rug_pull_risk(game_values)
                                                        peak_percentage = (current_value / predicted_peak) * 100 if predicted_peak > 0 else 0
                                                        
                                                        if len(game_values) >= 10:
                                                            recent_trend = (game_values[-1] - game_values[-10]) / game_values[-10] * 100
                                                        else:
                                                            recent_trend = 0
                                                        
                                                        log_message(f"   📊 Current value: {current_value:.6f}", Colors.CYAN)
                                                        log_message(f"   📈 Max so far: {max_so_far:.6f}", Colors.CYAN)
                                                        log_message(f"   🎯 Predicted peak: {predicted_peak:.6f}", Colors.GREEN)
                                                        log_message(f"   📊 Peak percentage: {peak_percentage:.1f}%", Colors.CYAN)
                                                        log_message(f"   ⚠️  Rug pull risk: {rug_risk:.1%}", Colors.YELLOW)
                                                        log_message(f"   📈 Recent trend: {recent_trend:.1f}%", Colors.CYAN)
                                                        
                                                        # Show detailed monitoring information with improved thresholds
                                                        log_message(f"   📊 Signal Analysis:", Colors.CYAN)
                                                        log_message(f"      📈 Data points: {len(game_values)}/20 required", Colors.CYAN)
                                                        log_message(f"      🎯 Peak percentage: {peak_percentage:.1f}% (need 70%+)", Colors.CYAN)
                                                        log_message(f"      ⚠️  Rug pull risk: {rug_risk:.1%} (need 50%+)", Colors.CYAN)
                                                        log_message(f"      📈 Recent trend: {recent_trend:.1f}% (need <25% uptrend)", Colors.CYAN)
                                                        
                                                        # Calculate potential profit
                                                        potential_profit = ((predicted_peak - current_value) / current_value) * 100
                                                        log_message(f"      💰 Potential profit: +{potential_profit:.1f}%", Colors.GREEN)
                                                        
                                                        # Show specific waiting reason with improved conditions
                                                        if len(game_values) < 20:
                                                            log_message(f"   💡 Waiting: Need 20+ data points for confidence", Colors.YELLOW)
                                                        elif peak_percentage < 60:
                                                            log_message(f"   💡 Waiting: Price below 60% of predicted peak", Colors.YELLOW)
                                                        elif peak_percentage < 70 and len(game_values) < 100:
                                                            log_message(f"   💡 Waiting: Need more data points for 70%+ confidence", Colors.YELLOW)
                                                        elif peak_percentage < 75 and len(game_values) < 200:
                                                            log_message(f"   💡 Waiting: Need more data points for 75%+ confidence", Colors.YELLOW)
                                                        elif rug_risk < 0.5 and peak_percentage < 80:
                                                            log_message(f"   💡 Waiting: Low risk, waiting for higher profit", Colors.YELLOW)
                                                        elif recent_trend > 25:
                                                            log_message(f"   💡 Waiting: Very strong uptrend, wait for reversal", Colors.YELLOW)
                                                        elif potential_profit < 5:
                                                            log_message(f"   💡 Waiting: Need 5%+ profit potential", Colors.YELLOW)
                                                        else:
                                                            log_message(f"   💡 Waiting: Monitoring for optimal sell conditions", Colors.YELLOW)
                                                    else:
                                                        log_message(f"   📊 Current value: {current_value:.6f}", Colors.CYAN)
                                                        log_message(f"   📈 Max so far: {max_so_far:.6f}", Colors.CYAN)
                                                        log_message(f"   💡 Waiting for optimal sell signal...", Colors.YELLOW)
                                            elif len(game_values) >= 10:  # Fallback to real-time prediction
                                                log_message(f"\n🎯 Melakukan prediksi real-time pada data point {analysis_result['counter_or_id']}...", Colors.MAGENTA)
                                                self.predict_game_realtime(game_values, "current_game")
                                        
                                        # Set game start time if this is the first data point
                                        if analysis_result['counter_or_id'] == 1 and not self.game_start_time:
                                            self.game_start_time = time.time()
                                            # Reset stable prediction for new game
                                            self.stable_predictions = {
                                                'peak_prediction': None,
                                                'confidence_level': 0,
                                                'prediction_count': 0,
                                                'last_stable_prediction': None,
                                                'signal_confirmed': False
                                            }
                                            # Reset single sell signal for new game
                                            self.single_sell_signal = {
                                                'signal_given': False,
                                                'best_sell_point': None,
                                                'best_sell_value': 0,
                                                'best_sell_reason': "",
                                                'peak_prediction': None,
                                                'signal_data_point': 0
                                            }
                                            log_message(f"🎮 Game dimulai pada {datetime.now().strftime('%H:%M:%S')}", Colors.GREEN)
                                            log_message(f"🔄 Single sell signal system reset", Colors.CYAN)
                                        
                            except Exception as e:
                                log_message(f"⚠️ Error processing WebSocket data: {e}", Colors.YELLOW)
                                continue

            except websocket.WebSocketConnectionClosedException:
                log_message("🔌 WebSocket connection closed", Colors.RED)
                break
            except Exception as e:
                log_message(f"❌ Error in listener thread: {e}", Colors.RED)
                time.sleep(1)  # Wait before retrying
                continue

    def start_network_events_listener(self):
        self.network_events_listener_thread = threading.Thread(target=self._listen_for_events)
        self.network_events_listener_thread.daemon = True
        self.network_events_listener_thread.start()

    def navigate_to_url(self, url):
        try:
            log_message("🌐 Mencoba navigasi ke target URL...", Colors.CYAN)
            self.send_command("Page.navigate", {"url": url})
            log_message(f"📡 Navigasi dimulai ke: {url[:50]}...", Colors.CYAN)
            
            # Wait for frame to stop loading with longer timeout
            log_message("⏳ Menunggu halaman selesai loading...", Colors.YELLOW)
            if not self._frame_stopped_loading_event.wait(timeout=60):  # Increased timeout to 60 seconds
                log_message("⚠️ Timeout waiting for page to load, but continuing...", Colors.YELLOW)
                # Don't return False, continue anyway
                return True
            
            log_message("✅ Halaman berhasil dimuat", Colors.GREEN)
            return True
        except Exception as e:
            log_message(f"❌ Error saat navigasi: {e}", Colors.RED)
            log_message("🔄 Mencoba melanjutkan monitoring...", Colors.YELLOW)
            return True  # Continue anyway

    def save_game_data(self, filename="game_data.parquet"):
        """Save current game data to parquet file"""
        try:
            if not self.current_game_data:
                log_message("Tidak ada data game untuk disimpan.", Colors.YELLOW)
                return

            valid_game_data = []
            for item in self.current_game_data:
                if isinstance(item, dict) and "ID/Counter" in item and "Nilai Grafik" in item:
                    valid_game_data.append(item)

            if not valid_game_data:
                log_message("Tidak ada data game yang valid untuk disimpan.", Colors.YELLOW)
                return

            df = pd.DataFrame(valid_game_data)
            full_path = os.path.join(GAME_DATA_DIR, filename)
            df.to_parquet(full_path, index=False)
            log_message(f"💾 Data game disimpan ke: {full_path} ({len(valid_game_data)} titik data)", Colors.GREEN)
            
        except Exception as e:
            log_message(f"❌ Gagal menyimpan data game: {e}", Colors.RED)

    def close(self):
        if self.ws:
            self.ws.close()
            log_message("Koneksi ditutup", Colors.YELLOW)

    def predict_game_realtime(self, game_values, current_filename):
        """Make real-time prediction while game is running, with extra features"""
        try:
            if len(game_values) < 10:  # Need minimum data points
                return None
            if self.prediction_pipeline is None:
                log_message("⚠️ Prediction pipeline not available", Colors.YELLOW)
                return None
            # Tambahkan fitur volatility, drawdown, trend
            volatility = float(np.std(game_values))
            max_so_far = float(np.max(game_values))
            min_so_far = float(np.min(game_values))
            drawdown = float((max_so_far - game_values[-1]) / max_so_far) if max_so_far > 0 else 0
            trend = float(np.polyfit(np.arange(len(game_values)), game_values, 1)[0]) if len(game_values) > 1 else 0
            # Make predictions using improved system if available
            if self.improved_prediction_system:
                peak_prediction = self.improved_prediction_system.predict_peak_ensemble(game_values)
                rug_risk = self.improved_prediction_system.predict_rug_pull_risk(game_values)
            else:
                peak_prediction = self.prediction_pipeline.predict_peak_value(game_values)
                rug_risk = self.prediction_pipeline.predict_rug_pull_risk(game_values)
            
            # Calculate current statistics
            current_value = game_values[-1]
            max_so_far = max(game_values)
            min_so_far = min(game_values)
            volatility = np.std(game_values[-20:]) if len(game_values) >= 20 else np.std(game_values)
            
            # Calculate trend
            if len(game_values) >= 10:
                recent_trend = (game_values[-1] - game_values[-10]) / game_values[-10] * 100
            else:
                recent_trend = 0
            
            # Calculate next value prediction (simple extrapolation)
            if len(game_values) >= 5:
                recent_trend_slope = np.polyfit(np.arange(5), game_values[-5:], 1)[0]
                next_value_pred = current_value + recent_trend_slope
            else:
                next_value_pred = current_value
            
            # Generate alerts
            alerts = []
            if rug_risk > 0.8:
                alerts.append(f"🚨 HIGH RUG PULL RISK: {rug_risk:.1%}")
            elif rug_risk > 0.6:
                alerts.append(f"⚠️ MEDIUM RUG PULL RISK: {rug_risk:.1%}")
            
            if abs(recent_trend) > 50:
                alerts.append(f"📈 TREND CHANGE: {recent_trend:.1f}%")
            
            if volatility > 5:
                alerts.append(f"📊 HIGH VOLATILITY: {volatility:.2f}")
            
            # Display real-time prediction
            log_message(f"\n🎯 REALTIME PREDICTION (Data point {len(game_values)}):", Colors.MAGENTA)
            log_message(f"   📊 Current value: {current_value:.6f}", Colors.CYAN)
            log_message(f"   📈 Max so far: {max_so_far:.6f}", Colors.CYAN)
            log_message(f"   📉 Min so far: {min_so_far:.6f}", Colors.CYAN)
            
            if next_value_pred:
                log_message(f"   🔮 Next value prediction: {next_value_pred:.6f}", Colors.GREEN)
                if next_value_pred > current_value:
                    log_message(f"   📈 Expected direction: ↗️ UP (+{((next_value_pred-current_value)/current_value*100):.2f}%)", Colors.GREEN)
                else:
                    log_message(f"   📉 Expected direction: ↘️ DOWN ({((next_value_pred-current_value)/current_value*100):.2f}%)", Colors.RED)
            
            log_message(f"   🎯 Predicted peak: {peak_prediction:.6f}", Colors.GREEN)
            log_message(f"   ⚠️  Rug pull risk: {rug_risk:.1%}", Colors.YELLOW)
            log_message(f"   📊 Volatility: {volatility:.4f}", Colors.CYAN)
            log_message(f"   📈 Recent trend: {recent_trend:.1f}%", Colors.CYAN)
            
            if alerts:
                log_message(f"   🔔 ALERTS:", Colors.RED)
                for alert in alerts:
                    log_message(f"      {alert}", Colors.RED)
            
            # Save real-time prediction
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            prediction_data = {
                'timestamp': timestamp,
                'data_points': len(game_values),
                'current_value': current_value,
                'max_so_far': max_so_far,
                'min_so_far': min_so_far,
                'next_value_prediction': next_value_pred,
                'predicted_peak': peak_prediction,
                'rug_pull_risk': rug_risk,
                'volatility': volatility,
                'drawdown': drawdown,
                'trend': trend,
                'recent_trend': recent_trend,
                'alerts': '; '.join(alerts) if alerts else 'None'
            }
            
            # Save to CSV
            csv_file = os.path.join(PREDICTION_RESULTS_DIR, f"realtime_prediction_{timestamp}.csv")
            df = pd.DataFrame([prediction_data])
            df.to_csv(csv_file, index=False)
            log_message(f"   💾 Real-time prediction saved to {csv_file}", Colors.CYAN)
            
            return prediction_data
            
        except Exception as e:
            log_message(f"❌ Error in real-time prediction: {e}", Colors.RED)
            return None

    def _extract_realtime_features(self, game_values):
        """Extract features for real-time prediction (simplified version)"""
        try:
            if len(game_values) < 10:
                return None
                
            # Basic features for real-time prediction
            features = []
            
            # Current value and recent values
            current_value = game_values[-1]
            features.append(current_value)
            
            # Recent trend (last 5 points)
            if len(game_values) >= 5:
                recent_trend = (game_values[-1] - game_values[-5]) / game_values[-5]
                features.append(recent_trend)
            else:
                features.append(0)
            
            # Volatility (standard deviation of recent values)
            recent_values = game_values[-10:] if len(game_values) >= 10 else game_values
            volatility = np.std(recent_values)
            features.append(volatility)
            
            # Max and min so far
            max_so_far = max(game_values)
            min_so_far = min(game_values)
            features.append(max_so_far)
            features.append(min_so_far)
            
            # Position relative to range
            if max_so_far != min_so_far:
                position = (current_value - min_so_far) / (max_so_far - min_so_far)
                features.append(position)
            else:
                features.append(0.5)
            
            # Moving averages
            if len(game_values) >= 5:
                ma5 = np.mean(game_values[-5:])
                features.append(ma5)
            else:
                features.append(current_value)
                
            if len(game_values) >= 10:
                ma10 = np.mean(game_values[-10:])
                features.append(ma10)
            else:
                features.append(current_value)
            
            # Rate of change
            if len(game_values) >= 2:
                roc = (game_values[-1] - game_values[-2]) / game_values[-2]
                features.append(roc)
            else:
                features.append(0)
            
            # Pad with zeros if needed (ensure consistent feature count)
            while len(features) < 10:
                features.append(0)
            
            return features[:10]  # Return exactly 10 features
            
        except Exception as e:
            log_message(f"❌ Error extracting real-time features: {e}", Colors.RED)
            return [0] * 10  # Return default features

    def predict_game_stable(self, game_values, current_filename):
        """Make stable prediction with signal confirmation"""
        try:
            if len(game_values) < 20:  # Need more data for stable prediction
                return None
                
            if self.prediction_pipeline is None:
                log_message("⚠️ Prediction pipeline not available", Colors.YELLOW)
                return None
            
            # Make current prediction
            current_peak_prediction = self.prediction_pipeline.predict_peak_value(game_values)
            current_rug_risk = self.prediction_pipeline.predict_rug_pull_risk(game_values)
            
            # Calculate current statistics
            current_value = game_values[-1]
            max_so_far = max(game_values)
            min_so_far = min(game_values)
            
            # Update stable prediction system
            if self.stable_predictions['peak_prediction'] is None:
                # First prediction
                self.stable_predictions['peak_prediction'] = current_peak_prediction
                self.stable_predictions['confidence_level'] = 0.3
                self.stable_predictions['prediction_count'] = 1
                self.stable_predictions['last_stable_prediction'] = current_peak_prediction
            else:
                # Check if prediction is stable
                last_prediction = self.stable_predictions['peak_prediction']
                prediction_diff = abs(current_peak_prediction - last_prediction) / last_prediction
                
                if prediction_diff < 0.05:  # Less than 5% change
                    # Prediction is stable, increase confidence
                    self.stable_predictions['confidence_level'] = min(1.0, self.stable_predictions['confidence_level'] + 0.1)
                    self.stable_predictions['prediction_count'] += 1
                    
                    # Update stable prediction (weighted average)
                    weight = 0.7
                    self.stable_predictions['peak_prediction'] = (
                        weight * self.stable_predictions['peak_prediction'] + 
                        (1 - weight) * current_peak_prediction
                    )
                else:
                    # Prediction changed significantly, reset confidence
                    self.stable_predictions['confidence_level'] = max(0.1, self.stable_predictions['confidence_level'] - 0.2)
                    self.stable_predictions['prediction_count'] = 1
                    self.stable_predictions['peak_prediction'] = current_peak_prediction
            
            # Check if signal is confirmed (high confidence)
            signal_confirmed = self.stable_predictions['confidence_level'] > 0.7
            
            # Calculate trend and volatility
            if len(game_values) >= 10:
                recent_trend = (game_values[-1] - game_values[-10]) / game_values[-10] * 100
            else:
                recent_trend = 0
            
            volatility = np.std(game_values[-20:]) if len(game_values) >= 20 else np.std(game_values)
            
            # Generate alerts based on stable prediction
            alerts = []
            if current_rug_risk > 0.8:
                alerts.append(f"🚨 HIGH RUG PULL RISK: {current_rug_risk:.1%}")
            elif current_rug_risk > 0.6:
                alerts.append(f"⚠️ MEDIUM RUG PULL RISK: {current_rug_risk:.1%}")
            
            if signal_confirmed:
                alerts.append(f"✅ SIGNAL CONFIRMED: Confidence {self.stable_predictions['confidence_level']:.1%}")
            
            if abs(recent_trend) > 50:
                alerts.append(f"📈 TREND CHANGE: {recent_trend:.1f}%")
            
            # Display stable prediction
            log_message(f"\n🎯 STABLE PREDICTION (Data point {len(game_values)}):", Colors.MAGENTA)
            log_message(f"   📊 Current value: {current_value:.6f}", Colors.CYAN)
            log_message(f"   📈 Max so far: {max_so_far:.6f}", Colors.CYAN)
            log_message(f"   📉 Min so far: {min_so_far:.6f}", Colors.CYAN)
            
            # Show stable vs current prediction
            log_message(f"   🎯 Stable peak prediction: {self.stable_predictions['peak_prediction']:.6f}", Colors.GREEN)
            log_message(f"   🔄 Current prediction: {current_peak_prediction:.6f}", Colors.YELLOW)
            log_message(f"   📊 Confidence level: {self.stable_predictions['confidence_level']:.1%}", Colors.CYAN)
            log_message(f"   🔢 Prediction count: {self.stable_predictions['prediction_count']}", Colors.CYAN)
            
            if signal_confirmed:
                log_message(f"   ✅ SIGNAL CONFIRMED - Use this prediction!", Colors.GREEN)
            else:
                log_message(f"   ⏳ Waiting for signal confirmation...", Colors.YELLOW)
            
            log_message(f"   ⚠️  Rug pull risk: {current_rug_risk:.1%}", Colors.YELLOW)
            log_message(f"   📊 Volatility: {volatility:.4f}", Colors.CYAN)
            log_message(f"   📈 Recent trend: {recent_trend:.1f}%", Colors.CYAN)
            
            # Trading recommendation
            if signal_confirmed:
                if current_value < self.stable_predictions['peak_prediction'] * 0.8:
                    log_message(f"   💡 RECOMMENDATION: 🟢 BUY - Price below 80% of predicted peak", Colors.GREEN)
                elif current_value > self.stable_predictions['peak_prediction'] * 0.95:
                    log_message(f"   💡 RECOMMENDATION: 🔴 SELL - Price near predicted peak", Colors.RED)
                else:
                    log_message(f"   💡 RECOMMENDATION: 🟡 HOLD - Price in safe range", Colors.YELLOW)
            else:
                log_message(f"   💡 RECOMMENDATION: ⏸️ WAIT - Signal not confirmed yet", Colors.YELLOW)
            
            if alerts:
                log_message(f"   🔔 ALERTS:", Colors.RED)
                for alert in alerts:
                    log_message(f"      {alert}", Colors.RED)
            
            # Save stable prediction
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            prediction_data = {
                'timestamp': timestamp,
                'data_points': len(game_values),
                'current_value': current_value,
                'max_so_far': max_so_far,
                'min_so_far': min_so_far,
                'stable_peak_prediction': self.stable_predictions['peak_prediction'],
                'current_peak_prediction': current_peak_prediction,
                'confidence_level': self.stable_predictions['confidence_level'],
                'prediction_count': self.stable_predictions['prediction_count'],
                'signal_confirmed': signal_confirmed,
                'rug_pull_risk': current_rug_risk,
                'volatility': volatility,
                'recent_trend': recent_trend,
                'alerts': '; '.join(alerts) if alerts else 'None'
            }
            
            # Save to CSV
            csv_file = os.path.join(PREDICTION_RESULTS_DIR, f"stable_prediction_{timestamp}.csv")
            df = pd.DataFrame([prediction_data])
            df.to_csv(csv_file, index=False)
            log_message(f"   💾 Stable prediction saved to {csv_file}", Colors.CYAN)
            
            return prediction_data
            
        except Exception as e:
            log_message(f"❌ Error in stable prediction: {e}", Colors.RED)
            return None

    def predict_optimal_sell_point(self, game_values, current_filename):
        """Predict optimal selling point - multi-stage signal"""
        try:
            if len(game_values) < 20:  # Need more data for prediction
                return None
            if self.prediction_pipeline is None:
                log_message("⚠️ Prediction pipeline not available", Colors.YELLOW)
                return None
            # Make peak prediction using improved system if available
            if self.improved_prediction_system:
                predicted_peak = self.improved_prediction_system.predict_peak_ensemble(game_values)
                rug_risk = self.improved_prediction_system.predict_rug_pull_risk(game_values)
            else:
                predicted_peak = self.prediction_pipeline.predict_peak_value(game_values)
                rug_risk = self.prediction_pipeline.predict_rug_pull_risk(game_values)
            
            # Calculate current statistics
            current_value = game_values[-1]
            max_so_far = max(game_values)
            min_so_far = min(game_values)
            
            # Calculate position relative to predicted peak
            peak_percentage = (current_value / predicted_peak) * 100 if predicted_peak > 0 else 0
            
            # Calculate trend strength
            if len(game_values) >= 10:
                recent_trend = (game_values[-1] - game_values[-10]) / game_values[-10] * 100
            else:
                recent_trend = 0
            
            # Multi-stage sell recommendation
            if peak_percentage >= 95:
                sell_recommendation = "SELL NOW"
                sell_reason = "Price near predicted peak (95%+)"
            elif peak_percentage >= 90:
                sell_recommendation = "SELL SOON"
                sell_reason = "Price approaching peak (90%+)"
            elif peak_percentage >= 85:
                sell_recommendation = "PREPARE TO SELL"
                sell_reason = "Price in sell zone (85%+)"
            elif rug_risk > 0.8 and peak_percentage >= 70:
                sell_recommendation = "SELL IMMEDIATELY"
                sell_reason = "High rug pull risk + good profit"
            elif recent_trend < -10:
                sell_recommendation = "SELL NOW"
                sell_reason = "Trend turning down"
            else:
                sell_recommendation = "HOLD"
                sell_reason = "Price below sell threshold"
            
            # Calculate potential profit
            potential_profit = ((predicted_peak - current_value) / current_value) * 100
            
            # Display optimal sell prediction
            log_message(f"\n🎯 OPTIMAL SELL PREDICTION (Data point {len(game_values)}):", Colors.MAGENTA)
            log_message(f"   📊 Current value: {current_value:.6f}", Colors.CYAN)
            log_message(f"   📈 Max so far: {max_so_far:.6f}", Colors.CYAN)
            log_message(f"   🎯 Predicted peak: {predicted_peak:.6f}", Colors.GREEN)
            log_message(f"   📊 Peak percentage: {peak_percentage:.1f}%", Colors.CYAN)
            log_message(f"   💰 Potential profit: +{potential_profit:.1f}%", Colors.GREEN)
            log_message(f"   ⚠️  Rug pull risk: {rug_risk:.1%}", Colors.YELLOW)
            log_message(f"   📈 Recent trend: {recent_trend:.1f}%", Colors.CYAN)
            
            # Show sell recommendation prominently
            if sell_recommendation == "SELL NOW":
                log_message(f"   🚨 SELL RECOMMENDATION: 🔴 {sell_recommendation}", Colors.RED)
                log_message(f"   📝 Reason: {sell_reason}", Colors.RED)
            elif sell_recommendation == "SELL SOON":
                log_message(f"   ⚠️ SELL RECOMMENDATION: 🟡 {sell_recommendation}", Colors.YELLOW)
                log_message(f"   📝 Reason: {sell_reason}", Colors.YELLOW)
            elif sell_recommendation == "PREPARE TO SELL":
                log_message(f"   📊 SELL RECOMMENDATION: 🟠 {sell_recommendation}", Colors.YELLOW)
                log_message(f"   📝 Reason: {sell_reason}", Colors.YELLOW)
            elif sell_recommendation == "SELL IMMEDIATELY":
                log_message(f"   🚨 SELL RECOMMENDATION: 🔴 {sell_recommendation}", Colors.RED)
                log_message(f"   📝 Reason: {sell_reason}", Colors.RED)
            else:
                log_message(f"   💡 SELL RECOMMENDATION: 🟢 {sell_recommendation}", Colors.GREEN)
                log_message(f"   📝 Reason: {sell_reason}", Colors.GREEN)
            
            # Show price targets
            sell_90_percent = predicted_peak * 0.90
            sell_95_percent = predicted_peak * 0.95
            log_message(f"   🎯 Price targets:", Colors.CYAN)
            log_message(f"      📈 Sell at 90%: {sell_90_percent:.6f}", Colors.YELLOW)
            log_message(f"      📈 Sell at 95%: {sell_95_percent:.6f}", Colors.RED)
            log_message(f"      📈 Sell at peak: {predicted_peak:.6f}", Colors.RED)
            
            # Generate alerts
            alerts = []
            if sell_recommendation in ["SELL NOW", "SELL IMMEDIATELY"]:
                alerts.append(f"🚨 URGENT: {sell_recommendation} - {sell_reason}")
            elif sell_recommendation in ["SELL SOON", "PREPARE TO SELL"]:
                alerts.append(f"⚠️ WARNING: {sell_recommendation} - {sell_reason}")
            
            if rug_risk > 0.8:
                alerts.append(f"🚨 HIGH RUG PULL RISK: {rug_risk:.1%}")
            
            if peak_percentage >= 90:
                alerts.append(f"🎯 PEAK APPROACHING: {peak_percentage:.1f}% of predicted peak")
            
            if alerts:
                log_message(f"   🔔 ALERTS:", Colors.RED)
                for alert in alerts:
                    log_message(f"      {alert}", Colors.RED)
            
            # Save sell prediction
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            prediction_data = {
                'timestamp': timestamp,
                'data_points': len(game_values),
                'current_value': current_value,
                'max_so_far': max_so_far,
                'predicted_peak': predicted_peak,
                'peak_percentage': peak_percentage,
                'potential_profit': potential_profit,
                'sell_recommendation': sell_recommendation,
                'sell_reason': sell_reason,
                'rug_pull_risk': rug_risk,
                'recent_trend': recent_trend,
                'sell_target_90': sell_90_percent,
                'sell_target_95': sell_95_percent,
                'alerts': '; '.join(alerts) if alerts else 'None'
            }
            
            # Save to CSV
            csv_file = os.path.join(PREDICTION_RESULTS_DIR, f"sell_prediction_{timestamp}.csv")
            df = pd.DataFrame([prediction_data])
            df.to_csv(csv_file, index=False)
            log_message(f"   💾 Sell prediction saved to {csv_file}", Colors.CYAN)
            
            return prediction_data
            
        except Exception as e:
            log_message(f"❌ Error in sell prediction: {e}", Colors.RED)
            return None

    def check_single_sell_signal(self, game_values, current_data_point):
        """Check for single optimal sell signal per game - multi-stage"""
        try:
            if len(game_values) < 20:  # Need minimum data
                return None
            if self.prediction_pipeline is None:
                return None
            # If signal already given, don't give another
            if self.single_sell_signal['signal_given']:
                return None
            # Make peak prediction using improved system if available
            if self.improved_prediction_system:
                predicted_peak = self.improved_prediction_system.predict_peak_ensemble(game_values)
                rug_risk = self.improved_prediction_system.predict_rug_pull_risk(game_values)
            else:
                predicted_peak = self.prediction_pipeline.predict_peak_value(game_values)
                rug_risk = self.prediction_pipeline.predict_rug_pull_risk(game_values)
            
            # Calculate current statistics
            current_value = game_values[-1]
            max_so_far = max(game_values)
            
            # Calculate position relative to predicted peak
            peak_percentage = (current_value / predicted_peak) * 100 if predicted_peak > 0 else 0
            
            # Calculate trend
            if len(game_values) >= 10:
                recent_trend = (game_values[-1] - game_values[-10]) / game_values[-10] * 100
            else:
                recent_trend = 0
            
            # Multi-stage logic - MORE AGGRESSIVE
            if peak_percentage >= 85 and len(game_values) > 50:  # Lowered from 95% and 80
                should_sell = True
                sell_reason = "SELL NOW: Price at 85%+ of predicted peak (high confidence)"
            elif peak_percentage >= 80 and rug_risk > 0.6 and len(game_values) > 80:  # Lowered from 90% and 0.7
                should_sell = True
                sell_reason = "SELL SOON: Price at 80%+ of peak with moderate rug pull risk"
            elif peak_percentage >= 75 and recent_trend < -5 and len(game_values) > 100:  # Lowered from 85% and -10
                should_sell = True
                sell_reason = "PREPARE TO SELL: Price at 75%+ of peak with declining trend"
            elif current_value >= max_so_far * 0.95 and len(game_values) > 150:  # Lowered from 98% and 200
                should_sell = True
                sell_reason = "SELL NOW: Price at 95% of historical maximum"
            elif rug_risk > 0.7 and peak_percentage >= 70 and len(game_values) > 120:  # Lowered from 0.8 and 80
                should_sell = True
                sell_reason = "SELL IMMEDIATELY: High rug pull risk with good profit potential"
            elif recent_trend < -10 and peak_percentage >= 65 and len(game_values) > 80:  # Lowered from -15 and 75
                should_sell = True
                sell_reason = "SELL NOW: Sharp decline with decent profit"
            elif peak_percentage >= 75 and len(game_values) > 200:  # Lowered from 85% and 300
                should_sell = True
                sell_reason = "PREPARE TO SELL: Late game at 75%+ of predicted peak"
            elif peak_percentage >= 70 and len(game_values) > 300:  # Lowered from 80% and 400
                should_sell = True
                sell_reason = "SELL SOON: Very late game - secure profits"
            elif rug_risk > 0.5 and peak_percentage >= 60 and len(game_values) > 200:  # Lowered from 0.6 and 70
                should_sell = True
                sell_reason = "PREPARE TO SELL: Moderate rug pull risk with profit opportunity"
            elif peak_percentage >= 65 and len(game_values) > 250:  # Lowered from 75% and 350
                should_sell = True
                sell_reason = "PREPARE TO SELL: Late game with 65%+ of predicted peak"
            elif rug_risk > 0.4 and peak_percentage >= 55 and len(game_values) > 250:  # Lowered from 0.5 and 65
                should_sell = True
                sell_reason = "PREPARE TO SELL: Moderate risk in late game with profit"
            elif peak_percentage >= 60 and recent_trend < -3 and len(game_values) > 150:  # Lowered from 70% and -5
                should_sell = True
                sell_reason = "SELL SOON: Declining trend with 60%+ of predicted peak"
            
            # Enhanced safety checks for optimal timing - MORE AGGRESSIVE
            if should_sell:
                # Don't sell too early (need more data for confidence)
                if len(game_values) < 15:  # Lowered from 20
                    should_sell = False
                    sell_reason = "Too early in game (need 15+ data points for confidence)"
                # Don't sell if prediction seems too conservative
                elif predicted_peak < current_value * 1.02:  # Lowered from 1.05
                    should_sell = False
                    sell_reason = "Prediction seems too conservative (need 2%+ upside)"
                # Don't sell if we're still in very strong uptrend
                elif recent_trend > 20 and peak_percentage < 65:  # Lowered from 25 and 75
                    should_sell = False
                    sell_reason = "Still in very strong uptrend (wait for trend reversal)"
                # Don't sell if we haven't reached significant profit
                elif peak_percentage < 50 and len(game_values) < 80:  # Lowered from 60 and 100
                    should_sell = False
                    sell_reason = "Not enough profit potential yet"
                # Don't sell if volatility is still very high (might continue up)
                elif len(game_values) >= 15:  # Lowered from 20
                    recent_volatility = np.std(game_values[-15:]) / np.mean(game_values[-15:])
                    if recent_volatility > 0.6 and recent_trend > 20:  # Increased threshold
                        should_sell = False
                        sell_reason = "Extremely high volatility with uptrend (wait for stabilization)"
            
            # If this is the optimal sell point, give the signal
            if should_sell:
                self.single_sell_signal['signal_given'] = True
                self.single_sell_signal['best_sell_point'] = current_value
                self.single_sell_signal['best_sell_value'] = predicted_peak
                self.single_sell_signal['best_sell_reason'] = sell_reason
                self.single_sell_signal['peak_prediction'] = predicted_peak
                self.single_sell_signal['signal_data_point'] = current_data_point
                
                # Calculate potential profit
                potential_profit = ((predicted_peak - current_value) / current_value) * 100
                
                # Display the single sell signal
                log_message(f"\n🚨 SINGLE SELL SIGNAL TRIGGERED! 🚨", Colors.RED)
                log_message(f"   📊 Data point: {current_data_point}", Colors.CYAN)
                log_message(f"   📈 Current value: {current_value:.6f}", Colors.CYAN)
                log_message(f"   🎯 Predicted peak: {predicted_peak:.6f}", Colors.GREEN)
                log_message(f"   📊 Peak percentage: {peak_percentage:.1f}%", Colors.CYAN)
                log_message(f"   💰 Potential profit: +{potential_profit:.1f}%", Colors.GREEN)
                log_message(f"   ⚠️  Rug pull risk: {rug_risk:.1%}", Colors.YELLOW)
                log_message(f"   📈 Recent trend: {recent_trend:.1f}%", Colors.CYAN)
                log_message(f"   🎯 SELL REASON: {sell_reason}", Colors.RED)
                log_message(f"   💡 RECOMMENDATION: 🔴 SELL NOW - This is your best opportunity!", Colors.RED)
                
                # Show price targets
                sell_90_percent = predicted_peak * 0.90
                sell_95_percent = predicted_peak * 0.95
                log_message(f"   🎯 Price targets:", Colors.CYAN)
                log_message(f"      📈 Sell at 90%: {sell_90_percent:.6f}", Colors.YELLOW)
                log_message(f"      📈 Sell at 95%: {sell_95_percent:.6f}", Colors.RED)
                log_message(f"      📈 Sell at peak: {predicted_peak:.6f}", Colors.RED)
                
                # Generate urgent alert
                log_message(f"   🔔 URGENT ALERT:", Colors.RED)
                log_message(f"      🚨 SELL SIGNAL: {sell_reason}", Colors.RED)
                log_message(f"      🚨 HIGH RUG PULL RISK: {rug_risk:.1%}", Colors.RED)
                log_message(f"      🎯 PEAK APPROACHING: {peak_percentage:.1f}% of predicted peak", Colors.RED)
                
                # Save single sell signal
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                signal_data = {
                    'timestamp': timestamp,
                    'data_point': current_data_point,
                    'current_value': current_value,
                    'predicted_peak': predicted_peak,
                    'peak_percentage': peak_percentage,
                    'potential_profit': potential_profit,
                    'sell_reason': sell_reason,
                    'rug_pull_risk': rug_risk,
                    'recent_trend': recent_trend,
                    'sell_target_90': sell_90_percent,
                    'sell_target_95': sell_95_percent,
                    'signal_type': 'SINGLE_SELL_SIGNAL'
                }
                
                # Save to CSV
                csv_file = os.path.join(PREDICTION_RESULTS_DIR, f"single_sell_signal_{timestamp}.csv")
                df = pd.DataFrame([signal_data])
                df.to_csv(csv_file, index=False)
                log_message(f"   💾 Single sell signal saved to {csv_file}", Colors.CYAN)
                
                # Catat informasi sell sebelum melakukan auto click
                self.sell_tracking['sell_executed'] = True
                self.sell_tracking['sell_price'] = current_value
                self.sell_tracking['sell_data_point'] = current_data_point
                self.sell_tracking['sell_timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.sell_tracking['sell_reason'] = sell_reason
                self.sell_tracking['predicted_peak_at_sell'] = predicted_peak
                
                log_message(f"   💾 Informasi sell dicatat untuk evaluasi akhir game", Colors.CYAN)
                
                # Klik otomatis tombol SELL
                log_message("[INFO] Memanggil fungsi auto sell...", Colors.YELLOW)
                result = click_sell_button_on_beat_the_rug()
                if result:
                    log_message("[SUCCESS] Tombol SELL berhasil diklik!", Colors.GREEN)
                else:
                    log_message("[ERROR] Fungsi auto sell tidak berjalan. Cek auto_sell.py dan dependensi.", Colors.RED)
                
                return signal_data
            
            return None
            
        except Exception as e:
            log_message(f"❌ Error in single sell signal: {e}", Colors.RED)
            return None

def main():
    log_message("🎮 REALTIME PREDICTION MONITOR", Colors.HEADER)
    log_message("=" * 50, Colors.HEADER)
    
    # Create directories
    os.makedirs(GAME_DATA_DIR, exist_ok=True)
    os.makedirs(PREDICTION_RESULTS_DIR, exist_ok=True)
    
    monitor = RealtimePredictionMonitor()
    
    try:
        log_message("🔗 Menghubungkan ke Chrome...", Colors.CYAN)
        monitor.connect()
        
        log_message("📡 Memulai monitoring network events...", Colors.CYAN)
        monitor.start_network_events_listener()
        time.sleep(1)
        
        log_message("🌐 Navigasi ke target URL...", Colors.CYAN)
        navigation_success = monitor.navigate_to_url(TARGET_URL)
        
        if navigation_success:
            log_message("✅ Berhasil navigasi ke target URL", Colors.GREEN)
        else:
            log_message("⚠️ Navigasi gagal, tetapi monitoring tetap aktif", Colors.YELLOW)
        
        # Enable Network tracking
        try:
            monitor.send_command("Network.enable")
            log_message("📊 Network tracking diaktifkan", Colors.GREEN)
        except Exception as e:
            log_message(f"⚠️ Gagal mengaktifkan Network tracking: {e}", Colors.YELLOW)
            log_message("🔄 Mencoba melanjutkan monitoring...", Colors.YELLOW)
        
        log_message("\n🎯 MONITORING AKTIF!", Colors.GREEN)
        log_message("Sistem akan melakukan prediksi otomatis saat game selesai", Colors.CYAN)
        log_message("Tekan Ctrl+C untuk keluar", Colors.YELLOW)
        log_message("💡 Tips: Buka game di browser lain jika navigasi gagal", Colors.CYAN)
        
        # Keep the main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        log_message("\n🛑 Monitoring dihentikan oleh user", Colors.YELLOW)
    except Exception as e:
        log_message(f"❌ Error dalam monitoring: {e}", Colors.RED)
        log_message("🔄 Mencoba restart monitoring...", Colors.YELLOW)
    finally:
        monitor.close()
        log_message("👋 Monitoring selesai", Colors.GREEN)

if __name__ == "__main__":
    main() 