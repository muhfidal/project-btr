import os
import numpy as np
import pandas as pd
from glob import glob
from datetime import datetime
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense
from tensorflow.keras.callbacks import EarlyStopping
from sklearn.model_selection import train_test_split

FAILED_CSV = 'prediction_results/failed_sell_cases.csv'
GAME_DATA_DIR = 'game_data'
MODEL_PATH = 'lstm_peak_predictor.h5'
SEQUENCE_LENGTH = 30
LOG_PATH = 'retrain_lstm_log.txt'

# --- Load failed cases ---
def load_failed_cases():
    import csv
    failed_files = set()
    if not os.path.exists(FAILED_CSV):
        return []
    with open(FAILED_CSV, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            failed_files.add(row['filename'])
    return list(failed_files)

# --- Load data for retrain ---
def load_game_sequences(files, seq_len=SEQUENCE_LENGTH):
    X, y = [], []
    for file in files:
        path = os.path.join(GAME_DATA_DIR, file)
        if not os.path.exists(path):
            continue
        try:
            df = pd.read_parquet(path)
            values = df['Nilai Grafik'].values
            if len(values) < seq_len + 1:
                continue
            peak = np.max(values)
            for i in range(len(values) - seq_len):
                seq = values[i:i+seq_len]
                X.append(seq)
                y.append(peak)
        except Exception as e:
            print(f"Gagal load {file}: {e}")
    return np.array(X), np.array(y)

# --- Main retrain logic ---
def retrain_lstm():
    failed_files = load_failed_cases()
    if not failed_files:
        print('Tidak ada kasus gagal untuk retrain.')
        return
    X, y = load_game_sequences(failed_files)
    if len(X) == 0:
        print('Tidak ada data retrain yang valid.')
        return
    X = X.reshape((-1, SEQUENCE_LENGTH, 1))
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.15, random_state=42)
    # Load or build model
    if os.path.exists(MODEL_PATH):
        model = load_model(MODEL_PATH, compile=False)
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        print('Fine-tuning model LSTM...')
    else:
        model = Sequential([
            LSTM(64, input_shape=(SEQUENCE_LENGTH, 1), return_sequences=False),
            Dense(32, activation='relu'),
            Dense(1)
        ])
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        print('Training model LSTM baru...')
    # Retrain/fine-tune
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=50,
        batch_size=32,
        callbacks=[EarlyStopping(patience=2, restore_best_weights=True)],
        verbose=1
    )
    model.save(MODEL_PATH)
    print(f'Model LSTM disimpan ke {MODEL_PATH}')
    # Log retrain
    with open(LOG_PATH, 'a') as f:
        f.write(f"[{datetime.now()}] Retrain LSTM dengan {len(X)} sample dari {len(failed_files)} kasus gagal. Loss: {history.history['loss'][-1]:.4f}, val_loss: {history.history['val_loss'][-1]:.4f}\n")

if __name__ == '__main__':
    retrain_lstm() 