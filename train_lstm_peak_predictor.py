import os
import numpy as np
import pandas as pd
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
from tensorflow.keras.callbacks import EarlyStopping
from sklearn.model_selection import train_test_split
from glob import glob

# --- Konfigurasi ---
GAME_DATA_DIR = 'game_data'
MODEL_SAVE_PATH = 'lstm_peak_predictor.h5'
SEQUENCE_LENGTH = 30  # Panjang window sequence

# --- Load Data ---
def load_game_sequences(game_data_dir, seq_len=SEQUENCE_LENGTH):
    X, y = [], []
    parquet_files = glob(os.path.join(game_data_dir, '*.parquet'))
    for file in parquet_files:
        try:
            df = pd.read_parquet(file)
            values = df['Nilai Grafik'].values
            if len(values) < seq_len + 1:
                continue
            peak = np.max(values)
            # Sliding window
            for i in range(len(values) - seq_len):
                seq = values[i:i+seq_len]
                X.append(seq)
                y.append(peak)
        except Exception as e:
            print(f"Gagal load {file}: {e}")
    return np.array(X), np.array(y)

print('Memuat data game...')
X, y = load_game_sequences(GAME_DATA_DIR)
print(f'Total sample: {len(X)}')

# --- Preprocessing ---
X = X.reshape((-1, SEQUENCE_LENGTH, 1))

# Split data
X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.15, random_state=42)

# --- Build Model ---
model = Sequential([
    LSTM(64, input_shape=(SEQUENCE_LENGTH, 1), return_sequences=False),
    Dense(32, activation='relu'),
    Dense(1)
])
model.compile(optimizer='adam', loss='mse', metrics=['mae'])

# --- Training ---
print('Training LSTM...')
history = model.fit(
    X_train, y_train,
    validation_data=(X_val, y_val),
    epochs=30,
    batch_size=32,
    callbacks=[EarlyStopping(patience=3, restore_best_weights=True)],
    verbose=1
)

# --- Save Model ---
model.save(MODEL_SAVE_PATH)
print(f'Model LSTM disimpan ke {MODEL_SAVE_PATH}') 