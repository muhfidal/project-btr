import pandas as pd
import numpy as np
import os
import json
from scipy.spatial.distance import cosine
import glob
from typing import List, Dict, Tuple
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('entry_signal_analysis.log'),
        logging.StreamHandler()
    ]
)

# --- Konfigurasi --- #
HISTORICAL_PATTERNS_FILE = "rug_analysis_20250613_093455/pola_menuju_puncak_20250613_093455.csv"
WINDOW_SIZE = 50 # Ukuran window data "real-time" untuk analisis

# --- Fungsi Pembantu --- #
def load_historical_patterns(file_path):
    df_patterns = pd.read_csv(file_path)
    df_patterns['pattern_before_peak'] = df_patterns['pattern_before_peak'].apply(lambda x: json.loads(x))
    return df_patterns

def calculate_rise_speed_consistency(data_window):
    if len(data_window) < 2:
        return 0, 0
    rises = np.diff(data_window)
    speed = np.mean(rises) if len(rises) > 0 else 0
    consistency = np.std(rises) if len(rises) > 0 else 0
    return speed, consistency

def normalize_pattern(pattern):
    min_val = np.min(pattern)
    max_val = np.max(pattern)
    if max_val == min_val:
        return np.zeros_like(pattern)
    return (pattern - min_val) / (max_val - min_val)

def get_pattern_similarity_score(current_window, historical_patterns_df):
    if len(current_window) < 10: 
        return 0

    current_normalized = normalize_pattern(np.array(current_window))
    max_similarity = 0

    for _, row in historical_patterns_df.iterrows():
        historical_pattern = np.array(row['pattern_before_peak'])
        
        if len(historical_pattern) > len(current_normalized):
            historical_pattern = historical_pattern[-len(current_normalized):]
        elif len(historical_pattern) < len(current_normalized):
            current_normalized_temp = current_normalized[-len(historical_pattern):]
            current_normalized = current_normalized_temp 
            
        if len(current_normalized) == 0 or len(historical_pattern) == 0:
            continue

        historical_normalized = normalize_pattern(historical_pattern)
        
        similarity = 1 - cosine(current_normalized, historical_normalized)
        if similarity > max_similarity:
            max_similarity = similarity
            
    return max_similarity

# --- Indikator Scoring --- #
def get_overextension_indicator(data_window):
    if len(data_window) < 10:
        return 0.0
    speed = (data_window[-1] - data_window[0]) / len(data_window)
    up_count = sum(data_window[i] > data_window[i-1] for i in range(1, len(data_window)))
    consistency = up_count / (len(data_window)-1) if (len(data_window)-1) > 0 else 0.0
    
    # print(f"  [DEBUG_OVEREXTENSION] Speed: {speed:.2f}, Consistency: {consistency:.2f}")
    return 1.0 if speed > 0.15 and consistency > 0.45 else 0.0

def get_stutter_double_top_indicator(data_window):
    if len(data_window) < 20:
        return 0.0
    
    recent_data = np.array(data_window[-20:])
    peak1_idx = np.argmax(recent_data[:10])
    peak1_val = recent_data[peak1_idx]
    
    drop_after_peak1 = False
    for i in range(peak1_idx + 1, len(recent_data)):
        if recent_data[i] < peak1_val * 0.95: 
            drop_after_peak1 = True
            break
    
    if drop_after_peak1:
        rebound = False
        if i < len(recent_data) - 1:
            if np.max(recent_data[i+1:]) > recent_data[i]:
                rebound = True
        
        if rebound:
            current_val = recent_data[-1]
            if current_val >= peak1_val * 0.98 and current_val <= peak1_val * 1.02: 
                return 1.0
    return 0.0

def get_momentum_deceleration_indicator(data_window):
    if len(data_window) < 10: 
        return 0.0
    mean_last_5 = np.mean(data_window[-5:])
    mean_prev_5 = np.mean(data_window[-10:-5])
    # print(f"  [DEBUG_MOMENTUM] Mean Last 5: {mean_last_5:.2f}, Mean Prev 5: {mean_prev_5:.2f}")
    return 1.0 if mean_last_5 < mean_prev_5 else 0.0

def calculate_moving_average(data: List[float], window: int = 5) -> List[float]:
    """Calculate moving average for the given data."""
    return pd.Series(data).rolling(window=window).mean().fillna(method='bfill').tolist()

def detect_retracement(data: List[float], window: int = 5, threshold: float = 0.02) -> bool:
    """
    Detect if there's a significant retracement after a peak.
    Returns True if there's a retracement of at least threshold percentage.
    """
    if len(data) < window:
        return False
    
    recent_data = data[-window:]
    peak = max(recent_data)
    current = recent_data[-1]
    
    retracement = (peak - current) / peak
    return retracement >= threshold

def confirm_peak_reversal(data: List[float], window: int = 5) -> bool:
    """
    Confirm if a peak has been formed and price is starting to reverse.
    Uses moving average crossover and inflection point detection.
    """
    if len(data) < window * 2:
        return False
    
    # Calculate two moving averages
    ma_short = calculate_moving_average(data, window)
    ma_long = calculate_moving_average(data, window * 2)
    
    # Check for MA crossover
    if ma_short[-2] > ma_long[-2] and ma_short[-1] <= ma_long[-1]:
        return True
    
    # Check for inflection point in short MA
    if ma_short[-3] < ma_short[-2] and ma_short[-2] > ma_short[-1]:
        return True
    
    return False

def analyze_entry_signal(data: List[float], window: int = 5) -> Dict:
    """
    Analyze entry signal with enhanced confirmation logic.
    Returns a dictionary containing signal analysis results.
    """
    if len(data) < window * 2:
        return {
            'signal': False,
            'probability': 0,
            'reason': 'Insufficient data'
        }
    
    # Calculate basic metrics
    current_value = data[-1]
    recent_data = data[-window:]
    ma_short = calculate_moving_average(data, window)
    ma_long = calculate_moving_average(data, window * 2)
    
    # Check for overextension
    overextension = current_value > max(ma_short[:-1]) * 1.1
    
    # Check for momentum slowdown
    momentum_slowing = all(ma_short[i] > ma_short[i+1] for i in range(-3, -1))
    
    # Check for stutter (small price movements)
    stutter = all(abs(data[i] - data[i-1]) < 0.5 for i in range(-3, 0))
    
    # Check for retracement
    has_retracement = detect_retracement(data)
    
    # Check for peak reversal
    peak_reversal = confirm_peak_reversal(data)
    
    # Calculate pattern similarity (placeholder - implement your pattern matching logic)
    pattern_similarity = 0.7  # Example value
    
    # Calculate probability based on all factors
    probability = 0
    if overextension:
        probability += 20
    if momentum_slowing:
        probability += 20
    if stutter:
        probability += 20
    if has_retracement:
        probability += 20
    if peak_reversal:
        probability += 20
    
    # Determine signal strength
    signal = False
    if probability >= 80:
        signal = True
        signal_strength = "KUAT"
    elif probability >= 60:
        signal = True
        signal_strength = "MENENGAH"
    else:
        signal_strength = "LEMAH"
    
    return {
        'signal': signal,
        'probability': probability,
        'signal_strength': signal_strength,
        'overextension': overextension,
        'momentum_slowing': momentum_slowing,
        'stutter': stutter,
        'has_retracement': has_retracement,
        'peak_reversal': peak_reversal,
        'pattern_similarity': pattern_similarity
    }

def evaluate_entry_signals(data_dir: str = 'game_data') -> pd.DataFrame:
    """
    Evaluate entry signals for all games in the data directory.
    Returns a DataFrame with evaluation results.
    """
    results = []
    
    # Get all parquet files
    parquet_files = [f for f in os.listdir(data_dir) if f.endswith('.parquet')]
    
    for file in parquet_files:
        try:
            # Read game data
            df = pd.read_parquet(os.path.join(data_dir, file))
            
            # Handle both old and new column names
            if 'Nilai Grafik' in df.columns:
                values = df['Nilai Grafik'].tolist()
            elif 'graph_value' in df.columns:
                values = df['graph_value'].tolist()
            else:
                logging.error(f"Unknown column names in {file}: {df.columns.tolist()}")
                continue
            
            # Find peak
            peak_index = np.argmax(values)
            peak_value = values[peak_index]
            
            # Analyze entry signals
            entry_signals = []
            for i in range(len(values)):
                if i < 5:  # Skip first few points
                    continue
                    
                window_data = values[:i+1]
                signal = analyze_entry_signal(window_data)
                
                if signal['signal']:
                    entry_signals.append({
                        'index': i,
                        'value': values[i],
                        'probability': signal['probability'],
                        'strength': signal['signal_strength']
                    })
            
            # Process results
            if entry_signals:
                # Get the strongest signal
                best_signal = max(entry_signals, key=lambda x: x['probability'])
                
                # Calculate metrics
                delay = best_signal['index'] - peak_index
                value_diff = best_signal['value'] - peak_value
                timing = "Late" if delay > 0 else "Early"
                
                results.append({
                    'filename': file,
                    'peak_index': peak_index,
                    'peak_value': peak_value,
                    'entry_index': best_signal['index'],
                    'entry_value': best_signal['value'],
                    'delay_point': delay,
                    'value_diff': value_diff,
                    'timing': timing,
                    'signal_strength': best_signal['strength'],
                    'probability': best_signal['probability']
                })
            else:
                results.append({
                    'filename': file,
                    'peak_index': peak_index,
                    'peak_value': peak_value,
                    'entry_index': -1,
                    'entry_value': None,
                    'delay_point': None,
                    'value_diff': None,
                    'timing': 'No Signal',
                    'signal_strength': None,
                    'probability': None
                })
                
        except Exception as e:
            logging.error(f"Error processing {file}: {str(e)}")
            continue
    
    # Create and save results DataFrame
    results_df = pd.DataFrame(results)
    results_df.to_csv('entry_signal_evaluation.csv', index=False)
    
    return results_df

if __name__ == "__main__":
    # Run evaluation
    results = evaluate_entry_signals()
    
    # Print summary statistics
    print("\nEntry Signal Evaluation Summary:")
    print(f"Total games analyzed: {len(results)}")
    print(f"Games with signals: {len(results[results['timing'] != 'No Signal'])}")
    print("\nTiming distribution:")
    print(results['timing'].value_counts())
    print("\nSignal strength distribution:")
    print(results['signal_strength'].value_counts())
    print("\nAverage delay (points):", results['delay_point'].mean())
    print("Average value difference:", results['value_diff'].mean()) 