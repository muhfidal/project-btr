
import joblib
import numpy as np
import pandas as pd
from scipy import stats
from scipy.signal import find_peaks, savgol_filter

class PerfectPredictionPipeline:
    def __init__(self, model_dir):
        self.model_dir = model_dir
        self.models = {}
        self.scalers = {}
        self.feature_names = []
        self.load_models()
    
    def load_models(self):
        """Load all advanced models"""
        import os
        
        # Load feature names
        feature_names_path = os.path.join(self.model_dir, "feature_names.txt")
        with open(feature_names_path, 'r') as f:
            self.feature_names = [line.strip() for line in f.readlines()]
        
        # Load models
        model_files = [f for f in os.listdir(self.model_dir) if f.endswith('.joblib') and not f.startswith('scaler')]
        for model_file in model_files:
            model_name = model_file.replace('.joblib', '')
            model_path = os.path.join(self.model_dir, model_file)
            self.models[model_name] = joblib.load(model_path)
        
        # Load scalers
        scaler_files = [f for f in os.listdir(self.model_dir) if f.startswith('scaler_')]
        for scaler_file in scaler_files:
            scaler_name = scaler_file.replace('scaler_', '').replace('.joblib', '')
            scaler_path = os.path.join(self.model_dir, scaler_file)
            self.scalers[scaler_name] = joblib.load(scaler_path)
    
    def extract_advanced_features(self, values):
        """Extract advanced features"""
        features = {}
        
        # Basic statistical features
        features['length'] = len(values)
        features['mean'] = np.mean(values)
        features['std'] = np.std(values)
        features['min'] = np.min(values)
        features['max'] = np.max(values)
        features['range'] = np.max(values) - np.min(values)
        features['median'] = np.median(values)
        features['q25'] = np.percentile(values, 25)
        features['q75'] = np.percentile(values, 75)
        features['iqr'] = features['q75'] - features['q25']
        features['skewness'] = stats.skew(values)
        features['kurtosis'] = stats.kurtosis(values)
        
        # Technical indicators
        features['rsi'] = self.calculate_rsi(values)
        features['macd'] = self.calculate_macd(values)
        features['atr'] = self.calculate_atr(values)
        
        # Trend features
        features['trend_slope'] = np.polyfit(np.arange(len(values)), values, 1)[0]
        features['trend_r2'] = np.corrcoef(np.arange(len(values)), values)[0, 1] ** 2
        features['trend_strength'] = abs(features['trend_r2'])
        
        # Volatility features
        features['volatility'] = np.std(values)
        features['volatility_ratio'] = np.std(np.diff(values)) / np.mean(values)
        features['price_volatility'] = np.std(values) / np.mean(values)
        
        # Peak analysis
        peaks, _ = find_peaks(values, height=np.mean(values))
        features['peak_count'] = len(peaks)
        features['peak_spacing'] = np.mean(np.diff(peaks)) if len(peaks) > 1 else 0
        features['max_peak_value'] = np.max(values[peaks]) if len(peaks) > 0 else np.max(values)
        features['max_peak_position'] = np.argmax(values)
        
        # Momentum features
        features['momentum_3'] = (values[-1] - values[-4]) / values[-4] if len(values) >= 4 else 0
        features['momentum_5'] = (values[-1] - values[-6]) / values[-6] if len(values) >= 6 else 0
        features['momentum_10'] = (values[-1] - values[-11]) / values[-11] if len(values) >= 11 else 0
        
        # Moving averages
        features['ma_5'] = np.mean(values[-5:]) if len(values) >= 5 else np.mean(values)
        features['ma_10'] = np.mean(values[-10:]) if len(values) >= 10 else np.mean(values)
        features['ma_20'] = np.mean(values[-20:]) if len(values) >= 20 else np.mean(values)
        
        # Price change features
        features['price_change'] = (values[-1] - values[0]) / values[0]
        features['max_change'] = (np.max(values) - values[0]) / values[0]
        features['min_change'] = (np.min(values) - values[0]) / values[0]
        
        # Consecutive movements
        features['max_consecutive_ups'] = self.max_consecutive_moves(values, 'up')
        features['max_consecutive_downs'] = self.max_consecutive_moves(values, 'down')
        
        # Advanced pattern features
        features['support_level'] = self.find_support_level(values)
        features['resistance_level'] = self.find_resistance_level(values)
        features['breakout_strength'] = self.calculate_breakout_strength(values)
        
        # Smoothing features
        if len(values) >= 5:
            smoothed = savgol_filter(values, min(5, len(values)//2), 2)
            features['smoothing_error'] = np.mean(np.abs(values - smoothed))
        else:
            features['smoothing_error'] = 0
        
        # Fractal features
        features['hurst_exponent'] = self.calculate_hurst_exponent(values)
        features['fractal_dimension'] = self.calculate_fractal_dimension(values)
        
        # Additional advanced features
        features['value_change_ratio'] = np.mean(np.abs(np.diff(values))) / np.mean(values)
        features['mean_change'] = np.mean(np.diff(values))
        features['pos_change_ratio'] = np.sum(np.diff(values) > 0) / len(np.diff(values))
        features['neg_change_ratio'] = np.sum(np.diff(values) < 0) / len(np.diff(values))
        
        # Polynomial features
        if len(values) >= 5:
            poly_coeffs = np.polyfit(np.arange(len(values)), values, 2)
            features['poly_a'] = poly_coeffs[0]
            features['poly_b'] = poly_coeffs[1]
            features['poly_c'] = poly_coeffs[2]
        else:
            features['poly_a'] = 0
            features['poly_b'] = 0
            features['poly_c'] = 0
        
        return features
    
    def calculate_rsi(self, values, period=14):
        """Calculate RSI indicator"""
        if len(values) < period + 1:
            return 50
        
        deltas = np.diff(values)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_macd(self, values, fast=12, slow=26):
        """Calculate MACD indicator"""
        if len(values) < slow:
            return 0
        
        ema_fast = self.ema(values, fast)
        ema_slow = self.ema(values, slow)
        macd = ema_fast - ema_slow
        return macd
    
    def ema(self, values, period):
        """Calculate Exponential Moving Average"""
        alpha = 2 / (period + 1)
        ema_values = [values[0]]
        for i in range(1, len(values)):
            ema_values.append(alpha * values[i] + (1 - alpha) * ema_values[i-1])
        return ema_values[-1]
    
    def calculate_atr(self, values, period=14):
        """Calculate Average True Range"""
        if len(values) < 2:
            return 0
        
        tr_values = []
        for i in range(1, len(values)):
            high_low = abs(values[i] - values[i-1])
            tr_values.append(high_low)
        
        if len(tr_values) < period:
            return np.mean(tr_values)
        
        return np.mean(tr_values[-period:])
    
    def max_consecutive_moves(self, values, direction='up'):
        """Calculate maximum consecutive moves"""
        if len(values) < 2:
            return 0
        
        max_count = 0
        current_count = 0
        
        for i in range(1, len(values)):
            if direction == 'up' and values[i] > values[i-1]:
                current_count += 1
            elif direction == 'down' and values[i] < values[i-1]:
                current_count += 1
            else:
                max_count = max(max_count, current_count)
                current_count = 0
        
        max_count = max(max_count, current_count)
        return max_count
    
    def find_support_level(self, values):
        """Find support level"""
        if len(values) < 5:
            return np.min(values)
        
        minima = []
        for i in range(1, len(values)-1):
            if values[i] < values[i-1] and values[i] < values[i+1]:
                minima.append(values[i])
        
        if minima:
            return np.mean(minima)
        return np.min(values)
    
    def find_resistance_level(self, values):
        """Find resistance level"""
        if len(values) < 5:
            return np.max(values)
        
        maxima = []
        for i in range(1, len(values)-1):
            if values[i] > values[i-1] and values[i] > values[i+1]:
                maxima.append(values[i])
        
        if maxima:
            return np.mean(maxima)
        return np.max(values)
    
    def calculate_breakout_strength(self, values):
        """Calculate breakout strength"""
        if len(values) < 10:
            return 0
        
        resistance = self.find_resistance_level(values[:-5])
        current_value = values[-1]
        
        if current_value > resistance:
            return (current_value - resistance) / resistance
        return 0
    
    def calculate_hurst_exponent(self, values):
        """Calculate Hurst exponent"""
        if len(values) < 10:
            return 0.5
        
        lags = range(2, min(10, len(values)//2))
        tau = [np.sqrt(np.std(np.subtract(values[lag:], values[:-lag]))) for lag in lags]
        reg = np.polyfit(np.log(lags), np.log(tau), 1)
        return reg[0]
    
    def calculate_fractal_dimension(self, values):
        """Calculate fractal dimension"""
        if len(values) < 10:
            return 1.0
        
        return 1.5 - 0.5 * self.calculate_hurst_exponent(values)
    
    def predict_peak_value(self, values):
        """Predict peak value using ensemble"""
        features = self.extract_advanced_features(values)
        feature_vector = np.array([features[f] for f in self.feature_names]).reshape(1, -1)
        
        # Scale features
        if 'robust' in self.scalers:
            feature_vector_scaled = self.scalers['robust'].transform(feature_vector)
        else:
            feature_vector_scaled = feature_vector
        
        # Ensemble prediction
        predictions = []
        weights = []
        
        for name, model in self.models.items():
            try:
                if name.startswith('deep_ensemble'):
                    # Deep ensemble models
                    pred = model.predict(feature_vector_scaled)[0]
                    predictions.append(pred)
                    weights.append(0.1)  # Lower weight for individual MLPs
                else:
                    pred = model.predict(feature_vector_scaled)[0]
                    predictions.append(pred)
                    
                    # Assign weights based on model type
                    if 'stacking' in name.lower():
                        weights.append(0.25)
                    elif 'voting' in name.lower():
                        weights.append(0.20)
                    elif 'xgboost' in name.lower():
                        weights.append(0.15)
                    elif 'lightgbm' in name.lower():
                        weights.append(0.15)
                    elif 'catboost' in name.lower():
                        weights.append(0.10)
                    else:
                        weights.append(0.05)
            except:
                continue
        
        if predictions:
            # Weighted average
            weights = np.array(weights) / np.sum(weights)
            final_prediction = np.average(predictions, weights=weights)
            return final_prediction
        
        return np.nan
    
    def predict_rug_pull_risk(self, values):
        """Predict rug pull risk"""
        features = self.extract_advanced_features(values)
        
        # Calculate risk based on features
        volatility = features['volatility_ratio']
        trend_strength = features['trend_strength']
        peak_position = features['max_peak_position'] / features['length']
        
        # Risk increases with high volatility, weak trends, and late peaks
        risk = (volatility * 0.4 + (1 - trend_strength) * 0.3 + peak_position * 0.3)
        return min(risk, 1.0)
    
    def get_prediction_confidence(self, values):
        """Get prediction confidence"""
        features = self.extract_advanced_features(values)
        
        # Confidence based on data quality and model agreement
        data_quality = min(features['length'] / 100, 1.0)  # More data = higher confidence
        trend_confidence = features['trend_r2']
        volatility_confidence = 1 - min(features['volatility_ratio'], 1.0)
        
        confidence = (data_quality * 0.4 + trend_confidence * 0.4 + volatility_confidence * 0.2)
        return min(confidence, 1.0)

# Usage example:
# pipeline = PerfectPredictionPipeline("path/to/model/directory")
# peak_pred = pipeline.predict_peak_value(game_values)
# rug_risk = pipeline.predict_rug_pull_risk(game_values)
# confidence = pipeline.get_prediction_confidence(game_values)
