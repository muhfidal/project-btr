import os
import shutil
from datetime import datetime
import time
import sys

def retrain():
    print("\n🔄 Retraining model otomatis...")
    # 1. Jalankan training model utama
    os.system('python advanced_game_prediction_model.py')
    # 2. Cari folder model terbaru
    folders = [f for f in os.listdir('.') if f.startswith('advanced_prediction_models_') and os.path.isdir(f)]
    latest_folder = max(folders, key=os.path.getmtime)
    print(f"✅ Model terbaru: {latest_folder}")
    # 3. Update model_dir di realtime_prediction_monitor.py
    with open('realtime_prediction_monitor.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    with open('realtime_prediction_monitor.py', 'w', encoding='utf-8') as f:
        for line in lines:
            if 'model_dir =' in line:
                f.write(f'            model_dir = "{latest_folder}"\n')
            else:
                f.write(line)
    print(f"✅ Pipeline realtime_prediction_monitor.py diupdate ke model terbaru!")
    print("🎉 Retraining otomatis selesai!")

if __name__ == "__main__":
    retrain() 