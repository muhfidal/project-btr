import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from scipy.signal import find_peaks
from scipy.stats import pearsonr, spearmanr
from fastdtw import fastdtw
import os
from datetime import datetime
import warnings
from sklearn.linear_model import LinearRegression
warnings.filterwarnings('ignore')

# Konfigurasi
GAME_DATA_DIR = "game_data"
OUTPUT_DIR = f"comprehensive_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
os.makedirs(OUTPUT_DIR, exist_ok=True)

class ComprehensiveGameAnalyzer:
    def __init__(self):
        self.all_games = []
        self.game_names = []
        self.game_features = []
        self.analysis_results = {}
        
    def load_all_games(self):
        """Memuat semua data game dari folder game_data"""
        print("🔍 Memuat data game...")
        
        for filename in os.listdir(GAME_DATA_DIR):
            if filename.endswith(".parquet"):
                file_path = os.path.join(GAME_DATA_DIR, filename)
                try:
                    df = pd.read_parquet(file_path)
                    
                    # Handle different column names
                    if 'Nilai Grafik' in df.columns:
                        values = df['Nilai Grafik'].values
                    elif 'graph_value' in df.columns:
                        values = df['graph_value'].values
                    else:
                        print(f"⚠️ File {filename} tidak memiliki kolom yang valid")
                        continue
                    
                    # Filter out invalid data
                    if len(values) > 5 and not np.isnan(values).all():
                        self.all_games.append(values)
                        self.game_names.append(filename)
                        
                except Exception as e:
                    print(f"❌ Error membaca {filename}: {e}")
        
        print(f"✅ Berhasil memuat {len(self.all_games)} game")
        return len(self.all_games)
    
    def extract_comprehensive_features(self, values):
        """Ekstrak fitur komprehensif dari sequence grafik"""
        if len(values) < 5:
            return None
            
        # Normalisasi
        min_val, max_val = np.min(values), np.max(values)
        if max_val == min_val:
            norm_values = np.zeros_like(values)
        else:
            norm_values = (values - min_val) / (max_val - min_val)
        
        # Fitur statistik dasar
        features = {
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
            'skewness': self._calculate_skewness(values),
            'kurtosis': self._calculate_kurtosis(values),
        }
        
        # Fitur perubahan dan tren
        changes = np.diff(values)
        features.update({
            'total_changes': len(changes),
            'positive_changes': np.sum(changes > 0),
            'negative_changes': np.sum(changes < 0),
            'zero_changes': np.sum(changes == 0),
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
            'r_squared': self._calculate_r_squared(x, values),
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
        peak_features = self._analyze_peaks(values)
        features.update(peak_features)
        
        # Fitur pola
        pattern_features = self._analyze_patterns(values)
        features.update(pattern_features)
        
        return features
    
    def _calculate_skewness(self, values):
        """Hitung skewness"""
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return np.mean(((values - mean) / std) ** 3)
    
    def _calculate_kurtosis(self, values):
        """Hitung kurtosis"""
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return np.mean(((values - mean) / std) ** 4) - 3
    
    def _calculate_r_squared(self, x, y):
        """Hitung R-squared untuk tren"""
        correlation_matrix = np.corrcoef(x, y)
        correlation_xy = correlation_matrix[0, 1]
        return correlation_xy ** 2
    
    def _analyze_peaks(self, values):
        """Analisis puncak dalam grafik"""
        try:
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
            }
    
    def _analyze_patterns(self, values):
        """Analisis pola dalam grafik"""
        # Pola naik/turun berurutan
        changes = np.diff(values)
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
        
        return {
            'max_consecutive_ups': max_consecutive_ups,
            'max_consecutive_downs': max_consecutive_downs,
            'zigzag_count': zigzag_count,
            'zigzag_ratio': zigzag_count / len(changes) if len(changes) > 0 else 0,
        }
    
    def predict_next_value(self, values, steps=1):
        """Prediksi nilai grafik berikutnya dengan regresi linear sederhana"""
        if len(values) < 5:
            return [np.nan] * steps
        x = np.arange(len(values)).reshape(-1, 1)
        y = values
        model = LinearRegression()
        model.fit(x, y)
        x_pred = np.arange(len(values), len(values) + steps).reshape(-1, 1)
        y_pred = model.predict(x_pred)
        return y_pred.tolist()

    def predict_cluster(self, features_row):
        """Prediksi cluster untuk data baru berdasarkan fitur"""
        if not hasattr(self, 'pattern_model') or self.pattern_model is None:
            return None
        clustering_features = [
            'length', 'mean', 'std', 'range', 'volatility', 'trend_slope',
            'pos_change_ratio', 'neg_change_ratio', 'peak_density',
            'max_consecutive_ups', 'max_consecutive_downs'
        ]
        X = np.array([features_row[feat] for feat in clustering_features]).reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        cluster = self.pattern_model.predict(X_scaled)[0]
        return cluster

    def predict_rug_pull(self, values, drop_threshold=40):
        """Prediksi potensi rug pull berdasarkan penurunan setelah puncak"""
        peak_idx = np.argmax(values)
        peak_value = values[peak_idx]
        values_after_peak = values[peak_idx:]
        if len(values_after_peak) > 1:
            min_after_peak = np.min(values_after_peak)
            drop_percentage = (peak_value - min_after_peak) / peak_value * 100
            return drop_percentage > drop_threshold, drop_percentage
        return False, 0

    def analyze_all_games(self):
        """Analisis komprehensif semua game"""
        print("🔬 Memulai analisis komprehensif...")
        
        # Ekstrak fitur untuk semua game
        for i, values in enumerate(self.all_games):
            features = self.extract_comprehensive_features(values)
            if features:
                features['game_name'] = self.game_names[i]
                # Prediksi nilai berikutnya
                next_pred = self.predict_next_value(values, steps=3)
                features['next_pred_1'] = next_pred[0] if len(next_pred) > 0 else np.nan
                features['next_pred_2'] = next_pred[1] if len(next_pred) > 1 else np.nan
                features['next_pred_3'] = next_pred[2] if len(next_pred) > 2 else np.nan
                # Prediksi potensi rug pull
                rug_flag, rug_drop = self.predict_rug_pull(values)
                features['potensi_rug_pull'] = rug_flag
                features['perkiraan_drop_rug'] = rug_drop
                self.game_features.append(features)
        
        # Konversi ke DataFrame
        self.features_df = pd.DataFrame(self.game_features)
        print(f"✅ Berhasil mengekstrak fitur untuk {len(self.features_df)} game")
        
        # Analisis statistik
        self._analyze_statistics()
        
        # Analisis clustering
        self._analyze_clustering()
        
        # Analisis kemiripan
        self._analyze_similarity()
        
        # Analisis pola rug pull
        self._analyze_rug_patterns()
        
        # Visualisasi
        self._create_visualizations()
        
        # Simpan hasil
        self._save_results()
        
        print(f"✅ Analisis selesai! Hasil disimpan di folder '{OUTPUT_DIR}'")
    
    def _analyze_statistics(self):
        """Analisis statistik deskriptif"""
        print("📊 Menganalisis statistik...")
        
        # Statistik umum
        stats_summary = self.features_df.describe()
        stats_summary.to_csv(os.path.join(OUTPUT_DIR, 'statistik_umum.csv'))
        
        # Korelasi antar fitur
        numeric_cols = self.features_df.select_dtypes(include=[np.number]).columns
        correlation_matrix = self.features_df[numeric_cols].corr()
        correlation_matrix.to_csv(os.path.join(OUTPUT_DIR, 'korelasi_fitur.csv'))
        
        # Game dengan karakteristik ekstrem
        extreme_games = {
            'terpanjang': self.features_df.loc[self.features_df['length'].idxmax()],
            'terpendek': self.features_df.loc[self.features_df['length'].idxmin()],
            'nilai_tertinggi': self.features_df.loc[self.features_df['max'].idxmax()],
            'nilai_terendah': self.features_df.loc[self.features_df['min'].idxmin()],
            'volatilitas_tertinggi': self.features_df.loc[self.features_df['volatility'].idxmax()],
            'trend_terkuat': self.features_df.loc[self.features_df['trend_slope'].abs().idxmax()],
        }
        
        with open(os.path.join(OUTPUT_DIR, 'game_ekstrem.txt'), 'w', encoding='utf-8') as f:
            f.write("GAME DENGAN KARAKTERISTIK EKSTREM:\n")
            f.write("=" * 50 + "\n\n")
            for category, game in extreme_games.items():
                f.write(f"{category.upper()}:\n")
                f.write(f"  Game: {game['game_name']}\n")
                f.write(f"  Panjang: {game['length']}\n")
                f.write(f"  Nilai Min-Max: {game['min']:.4f} - {game['max']:.4f}\n")
                f.write(f"  Volatilitas: {game['volatility']:.4f}\n")
                f.write(f"  Trend: {game['trend_slope']:.4f}\n\n")
    
    def _analyze_clustering(self):
        """Analisis clustering untuk mengelompokkan game"""
        print("🎯 Menganalisis clustering...")
        
        # Pilih fitur untuk clustering
        clustering_features = [
            'length', 'mean', 'std', 'range', 'volatility', 'trend_slope',
            'pos_change_ratio', 'neg_change_ratio', 'peak_density',
            'max_consecutive_ups', 'max_consecutive_downs'
        ]
        
        # Filter data yang valid
        valid_data = self.features_df[clustering_features].dropna()
        
        if len(valid_data) < 5:
            print("⚠️ Data tidak cukup untuk clustering")
            return
        
        # Normalisasi
        self.scaler = StandardScaler()
        scaled_data = self.scaler.fit_transform(valid_data)
        
        # K-Means Clustering
        best_k = self._find_optimal_k(scaled_data)
        self.pattern_model = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        cluster_labels = self.pattern_model.fit_predict(scaled_data)
        
        # Tambahkan label cluster ke DataFrame
        self.features_df.loc[valid_data.index, 'cluster'] = cluster_labels
        
        # Analisis cluster
        cluster_analysis = self.features_df.groupby('cluster').agg({
            'length': ['mean', 'std'],
            'volatility': ['mean', 'std'],
            'trend_slope': ['mean', 'std'],
            'peak_density': ['mean', 'std'],
        }).round(4)
        
        cluster_analysis.to_csv(os.path.join(OUTPUT_DIR, 'analisis_cluster.csv'))
        
        # Simpan game per cluster
        for cluster_id in range(best_k):
            cluster_games = self.features_df[self.features_df['cluster'] == cluster_id]
            cluster_games.to_csv(os.path.join(OUTPUT_DIR, f'cluster_{cluster_id}_games.csv'), index=False)
        
        # Tambahkan prediksi cluster jika clustering sudah dilakukan
        if hasattr(self, 'pattern_model') and self.pattern_model is not None:
            for idx, row in self.features_df.iterrows():
                cluster_pred = self.predict_cluster(row)
                self.features_df.at[idx, 'predicted_cluster'] = cluster_pred
    
    def _find_optimal_k(self, data, max_k=10):
        """Temukan jumlah cluster optimal menggunakan elbow method"""
        if len(data) < 10:
            return min(3, len(data))
        
        inertias = []
        silhouette_scores = []
        k_range = range(2, min(max_k + 1, len(data) // 2))
        
        for k in k_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(data)
            inertias.append(kmeans.inertia_)
            
            if k > 1:
                silhouette_scores.append(silhouette_score(data, kmeans.labels_))
            else:
                silhouette_scores.append(0)
        
        # Plot elbow method
        plt.figure(figsize=(12, 5))
        
        plt.subplot(1, 2, 1)
        plt.plot(k_range, inertias, 'bo-')
        plt.xlabel('Jumlah Cluster (k)')
        plt.ylabel('Inertia')
        plt.title('Elbow Method')
        plt.grid(True)
        
        plt.subplot(1, 2, 2)
        plt.plot(k_range, silhouette_scores, 'ro-')
        plt.xlabel('Jumlah Cluster (k)')
        plt.ylabel('Silhouette Score')
        plt.title('Silhouette Analysis')
        plt.grid(True)
        
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'optimal_clusters.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # Pilih k berdasarkan silhouette score
        best_k = k_range[np.argmax(silhouette_scores)]
        return best_k
    
    def _analyze_similarity(self):
        """Analisis kemiripan antar game"""
        print("🔍 Menganalisis kemiripan game...")
        
        # Normalisasi semua game ke panjang yang sama
        max_length = max(len(game) for game in self.all_games)
        normalized_games = []
        
        for game in self.all_games:
            if len(game) < max_length:
                # Pad dengan nilai terakhir
                padded_game = np.pad(game, (0, max_length - len(game)), mode='edge')
            else:
                padded_game = game[:max_length]
            
            # Normalisasi
            min_val, max_val = np.min(padded_game), np.max(padded_game)
            if max_val != min_val:
                normalized_game = (padded_game - min_val) / (max_val - min_val)
            else:
                normalized_game = np.zeros_like(padded_game)
            
            normalized_games.append(normalized_game)
        
        # Hitung kemiripan menggunakan DTW
        similarity_matrix = np.zeros((len(normalized_games), len(normalized_games)))
        
        for i in range(len(normalized_games)):
            for j in range(i + 1, len(normalized_games)):
                distance, _ = fastdtw(normalized_games[i], normalized_games[j])
                similarity_matrix[i, j] = distance
                similarity_matrix[j, i] = distance
        
        # Simpan matrix kemiripan
        similarity_df = pd.DataFrame(
            similarity_matrix,
            index=self.game_names,
            columns=self.game_names
        )
        similarity_df.to_csv(os.path.join(OUTPUT_DIR, 'matrix_kemiripan.csv'))
        
        # Temukan game yang paling mirip
        most_similar_pairs = []
        for i in range(len(normalized_games)):
            for j in range(i + 1, len(normalized_games)):
                most_similar_pairs.append({
                    'game1': self.game_names[i],
                    'game2': self.game_names[j],
                    'similarity': similarity_matrix[i, j]
                })
        
        most_similar_pairs.sort(key=lambda x: x['similarity'])
        
        with open(os.path.join(OUTPUT_DIR, 'game_terdekat.txt'), 'w', encoding='utf-8') as f:
            f.write("GAME YANG PALING MIRIP:\n")
            f.write("=" * 30 + "\n\n")
            for i, pair in enumerate(most_similar_pairs[:10]):
                f.write(f"{i+1}. {pair['game1']} <-> {pair['game2']}\n")
                f.write(f"   Kemiripan: {pair['similarity']:.4f}\n\n")
    
    def _analyze_rug_patterns(self):
        """Analisis pola rug pull"""
        print("💥 Menganalisis pola rug pull...")
        
        rug_analysis = []
        
        for i, values in enumerate(self.all_games):
            # Cari titik puncak
            peak_idx = np.argmax(values)
            peak_value = values[peak_idx]
            
            # Analisis setelah puncak
            values_after_peak = values[peak_idx:]
            if len(values_after_peak) > 1:
                min_after_peak = np.min(values_after_peak)
                drop_amount = peak_value - min_after_peak
                drop_percentage = (drop_amount / peak_value) * 100
                
                # Analisis sebelum puncak
                values_before_peak = values[:peak_idx]
                if len(values_before_peak) > 0:
                    rise_speed = (peak_value - values_before_peak[0]) / len(values_before_peak)
                    consistency = np.std(np.diff(values_before_peak)) if len(values_before_peak) > 1 else 0
                else:
                    rise_speed = 0
                    consistency = 0
                
                rug_analysis.append({
                    'game_name': self.game_names[i],
                    'peak_value': peak_value,
                    'peak_position': peak_idx / len(values),
                    'drop_amount': drop_amount,
                    'drop_percentage': drop_percentage,
                    'rise_speed': rise_speed,
                    'consistency': consistency,
                    'data_before_peak': len(values_before_peak),
                    'data_after_peak': len(values_after_peak),
                    'total_length': len(values)
                })
        
        rug_df = pd.DataFrame(rug_analysis)
        rug_df.to_csv(os.path.join(OUTPUT_DIR, 'analisis_rug_pull.csv'), index=False)
        
        # Statistik rug pull
        with open(os.path.join(OUTPUT_DIR, 'statistik_rug_pull.txt'), 'w', encoding='utf-8') as f:
            f.write("STATISTIK RUG PULL:\n")
            f.write("=" * 20 + "\n\n")
            f.write(f"Rata-rata penurunan setelah puncak: {rug_df['drop_percentage'].mean():.2f}%\n")
            f.write(f"Penurunan terbesar: {rug_df['drop_percentage'].max():.2f}%\n")
            f.write(f"Penurunan terkecil: {rug_df['drop_percentage'].min():.2f}%\n")
            f.write(f"Rata-rata kecepatan kenaikan: {rug_df['rise_speed'].mean():.4f}\n")
            f.write(f"Rata-rata konsistensi sebelum puncak: {rug_df['consistency'].mean():.4f}\n")
            f.write(f"Rata-rata posisi puncak: {rug_df['peak_position'].mean():.2f}\n")
    
    def _create_visualizations(self):
        """Buat visualisasi komprehensif"""
        print("📈 Membuat visualisasi...")
        
        # 1. Distribusi fitur utama
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        features_to_plot = ['length', 'volatility', 'trend_slope', 'peak_density', 'pos_change_ratio', 'drop_percentage']
        
        for i, feature in enumerate(features_to_plot):
            if feature in self.features_df.columns:
                row, col = i // 3, i % 3
                axes[row, col].hist(self.features_df[feature].dropna(), bins=15, alpha=0.7, edgecolor='black')
                axes[row, col].set_title(f'Distribusi {feature}')
                axes[row, col].set_xlabel(feature)
                axes[row, col].set_ylabel('Frekuensi')
                axes[row, col].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'distribusi_fitur.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Scatter plot fitur penting
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # Volatilitas vs Trend
        axes[0, 0].scatter(self.features_df['volatility'], self.features_df['trend_slope'], alpha=0.6)
        axes[0, 0].set_xlabel('Volatilitas')
        axes[0, 0].set_ylabel('Trend Slope')
        axes[0, 0].set_title('Volatilitas vs Trend')
        axes[0, 0].grid(True, alpha=0.3)
        
        # Panjang vs Peak Density
        axes[0, 1].scatter(self.features_df['length'], self.features_df['peak_density'], alpha=0.6)
        axes[0, 1].set_xlabel('Panjang Game')
        axes[0, 1].set_ylabel('Densitas Puncak')
        axes[0, 1].set_title('Panjang vs Densitas Puncak')
        axes[0, 1].grid(True, alpha=0.3)
        
        # Rise Speed vs Drop Percentage
        if 'rise_speed' in self.features_df.columns and 'drop_percentage' in self.features_df.columns:
            axes[1, 0].scatter(self.features_df['rise_speed'], self.features_df['drop_percentage'], alpha=0.6)
            axes[1, 0].set_xlabel('Kecepatan Kenaikan')
            axes[1, 0].set_ylabel('Persentase Penurunan')
            axes[1, 0].set_title('Kecepatan Kenaikan vs Penurunan')
            axes[1, 0].grid(True, alpha=0.3)
        
        # Positive vs Negative Changes
        axes[1, 1].scatter(self.features_df['pos_change_ratio'], self.features_df['neg_change_ratio'], alpha=0.6)
        axes[1, 1].set_xlabel('Rasio Perubahan Positif')
        axes[1, 1].set_ylabel('Rasio Perubahan Negatif')
        axes[1, 1].set_title('Rasio Perubahan Positif vs Negatif')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'scatter_plots.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. Contoh game dari setiap cluster
        if 'cluster' in self.features_df.columns:
            n_clusters = self.features_df['cluster'].nunique()
            fig, axes = plt.subplots(n_clusters, 1, figsize=(15, 4 * n_clusters))
            
            for cluster_id in range(n_clusters):
                cluster_games = self.features_df[self.features_df['cluster'] == cluster_id]
                if len(cluster_games) > 0:
                    # Ambil game pertama dari cluster
                    game_name = cluster_games.iloc[0]['game_name']
                    game_idx = self.game_names.index(game_name)
                    game_values = self.all_games[game_idx]
                    
                    axes[cluster_id].plot(game_values, linewidth=2)
                    axes[cluster_id].set_title(f'Cluster {cluster_id} - {game_name} (Panjang: {len(game_values)})')
                    axes[cluster_id].set_xlabel('Data Point')
                    axes[cluster_id].set_ylabel('Nilai Grafik')
                    axes[cluster_id].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, 'contoh_per_cluster.png'), dpi=300, bbox_inches='tight')
            plt.close()
        
        # 4. Heatmap korelasi
        numeric_cols = self.features_df.select_dtypes(include=[np.number]).columns
        correlation_matrix = self.features_df[numeric_cols].corr()
        
        plt.figure(figsize=(12, 10))
        sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0, 
                   square=True, fmt='.2f', cbar_kws={'shrink': 0.8})
        plt.title('Korelasi Antar Fitur')
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'heatmap_korelasi.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _save_results(self):
        """Simpan semua hasil analisis"""
        print("💾 Menyimpan hasil analisis...")
        
        # Simpan DataFrame fitur
        self.features_df.to_csv(os.path.join(OUTPUT_DIR, 'semua_fitur_game_dengan_prediksi.csv'), index=False)
        
        # Buat laporan ringkasan
        with open(os.path.join(OUTPUT_DIR, 'laporan_ringkasan.txt'), 'w', encoding='utf-8') as f:
            f.write("LAPORAN ANALISIS KOMPREHENSIF GAME GRAFIK\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Tanggal Analisis: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Game Dianalisis: {len(self.all_games)}\n\n")
            
            f.write("STATISTIK UMUM:\n")
            f.write("-" * 20 + "\n")
            f.write(f"Rata-rata panjang game: {self.features_df['length'].mean():.1f} data point\n")
            f.write(f"Rata-rata volatilitas: {self.features_df['volatility'].mean():.4f}\n")
            f.write(f"Rata-rata trend slope: {self.features_df['trend_slope'].mean():.4f}\n")
            f.write(f"Rata-rata densitas puncak: {self.features_df['peak_density'].mean():.4f}\n\n")
            
            if 'cluster' in self.features_df.columns:
                f.write("ANALISIS CLUSTER:\n")
                f.write("-" * 20 + "\n")
                cluster_counts = self.features_df['cluster'].value_counts().sort_index()
                for cluster_id, count in cluster_counts.items():
                    f.write(f"Cluster {cluster_id}: {count} game\n")
                f.write("\n")
            
            f.write("REKOMENDASI:\n")
            f.write("-" * 20 + "\n")
            f.write("1. Analisis pola rug pull untuk mengidentifikasi sinyal jual\n")
            f.write("2. Gunakan clustering untuk mengelompokkan game berdasarkan karakteristik\n")
            f.write("3. Monitor volatilitas dan trend untuk prediksi pergerakan\n")
            f.write("4. Perhatikan rasio perubahan positif/negatif untuk momentum\n")
            f.write("5. Analisis kemiripan untuk menemukan pola yang berulang\n")

def main():
    print("🎮 ANALISIS KOMPREHENSIF GAME GRAFIK")
    print("=" * 50)
    
    analyzer = ComprehensiveGameAnalyzer()
    
    # Load data
    num_games = analyzer.load_all_games()
    
    if num_games == 0:
        print("❌ Tidak ada data game yang ditemukan!")
        return
    
    # Analisis komprehensif
    analyzer.analyze_all_games()
    
    print(f"\n🎉 Analisis selesai! Hasil tersimpan di folder '{OUTPUT_DIR}'")
    print("\nFile yang dihasilkan:")
    print("- semua_fitur_game_dengan_prediksi.csv: Semua fitur yang diekstrak")
    print("- analisis_cluster.csv: Hasil clustering")
    print("- analisis_rug_pull.csv: Analisis pola rug pull")
    print("- matrix_kemiripan.csv: Matrix kemiripan antar game")
    print("- laporan_ringkasan.txt: Laporan lengkap")
    print("- *.png: Visualisasi berbagai aspek data")

if __name__ == "__main__":
    main() 