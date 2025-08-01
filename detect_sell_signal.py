# chrome_cdp_sell_signal.py — versi final
# Fitur:
# - Menghubungkan ke Chrome DevTools Protocol
# - Merekam data grafik game dari WebSocket
# - Deteksi sinyal jual berbasis kemiripan pola historis
# - Log sinyal jual ke terminal saat kemiripan > 0.92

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
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

TARGET_URL = "https://tg.rewardsninja.com/tg/beatTheRug/..."  # perpendek demi ringkas
GAME_DATA_DIR = "game_data"
POLA_HISTORIS_FILE = "rug_analysis_20250613_093455/pola_menuju_puncak_20250613_093455.csv"

class ChromeCDP:
    def __init__(self, debugger_url="http://localhost:9222"):
        self.debugger_url = debugger_url
        self.ws = None
        self.network_events_listener_thread = None
        self._response_data = {}
        self._response_events = {}
        self._command_id_counter = 0
        self._lock = threading.Lock()
        self.recorded_network_events = []
        self.current_game_data = []
        self.pola_hist = None
        self.sell_signal_logged = False
        self.last_similarity_score = 0.0

    def connect(self):
        new_tab = requests.put(f"{self.debugger_url}/json/new").json()
        self.ws = websocket.create_connection(new_tab['webSocketDebuggerUrl'])
        print("[+] Terhubung ke Chrome DevTools")

    def send_command(self, method, params=None):
        cmd_id = self._get_next_command_id()
        self._response_events[cmd_id] = threading.Event()
        self._response_data[cmd_id] = None

        self.ws.send(json.dumps({"id": cmd_id, "method": method, "params": params or {}}))
        if not self._response_events[cmd_id].wait(timeout=10):
            raise TimeoutError(f"Timeout untuk perintah {method}")
        return self._response_data.pop(cmd_id)

    def _get_next_command_id(self):
        with self._lock:
            self._command_id_counter += 1
            return self._command_id_counter

    def start_listener(self):
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        while True:
            try:
                msg = self.ws.recv()
                data = json.loads(msg)

                if "id" in data:
                    self._response_data[data['id']] = data
                    self._response_events[data['id']].set()
                elif data.get("method", "").startswith("Network.webSocketFrame"):
                    payload = data["params"].get("response", {}).get("payloadData") or \
                              data["params"].get("payloadData")
                    if payload:
                        decoded = base64.b64decode(payload)
                        if decoded and decoded[0] == 0x32:
                            parsed = self.parse_game_data(decoded.hex())
                            if 'error' not in parsed:
                                self.current_game_data.append({
                                    "ID/Counter": parsed['counter_or_id'],
                                    "Nilai Grafik": parsed['graph_value']
                                })
                                signal = self.detect_sell_signal()
                                if signal:
                                    print(signal)
                            else:
                                if self.current_game_data:
                                    print("[INFO] Akhir game terdeteksi. Reset data.")
                                    self.current_game_data = []
                                    self.sell_signal_logged = False
            except Exception as e:
                print("[ERROR] Listener gagal:", e)

    def parse_game_data(self, hex_string):
        try:
            raw = binascii.unhexlify(hex_string)
            if raw[0] != 0x32:
                return {"error": "Bukan data grafik."}
            i = 3
            while raw[i] & 0x80:
                i += 1
            i += 1
            float_val = struct.unpack('<f', raw[i+1:i+5])[0]
            int_val = 0
            shift = 0
            for b in raw[3:i]:
                int_val |= (b & 0x7F) << shift
                shift += 7
            return {"counter_or_id": int_val, "graph_value": float_val}
        except Exception as e:
            return {"error": str(e)}

    def load_pola_historis(self):
        try:
            df = pd.read_csv(POLA_HISTORIS_FILE)
            self.pola_hist = df.drop(columns=[c for c in df.columns if c.startswith("cluster")], errors='ignore')
            print(f"[+] Pola historis dimuat ({len(self.pola_hist)} pola)")
        except Exception as e:
            print("[!] Gagal memuat pola historis:", e)

    def detect_sell_signal(self):
        if len(self.current_game_data) < 30 or self.pola_hist is None:
            return None
        vals = [d['Nilai Grafik'] for d in self.current_game_data][-30:]
        if len(vals) < 30:
            return None
        norm = MinMaxScaler().fit_transform(np.array(vals).reshape(-1,1)).flatten().reshape(1, -1)
        hist = MinMaxScaler().fit_transform(self.pola_hist.dropna(axis=1))
        if hist.shape[1] != 30:
            return None
        sim = cosine_similarity(norm, hist).flatten().max()
        if sim > 0.92 and not self.sell_signal_logged:
            self.sell_signal_logged = True
            return f"!!! SINYAL JUAL TERDETEKSI (Similarity: {sim:.2f}) !!!"
        return None


def main():
    os.makedirs(GAME_DATA_DIR, exist_ok=True)
    chrome = ChromeCDP()
    chrome.load_pola_historis()
    chrome.connect()
    chrome.send_command("Page.enable")
    chrome.send_command("Page.bringToFront")
    chrome.send_command("Network.enable")
    chrome.send_command("Page.navigate", {"url": TARGET_URL})
    chrome.start_listener()
    print("[+] Monitoring dimulai. Tekan Ctrl+C untuk keluar.")
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
