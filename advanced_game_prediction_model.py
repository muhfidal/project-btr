import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.svm import SVR, SVC
from sklearn.neural_network import MLPRegressor, MLPClassifier
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, accuracy_score, classification_report
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import joblib
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class AdvancedGamePredictionModel:
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_importance = {}
        self.model_performance = {}
        self.output_dir = f"advanced_prediction_models_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def load_and_prepare_data(self, data_dir="game_data"):
        """Memuat dan mempersiapkan data untuk training"""
        print("📊 Memuat dan mempersiapkan data...")
        
        all_games = []
        game_names = []
        
        # Load semua data game
        for filename in os.listdir(data_dir):
            if filename.endswith(".parquet"):
                file_path = os.path.join(data_dir, filename)
                try:
                    df = pd.read_parquet(file_path)
                    
                    if 'Nilai Grafik' in df.columns:
                        values = df['Nilai Grafik'].values
                    elif 'graph_value' in df.columns:
                        values = df['graph_value'].values
                    else:
                        continue
                    
                    if len(values) > 10:  # Minimal 10 data point
                        all_games.append(values)
                        game_names.append(filename)
                        
                except Exception as e:
                    print(f"Error loading {filename}: {e}")
        
        print(f"✅ Loaded {len(all_games)} games")
        
        # Ekstrak fitur dan target
        self.features_list = []
        self.targets = {}
        
        for i, values in enumerate(all_games):
            features = self.extract_advanced_features(values)
            if features:
                self.features_list.append(features)
                
                # Target untuk berbagai prediksi
                self.targets[f'peak_value_{i}'] = np.max(values)
                self.targets[f'peak_position_{i}'] = np.argmax(values) / len(values)
                self.targets[f'final_value_{i}'] = values[-1]
                self.targets[f'volatility_{i}'] = np.std(np.diff(values))
                self.targets[f'rug_pull_{i}'] = self.calculate_rug_pull_risk(values)
                self.targets[f'cluster_{i}'] = self.determine_cluster(values)
        
        # Konversi ke DataFrame
        self.features_df = pd.DataFrame(self.features_list)
        self.targets_df = pd.DataFrame([self.targets])
        
        print(f"✅ Prepared {len(self.features_df)} samples with {len(self.features_df.columns)} features")
        return len(self.features_df)
    
    def extract_advanced_features(self, values):
        """Ekstrak fitur canggih untuk machine learning"""
        if len(values) < 10:
            return None
            
        # Normalisasi
        min_val, max_val = np.min(values), np.max(values)
        if max_val == min_val:
            norm_values = np.zeros_like(values)
        else:
            norm_values = (values - min_val) / (max_val - min_val)
        
        features = {}
        
        # Fitur statistik dasar
        features.update({
            'length': len(values),
            'mean': np.mean(values),
            'std': np.std(values),
            'min': min_val,
            'max': max_val,
            'range': max_val - min_val,
            'median': np.median(values),
            'q25': np.percentile(values, 25),
            'q75': np.percentile(values, 75),
            'iqr': np.percentile(values, 75) - np.percentile(values, 25),
            'skewness': self.calculate_skewness(values),
            'kurtosis': self.calculate_kurtosis(values),
        })
        
        # Fitur perubahan dan momentum
        changes = np.diff(values)
        features.update({
            'total_changes': len(changes),
            'positive_changes': np.sum(changes > 0),
            'negative_changes': np.sum(changes < 0),
            'pos_change_ratio': np.sum(changes > 0) / len(changes) if len(changes) > 0 else 0,
            'neg_change_ratio': np.sum(changes < 0) / len(changes) if len(changes) > 0 else 0,
            'mean_change': np.mean(changes),
            'std_change': np.std(changes),
            'max_increase': np.max(changes) if len(changes) > 0 else 0,
            'max_decrease': np.min(changes) if len(changes) > 0 else 0,
        })
        
        # Fitur tren
        x = np.arange(len(values))
        slope, intercept = np.polyfit(x, values, 1)
        features.update({
            'trend_slope': slope,
            'trend_intercept': intercept,
            'r_squared': self.calculate_r_squared(x, values),
        })
        
        # Fitur volatilitas
        features.update({
            'volatility': np.std(changes),
            'volatility_ratio': np.std(changes) / np.mean(np.abs(values)) if np.mean(np.abs(values)) != 0 else 0,
        })
        
        # Fitur momentum
        if len(values) >= 5:
            features.update({
                'momentum_5': np.mean(changes[-5:]) if len(changes) >= 5 else 0,
                'momentum_10': np.mean(changes[-10:]) if len(changes) >= 10 else 0,
            })
        
        # Fitur puncak
        peak_features = self.analyze_peaks_advanced(values)
        features.update(peak_features)
        
        # Fitur pola
        pattern_features = self.analyze_patterns_advanced(values)
        features.update(pattern_features)
        
        # Fitur time series
        ts_features = self.extract_time_series_features(values)
        features.update(ts_features)
        
        return features
    
    def calculate_skewness(self, values):
        """Hitung skewness"""
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return np.mean(((values - mean) / std) ** 3)
    
    def calculate_kurtosis(self, values):
        """Hitung kurtosis"""
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return np.mean(((values - mean) / std) ** 4) - 3
    
    def calculate_r_squared(self, x, y):
        """Hitung R-squared untuk tren"""
        correlation_matrix = np.corrcoef(x, y)
        correlation_xy = correlation_matrix[0, 1]
        return correlation_xy ** 2
    
    def analyze_peaks_advanced(self, values):
        """Analisis puncak yang lebih canggih"""
        try:
            from scipy.signal import find_peaks
            peaks, properties = find_peaks(values, height=np.mean(values), distance=5)
            valleys, _ = find_peaks(-values, height=-np.mean(values), distance=5)
            
            if len(peaks) > 0:
                peak_values = values[peaks]
                peak_positions = peaks
            else:
                peak_values = [np.max(values)]
                peak_positions = [np.argmax(values)]
            
            return {
                'num_peaks': len(peaks),
                'num_valleys': len(valleys),
                'peak_density': len(peaks) / len(values),
                'max_peak_value': np.max(peak_values),
                'max_peak_position': peak_positions[np.argmax(peak_values)] / len(values),
                'peak_variance': np.var(peak_values) if len(peak_values) > 1 else 0,
                'peak_spacing': np.mean(np.diff(peaks)) if len(peaks) > 1 else len(values),
                'peak_consistency': np.std(peak_values) if len(peak_values) > 1 else 0,
            }
        except:
            return {
                'num_peaks': 0,
                'num_valleys': 0,
                'peak_density': 0,
                'max_peak_value': np.max(values),
                'max_peak_position': np.argmax(values) / len(values),
                'peak_variance': 0,
                'peak_spacing': len(values),
                'peak_consistency': 0,
            }
    
    def analyze_patterns_advanced(self, values):
        """Analisis pola yang lebih canggih"""
        changes = np.diff(values)
        
        # Pola berurutan
        consecutive_ups = 0
        consecutive_downs = 0
        max_consecutive_ups = 0
        max_consecutive_downs = 0
        
        for change in changes:
            if change > 0:
                consecutive_ups += 1
                consecutive_downs = 0
                max_consecutive_ups = max(max_consecutive_ups, consecutive_ups)
            elif change < 0:
                consecutive_downs += 1
                consecutive_ups = 0
                max_consecutive_downs = max(max_consecutive_downs, consecutive_downs)
            else:
                consecutive_ups = 0
                consecutive_downs = 0
        
        # Pola zigzag
        zigzag_count = 0
        for i in range(1, len(changes) - 1):
            if (changes[i-1] > 0 and changes[i] < 0 and changes[i+1] > 0) or \
               (changes[i-1] < 0 and changes[i] > 0 and changes[i+1] < 0):
                zigzag_count += 1
        
        # Pola osilasi
        oscillation_count = 0
        for i in range(2, len(changes)):
            if abs(changes[i] - changes[i-1]) > np.std(changes):
                oscillation_count += 1
        
        return {
            'max_consecutive_ups': max_consecutive_ups,
            'max_consecutive_downs': max_consecutive_downs,
            'zigzag_count': zigzag_count,
            'zigzag_ratio': zigzag_count / len(changes) if len(changes) > 0 else 0,
            'oscillation_count': oscillation_count,
            'oscillation_ratio': oscillation_count / len(changes) if len(changes) > 0 else 0,
        }
    
    def extract_time_series_features(self, values):
        """Ekstrak fitur time series"""
        if len(values) < 5:
            return {}
        
        # Moving averages
        ma_3 = np.mean(values[-3:]) if len(values) >= 3 else np.mean(values)
        ma_5 = np.mean(values[-5:]) if len(values) >= 5 else np.mean(values)
        ma_10 = np.mean(values[-10:]) if len(values) >= 10 else np.mean(values)
        
        # Rate of change
        roc_3 = (values[-1] - values[-3]) / values[-3] if len(values) >= 3 and values[-3] != 0 else 0
        roc_5 = (values[-1] - values[-5]) / values[-5] if len(values) >= 5 and values[-5] != 0 else 0
        
        # Momentum indicators
        momentum_3 = values[-1] - values[-3] if len(values) >= 3 else 0
        momentum_5 = values[-1] - values[-5] if len(values) >= 5 else 0
        
        return {
            'ma_3': ma_3,
            'ma_5': ma_5,
            'ma_10': ma_10,
            'roc_3': roc_3,
            'roc_5': roc_5,
            'momentum_3': momentum_3,
            'momentum_5': momentum_5,
            'current_value': values[-1],
            'value_change_ratio': (values[-1] - values[0]) / values[0] if values[0] != 0 else 0,
        }
    
    def calculate_rug_pull_risk(self, values):
        """Hitung risiko rug pull"""
        peak_idx = np.argmax(values)
        peak_value = values[peak_idx]
        values_after_peak = values[peak_idx:]
        
        if len(values_after_peak) > 1:
            min_after_peak = np.min(values_after_peak)
            drop_percentage = (peak_value - min_after_peak) / peak_value * 100
            return drop_percentage
        return 0
    
    def determine_cluster(self, values):
        """Tentukan cluster berdasarkan karakteristik"""
        # Simple clustering based on volatility and trend
        volatility = np.std(np.diff(values))
        trend = np.polyfit(np.arange(len(values)), values, 1)[0]
        
        if volatility < 0.1 and abs(trend) < 0.01:
            return 0  # Stable
        elif volatility > 0.2 and trend > 0.01:
            return 1  # Volatile upward
        elif volatility > 0.2 and trend < -0.01:
            return 2  # Volatile downward
        else:
            return 3  # Mixed
    
    def prepare_training_data(self):
        """Persiapkan data untuk training"""
        print("🔧 Mempersiapkan data training...")
        
        # Pilih fitur numerik
        numeric_features = self.features_df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Buat target variables
        targets = {}
        
        # Target untuk prediksi nilai puncak
        peak_values = []
        for i in range(len(self.features_df)):
            peak_values.append(self.features_df.iloc[i]['max_peak_value'])
        targets['peak_value'] = np.array(peak_values)
        
        # Target untuk prediksi posisi puncak
        peak_positions = []
        for i in range(len(self.features_df)):
            peak_positions.append(self.features_df.iloc[i]['max_peak_position'])
        targets['peak_position'] = np.array(peak_positions)
        
        # Target untuk prediksi volatilitas
        volatilities = []
        for i in range(len(self.features_df)):
            volatilities.append(self.features_df.iloc[i]['volatility'])
        targets['volatility'] = np.array(volatilities)
        
        # Target untuk klasifikasi rug pull
        rug_pull_risks = []
        for i in range(len(self.features_df)):
            risk = self.features_df.iloc[i]['max_peak_value'] - self.features_df.iloc[i]['min']
            risk_percentage = (risk / self.features_df.iloc[i]['max_peak_value']) * 100
            rug_pull_risks.append(1 if risk_percentage > 30 else 0)  # Threshold 30%
        targets['rug_pull'] = np.array(rug_pull_risks)
        
        # Target untuk klasifikasi cluster
        clusters = []
        for i in range(len(self.features_df)):
            # Simple clustering logic
            vol = self.features_df.iloc[i]['volatility']
            trend = self.features_df.iloc[i]['trend_slope']
            if vol < 0.1 and abs(trend) < 0.01:
                clusters.append(0)
            elif vol > 0.2 and trend > 0.01:
                clusters.append(1)
            elif vol > 0.2 and trend < -0.01:
                clusters.append(2)
            else:
                clusters.append(3)
        targets['cluster'] = np.array(clusters)
        
        self.X = self.features_df[numeric_features]
        self.y = targets
        
        print(f"✅ Prepared {len(self.X)} samples with {len(self.X.columns)} features")
        print(f"✅ Created {len(self.y)} target variables")
        
        return self.X, self.y
    
    def train_models(self):
        """Train berbagai model machine learning"""
        print("🤖 Memulai training model...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            self.X, self.y['peak_value'], test_size=0.2, random_state=42
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        self.scalers['peak_value'] = scaler
        
        # Define models
        models = {
            'Linear Regression': LinearRegression(),
            'Ridge Regression': Ridge(alpha=1.0),
            'Lasso Regression': Lasso(alpha=0.1),
            'Random Forest': RandomForestRegressor(n_estimators=100, random_state=42),
            'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'SVR': SVR(kernel='rbf'),
            'Neural Network': MLPRegressor(hidden_layer_sizes=(100, 50), max_iter=500, random_state=42)
        }
        
        # Train and evaluate models
        best_model = None
        best_score = -np.inf
        
        for name, model in models.items():
            print(f"Training {name}...")
            
            # Train model
            model.fit(X_train_scaled, y_train)
            
            # Predict
            y_pred = model.predict(X_test_scaled)
            
            # Evaluate
            mse = mean_squared_error(y_test, y_pred)
            mae = mean_absolute_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)
            
            # Store results
            self.model_performance[name] = {
                'MSE': mse,
                'MAE': mae,
                'R2': r2
            }
            
            # Store model
            self.models[name] = model
            
            # Track best model
            if r2 > best_score:
                best_score = r2
                best_model = name
            
            print(f"  {name}: R² = {r2:.4f}, MSE = {mse:.4f}")
        
        print(f"\n🏆 Best model: {best_model} (R² = {best_score:.4f})")
        
        # Hyperparameter tuning untuk Random Forest
        print("\n🔍 Hyperparameter tuning untuk Random Forest...")
        rf_param_grid = {
            'n_estimators': [100, 200, 300],
            'max_depth': [5, 10, 20, None],
            'min_samples_split': [2, 5, 10]
        }
        rf_grid = GridSearchCV(RandomForestRegressor(random_state=42), rf_param_grid, cv=3, scoring='r2', n_jobs=-1)
        rf_grid.fit(X_train_scaled, y_train)
        print(f"  Best RF Params: {rf_grid.best_params_}")
        print(f"  Best RF R2: {rf_grid.best_score_:.4f}")
        self.models['Random Forest (Tuned)'] = rf_grid.best_estimator_
        y_pred_rf = rf_grid.predict(X_test_scaled)
        self.model_performance['Random Forest (Tuned)'] = {
            'MSE': mean_squared_error(y_test, y_pred_rf),
            'MAE': mean_absolute_error(y_test, y_pred_rf),
            'R2': r2_score(y_test, y_pred_rf),
            'BestParams': rf_grid.best_params_
        }

        # Hyperparameter tuning untuk Gradient Boosting
        print("\n🔍 Hyperparameter tuning untuk Gradient Boosting...")
        gb_param_grid = {
            'n_estimators': [100, 200],
            'learning_rate': [0.01, 0.05, 0.1],
            'max_depth': [3, 5, 7]
        }
        gb_grid = GridSearchCV(GradientBoostingRegressor(random_state=42), gb_param_grid, cv=3, scoring='r2', n_jobs=-1)
        gb_grid.fit(X_train_scaled, y_train)
        print(f"  Best GB Params: {gb_grid.best_params_}")
        print(f"  Best GB R2: {gb_grid.best_score_:.4f}")
        self.models['Gradient Boosting (Tuned)'] = gb_grid.best_estimator_
        y_pred_gb = gb_grid.predict(X_test_scaled)
        self.model_performance['Gradient Boosting (Tuned)'] = {
            'MSE': mean_squared_error(y_test, y_pred_gb),
            'MAE': mean_absolute_error(y_test, y_pred_gb),
            'R2': r2_score(y_test, y_pred_gb),
            'BestParams': gb_grid.best_params_
        }
        print("\n✅ Hyperparameter tuning selesai. Model terbaik hasil tuning sudah disimpan.")
        
        # Train classification models for rug pull prediction
        self.train_classification_models()
        
        return best_model
    
    def train_classification_models(self):
        """Train model klasifikasi untuk prediksi rug pull"""
        print("\n🎯 Training classification models...")
        
        # Prepare data for rug pull classification
        X_train, X_test, y_train, y_test = train_test_split(
            self.X, self.y['rug_pull'], test_size=0.2, random_state=42, stratify=self.y['rug_pull']
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        self.scalers['rug_pull'] = scaler
        
        # Classification models
        clf_models = {
            'Random Forest Classifier': RandomForestClassifier(n_estimators=100, random_state=42),
            'Gradient Boosting Classifier': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'SVC': SVC(kernel='rbf', probability=True),
            'Neural Network Classifier': MLPClassifier(hidden_layer_sizes=(100, 50), max_iter=500, random_state=42)
        }
        
        best_clf = None
        best_acc = 0
        
        for name, model in clf_models.items():
            print(f"Training {name}...")
            try:
                # Train model
                model.fit(X_train_scaled, y_train)
                # Predict
                y_pred = model.predict(X_test_scaled)
                y_prob = None
                if hasattr(model, 'predict_proba'):
                    proba = model.predict_proba(X_test_scaled)
                    y_prob = proba[:, 1] if proba.shape[1] > 1 else proba[:, 0]
                # Evaluate
                accuracy = accuracy_score(y_test, y_pred)
                # Store results
                self.model_performance[f"{name}_classification"] = {
                    'Accuracy': accuracy,
                    'Predictions': y_pred,
                    'Probabilities': y_prob
                }
                # Store model
                self.models[name] = model
                # Track best model
                if accuracy > best_acc:
                    best_acc = accuracy
                    best_clf = name
                print(f"  {name}: Accuracy = {accuracy:.4f}")
            except Exception as e:
                print(f"  {name} dilewati karena error: {e}")
        print(f"\n🏆 Best classifier: {best_clf} (Accuracy = {best_acc:.4f})")
    
    def save_models(self):
        """Simpan model yang sudah dilatih"""
        print("💾 Menyimpan model...")
        
        # Save models
        for name, model in self.models.items():
            model_path = os.path.join(self.output_dir, f"{name.replace(' ', '_').lower()}.joblib")
            joblib.dump(model, model_path)
        
        # Save scalers
        for name, scaler in self.scalers.items():
            scaler_path = os.path.join(self.output_dir, f"scaler_{name}.joblib")
            joblib.dump(scaler, scaler_path)
        
        # Save feature names
        feature_names_path = os.path.join(self.output_dir, "feature_names.txt")
        with open(feature_names_path, 'w') as f:
            for feature in self.X.columns:
                f.write(f"{feature}\n")
        
        # Save performance metrics
        performance_path = os.path.join(self.output_dir, "model_performance.csv")
        performance_df = pd.DataFrame(self.model_performance).T
        performance_df.to_csv(performance_path)
        
        print(f"✅ Models saved to {self.output_dir}")
    
    def create_prediction_pipeline(self):
        """Buat pipeline prediksi yang mudah digunakan"""
        print("🔧 Membuat prediction pipeline...")
        
        pipeline_code = '''
import joblib
import numpy as np
import pandas as pd

class GamePredictionPipeline:
    def __init__(self, model_dir):
        self.model_dir = model_dir
        self.models = {}
        self.scalers = {}
        self.feature_names = []
        self.load_models()
    
    def load_models(self):
        """Load semua model yang sudah dilatih"""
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
    
    def extract_features(self, values):
        """Ekstrak fitur dari data grafik"""
        # Implementasi ekstraksi fitur yang sama dengan training
        # (Simplified version)
        features = {
            'length': len(values),
            'mean': np.mean(values),
            'std': np.std(values),
            'min': np.min(values),
            'max': np.max(values),
            'range': np.max(values) - np.min(values),
            'volatility': np.std(np.diff(values)),
            'trend_slope': np.polyfit(np.arange(len(values)), values, 1)[0],
        }
        return features
    
    def predict_peak_value(self, values):
        """Prediksi nilai puncak"""
        features = self.extract_features(values)
        feature_vector = np.array([features[f] for f in self.feature_names]).reshape(1, -1)
        
        # Scale features
        if 'peak_value' in self.scalers:
            feature_vector_scaled = self.scalers['peak_value'].transform(feature_vector)
        else:
            feature_vector_scaled = feature_vector
        
        # Predict using best model
        if 'random_forest' in self.models:
            prediction = self.models['random_forest'].predict(feature_vector_scaled)[0]
        else:
            prediction = np.nan
        
        return prediction
    
    def predict_rug_pull_risk(self, values):
        """Prediksi risiko rug pull"""
        features = self.extract_features(values)
        feature_vector = np.array([features[f] for f in self.feature_names]).reshape(1, -1)
        
        # Scale features
        if 'rug_pull' in self.scalers:
            feature_vector_scaled = self.scalers['rug_pull'].transform(feature_vector)
        else:
            feature_vector_scaled = feature_vector
        
        # Predict using best classifier
        if 'random_forest_classifier' in self.models:
            probability = self.models['random_forest_classifier'].predict_proba(feature_vector_scaled)[0, 1]
        else:
            probability = 0.5
        
        return probability

# Contoh penggunaan:
# pipeline = GamePredictionPipeline("path/to/model/directory")
# peak_pred = pipeline.predict_peak_value(game_values)
# rug_risk = pipeline.predict_rug_pull_risk(game_values)
'''
        
        pipeline_path = os.path.join(self.output_dir, "prediction_pipeline.py")
        with open(pipeline_path, 'w') as f:
            f.write(pipeline_code)
        
        print(f"✅ Prediction pipeline saved to {pipeline_path}")
    
    def generate_training_report(self):
        """Generate laporan training yang komprehensif"""
        print("📋 Membuat laporan training...")
        
        report_path = os.path.join(self.output_dir, "training_report.txt")
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("LAPORAN TRAINING MODEL PREDIKSI GAME\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Tanggal Training: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Jumlah Data Training: {len(self.X)}\n")
            f.write(f"Jumlah Fitur: {len(self.X.columns)}\n\n")
            
            f.write("PERFORMANCE MODEL:\n")
            f.write("-" * 20 + "\n")
            for model_name, metrics in self.model_performance.items():
                f.write(f"\n{model_name}:\n")
                for metric, value in metrics.items():
                    if isinstance(value, (int, float)):
                        f.write(f"  {metric}: {value:.4f}\n")
                f.write("\n")
            
            f.write("FITUR PENTING:\n")
            f.write("-" * 20 + "\n")
            if 'Random Forest' in self.models:
                rf_model = self.models['Random Forest']
                feature_importance = rf_model.feature_importances_
                feature_names = self.X.columns
                
                # Sort by importance
                importance_pairs = list(zip(feature_names, feature_importance))
                importance_pairs.sort(key=lambda x: x[1], reverse=True)
                
                for feature, importance in importance_pairs[:10]:
                    f.write(f"  {feature}: {importance:.4f}\n")
            
            f.write("\nREKOMENDASI PENGGUNAAN:\n")
            f.write("-" * 30 + "\n")
            f.write("1. Gunakan model Random Forest untuk prediksi nilai puncak\n")
            f.write("2. Monitor fitur volatilitas dan trend untuk prediksi yang akurat\n")
            f.write("3. Gunakan model klasifikasi untuk deteksi risiko rug pull\n")
            f.write("4. Update model secara berkala dengan data baru\n")
            f.write("5. Kombinasikan prediksi dengan analisis teknikal tradisional\n")
        
        print(f"✅ Training report saved to {report_path}")
    
    def create_visualization_report(self):
        """Buat visualisasi untuk laporan training"""
        print("📊 Membuat visualisasi laporan...")
        
        # Model performance comparison
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # R² scores for regression models
        regression_models = [name for name in self.model_performance.keys() if 'classification' not in name]
        r2_scores = [self.model_performance[name]['R2'] for name in regression_models]
        
        axes[0, 0].bar(regression_models, r2_scores)
        axes[0, 0].set_title('R² Scores - Regression Models')
        axes[0, 0].set_ylabel('R² Score')
        axes[0, 0].tick_params(axis='x', rotation=45)
        
        # Accuracy scores for classification models
        classification_models = [name for name in self.model_performance.keys() if 'classification' in name]
        accuracies = [self.model_performance[name]['Accuracy'] for name in classification_models]
        
        axes[0, 1].bar(classification_models, accuracies)
        axes[0, 1].set_title('Accuracy Scores - Classification Models')
        axes[0, 1].set_ylabel('Accuracy')
        axes[0, 1].tick_params(axis='x', rotation=45)
        
        # Feature importance
        if 'Random Forest' in self.models:
            rf_model = self.models['Random Forest']
            feature_importance = rf_model.feature_importances_
            feature_names = self.X.columns
            
            # Top 10 features
            importance_pairs = list(zip(feature_names, feature_importance))
            importance_pairs.sort(key=lambda x: x[1], reverse=True)
            top_features = importance_pairs[:10]
            
            feature_names_top = [pair[0] for pair in top_features]
            importance_top = [pair[1] for pair in top_features]
            
            axes[1, 0].barh(feature_names_top, importance_top)
            axes[1, 0].set_title('Top 10 Feature Importance')
            axes[1, 0].set_xlabel('Importance')
        
        # Prediction vs Actual (for best model)
        if 'Random Forest' in self.models:
            X_train, X_test, y_train, y_test = train_test_split(
                self.X, self.y['peak_value'], test_size=0.2, random_state=42
            )
            scaler = self.scalers['peak_value']
            X_test_scaled = scaler.transform(X_test)
            y_pred = self.models['Random Forest'].predict(X_test_scaled)
            
            axes[1, 1].scatter(y_test, y_pred, alpha=0.6)
            axes[1, 1].plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
            axes[1, 1].set_xlabel('Actual Values')
            axes[1, 1].set_ylabel('Predicted Values')
            axes[1, 1].set_title('Prediction vs Actual (Random Forest)')
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'training_visualization.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Training visualization saved to {self.output_dir}")

def main():
    print("🤖 ADVANCED GAME PREDICTION MODEL TRAINING")
    print("=" * 50)
    
    # Initialize model
    model = AdvancedGamePredictionModel()
    
    # Load and prepare data
    num_samples = model.load_and_prepare_data()
    
    if num_samples < 10:
        print("❌ Tidak cukup data untuk training (minimal 10 samples)")
        return
    
    # Prepare training data
    model.prepare_training_data()
    
    # Train models
    best_model = model.train_models()
    
    # Save models
    model.save_models()
    
    # Create prediction pipeline
    model.create_prediction_pipeline()
    
    # Generate reports
    model.generate_training_report()
    model.create_visualization_report()
    
    print(f"\n🎉 Training selesai! Model tersimpan di folder '{model.output_dir}'")
    print("\nFile yang dihasilkan:")
    print("- *.joblib: Model yang sudah dilatih")
    print("- prediction_pipeline.py: Pipeline untuk prediksi")
    print("- training_report.txt: Laporan lengkap training")
    print("- training_visualization.png: Visualisasi hasil training")
    print("- model_performance.csv: Metrik performance model")

if __name__ == "__main__":
    main() 