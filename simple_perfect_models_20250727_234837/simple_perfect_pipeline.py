
import joblib
import numpy as np
import pandas as pd

class SimplePerfectPredictionPipeline:
    def __init__(self, model_dir):
        self.model_dir = model_dir
        self.models = {}
        self.scalers = {}
        self.feature_names = []
        self.load_models()
    
    def load_models(self):
        """Load trained models"""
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
    
    def extract_simple_features(self, values):
        """Extract simple but effective features"""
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
        
        # Trend features
        features['trend_slope'] = np.polyfit(np.arange(len(values)), values, 1)[0]
        features['trend_r2'] = np.corrcoef(np.arange(len(values)), values)[0, 1] ** 2
        
        # Volatility features
        features['volatility'] = np.std(values)
        features['volatility_ratio'] = np.std(np.diff(values)) / np.mean(values)
        features['price_volatility'] = np.std(values) / np.mean(values)
        
        # Peak analysis
        features['max_peak_value'] = np.max(values)
        features['max_peak_position'] = np.argmax(values)
        features['peak_position_ratio'] = np.argmax(values) / len(values)
        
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
        
        # Additional simple features
        features['value_change_ratio'] = np.mean(np.abs(np.diff(values))) / np.mean(values)
        features['mean_change'] = np.mean(np.diff(values))
        features['pos_change_ratio'] = np.sum(np.diff(values) > 0) / len(np.diff(values))
        features['neg_change_ratio'] = np.sum(np.diff(values) < 0) / len(np.diff(values))
        
        return features
    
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
    
    def predict_peak_value(self, values):
        """Predict peak value using ensemble"""
        features = self.extract_simple_features(values)
        feature_vector = np.array([features[f] for f in self.feature_names]).reshape(1, -1)
        
        # Scale features
        if 'standard' in self.scalers:
            feature_vector_scaled = self.scalers['standard'].transform(feature_vector)
        else:
            feature_vector_scaled = feature_vector
        
        # Ensemble prediction
        predictions = []
        weights = []
        
        for name, model in self.models.items():
            try:
                pred = model.predict(feature_vector_scaled)[0]
                predictions.append(pred)
                
                # Assign weights based on model type
                if 'tuned' in name.lower():
                    weights.append(0.3)
                elif 'random_forest' in name.lower():
                    weights.append(0.25)
                elif 'gradient_boosting' in name.lower():
                    weights.append(0.2)
                elif 'extra_trees' in name.lower():
                    weights.append(0.15)
                else:
                    weights.append(0.1)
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
        features = self.extract_simple_features(values)
        
        # Calculate risk based on features
        volatility = features['volatility_ratio']
        trend_strength = features['trend_r2']
        peak_position = features['peak_position_ratio']
        
        # Risk increases with high volatility, weak trends, and late peaks
        risk = (volatility * 0.4 + (1 - trend_strength) * 0.3 + peak_position * 0.3)
        return min(risk, 1.0)
    
    def get_prediction_confidence(self, values):
        """Get prediction confidence"""
        features = self.extract_simple_features(values)
        
        # Confidence based on data quality and trend strength
        data_quality = min(features['length'] / 50, 1.0)  # More data = higher confidence
        trend_confidence = features['trend_r2']
        volatility_confidence = 1 - min(features['volatility_ratio'], 1.0)
        
        confidence = (data_quality * 0.4 + trend_confidence * 0.4 + volatility_confidence * 0.2)
        return min(confidence, 1.0)

# Usage example:
# pipeline = SimplePerfectPredictionPipeline("path/to/model/directory")
# peak_pred = pipeline.predict_peak_value(game_values)
# rug_risk = pipeline.predict_rug_pull_risk(game_values)
# confidence = pipeline.get_prediction_confidence(game_values)
