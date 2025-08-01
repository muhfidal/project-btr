import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import os
from datetime import datetime
import matplotlib.pyplot as plt

# Konfigurasi
GAME_DATA_DIR = "game_data"
PATTERN_DIR = "pattern_analysis"
POINTS_BEFORE_PEAK = 10  # Jumlah titik yang diambil sebelum puncak
SIMILARITY_THRESHOLD = 0.95  # Threshold untuk mendeteksi pola mirip
NUM_CLUSTERS = 5  # Jumlah cluster untuk KMeans

def extract_before_peak_patterns():
    """Mengekstrak pola 10 titik sebelum puncak dari semua game"""
    patterns = []
    pattern_files = []
    
    print("🔍 Mengekstrak pola sebelum puncak...")
    
    for filename in os.listdir(GAME_DATA_DIR):
        if filename.endswith('.parquet'):
            try:
                file_path = os.path.join(GAME_DATA_DIR, filename)
                df = pd.read_parquet(file_path)
                
                # Debug: tampilkan kolom yang tersedia
                print(f"\nFile: {filename}")
                print(f"Kolom yang tersedia: {df.columns.tolist()}")
                
                # Rename kolom jika perlu
                if 'Nilai Grafik' in df.columns:
                    df = df.rename(columns={'Nilai Grafik': 'graph_value'})
                elif 'graph_value' not in df.columns:
                    print(f"❌ Kolom 'graph_value' atau 'Nilai Grafik' tidak ditemukan")
                    continue
                
                # Cari titik puncak
                peak_idx = df['graph_value'].idxmax()
                
                # Ambil 10 titik sebelum puncak
                if peak_idx >= POINTS_BEFORE_PEAK:
                    before_peak = df.iloc[peak_idx-POINTS_BEFORE_PEAK:peak_idx]['graph_value'].values
                    patterns.append(before_peak)
                    pattern_files.append(filename)
                    print(f"✓ {filename}: Ditemukan pola sebelum puncak")
                else:
                    print(f"⚠️ {filename}: Terlalu sedikit titik sebelum puncak")
                    
            except Exception as e:
                print(f"❌ {filename}: Error - {str(e)}")
    
    return np.array(patterns), pattern_files

def cluster_patterns(patterns):
    """Mengelompokkan pola menggunakan KMeans"""
    print("\n📊 Mengelompokkan pola menggunakan KMeans...")
    
    # Normalisasi pola
    patterns_normalized = (patterns - patterns.mean(axis=1, keepdims=True)) / patterns.std(axis=1, keepdims=True)
    
    # KMeans clustering
    kmeans = KMeans(n_clusters=NUM_CLUSTERS, random_state=42)
    clusters = kmeans.fit_predict(patterns_normalized)
    
    return clusters, patterns_normalized

def analyze_patterns(patterns, pattern_files, clusters):
    """Menganalisis dan menyimpan hasil clustering"""
    if not os.path.exists(PATTERN_DIR):
        os.makedirs(PATTERN_DIR)
    
    # Buat DataFrame untuk hasil
    results = []
    for i, (pattern, filename, cluster) in enumerate(zip(patterns, pattern_files, clusters)):
        results.append({
            'file': filename,
            'cluster': cluster,
            'pattern': pattern.tolist(),
            'mean': pattern.mean(),
            'std': pattern.std(),
            'min': pattern.min(),
            'max': pattern.max()
        })
    
    # Simpan hasil ke CSV
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_df = pd.DataFrame(results)
    results_df.to_csv(os.path.join(PATTERN_DIR, f'pattern_analysis_{timestamp}.csv'), index=False)
    
    # Visualisasi pola per cluster
    plt.figure(figsize=(15, 10))
    for cluster in range(NUM_CLUSTERS):
        cluster_patterns = patterns[clusters == cluster]
        plt.subplot(NUM_CLUSTERS, 1, cluster + 1)
        for pattern in cluster_patterns:
            plt.plot(pattern, alpha=0.3)
        plt.title(f'Cluster {cluster + 1} - {len(cluster_patterns)} pola')
        plt.grid(True)
    
    plt.tight_layout()
    plt.savefig(os.path.join(PATTERN_DIR, f'pattern_clusters_{timestamp}.png'))
    plt.close()
    
    return results_df

def create_pattern_matcher(patterns_normalized):
    """Membuat fungsi untuk mencocokkan pola baru dengan pola yang ada"""
    def match_pattern(new_pattern):
        # Normalisasi pola baru
        new_pattern_normalized = (new_pattern - new_pattern.mean()) / new_pattern.std()
        
        # Hitung similarity dengan semua pola yang ada
        similarities = cosine_similarity([new_pattern_normalized], patterns_normalized)[0]
        
        # Cari pola yang paling mirip
        max_similarity = similarities.max()
        if max_similarity > SIMILARITY_THRESHOLD:
            return True, max_similarity
        return False, max_similarity
    
    return match_pattern

def detect_peak_points(data):
    """Deteksi titik puncak dalam data"""
    peaks = []
    for i in range(1, len(data)-1):
        if data[i] > data[i-1] and data[i] > data[i+1]:
            peaks.append(i)
    return peaks

def analyze_peak_patterns(data):
    """Analisis pola puncak untuk menentukan waktu sell yang optimal"""
    peaks = detect_peak_points(data)
    if not peaks:
        return None
    
    # Analisis karakteristik puncak
    peak_values = [data[i] for i in peaks]
    max_peak = max(peak_values)
    max_peak_idx = peaks[peak_values.index(max_peak)]
    
    # Hitung penurunan setelah puncak
    if max_peak_idx < len(data) - 1:
        drop_after_peak = data[max_peak_idx] - min(data[max_peak_idx:])
    else:
        drop_after_peak = 0
        
    return {
        'max_peak_value': max_peak,
        'max_peak_index': max_peak_idx,
        'drop_after_peak': drop_after_peak,
        'suggested_sell_index': max_peak_idx - 1  # Sell sebelum puncak
    }

def analyze_game_data(file_path):
    """Analisis data game untuk menemukan pola dan titik sell optimal"""
    try:
        # Baca data
        df = pd.read_parquet(file_path)
        values = df['graph_value'].values
        
        # Analisis pola puncak
        peak_analysis = analyze_peak_patterns(values)
        
        if peak_analysis:
            return {
                'file': os.path.basename(file_path),
                'max_value': max(values),
                'peak_value': peak_analysis['max_peak_value'],
                'suggested_sell_value': values[peak_analysis['suggested_sell_index']],
                'drop_after_peak': peak_analysis['drop_after_peak'],
                'pattern': values.tolist()
            }
        return None
        
    except Exception as e:
        print(f"Error analyzing {file_path}: {str(e)}")
        return None

def analyze_rug_pattern(file_path):
    """Analisis pola rug pull dalam game"""
    try:
        # Baca data
        if file_path.endswith('.json'):
            df = pd.read_json(file_path)
            values = df['Nilai Grafik'].values
        else:
            df = pd.read_parquet(file_path)
            values = df['Nilai Grafik'].values
        
        # Cari titik tertinggi sebelum rug
        max_value = max(values)
        max_index = np.where(values == max_value)[0][0]
        
        # Analisis penurunan setelah titik tertinggi
        values_after_peak = values[max_index:]
        min_after_peak = min(values_after_peak)
        drop_percentage = ((max_value - min_after_peak) / max_value) * 100
        
        # Analisis pola sebelum puncak
        values_before_peak = values[:max_index]
        if len(values_before_peak) > 0:
            # Hitung kecepatan kenaikan
            rise_speed = (max_value - values_before_peak[0]) / len(values_before_peak)
            
            # Hitung konsistensi kenaikan
            rises = np.diff(values_before_peak)
            consistency = np.std(rises) if len(rises) > 0 else 0
            
            # Hitung jumlah fluktuasi sebelum puncak
            fluctuations = sum(1 for i in range(1, len(values_before_peak)) 
                             if values_before_peak[i] < values_before_peak[i-1])
        else:
            rise_speed = 0
            consistency = 0
            fluctuations = 0
        
        # Analisis pola setelah puncak
        values_after_peak = values[max_index:]
        if len(values_after_peak) > 0:
            # Hitung kecepatan penurunan
            drop_speed = (max_value - min_after_peak) / len(values_after_peak)
            
            # Hitung konsistensi penurunan
            drops = np.diff(values_after_peak)
            drop_consistency = np.std(drops) if len(drops) > 0 else 0
        else:
            drop_speed = 0
            drop_consistency = 0
        
        return {
            'file': os.path.basename(file_path),
            'highest_value': max_value,
            'highest_index': max_index,
            'drop_after_peak': max_value - min_after_peak,
            'drop_percentage': drop_percentage,
            'data_before_rug': len(values) - max_index - 1,
            'rise_speed': rise_speed,
            'rise_consistency': consistency,
            'fluctuations_before_peak': fluctuations,
            'drop_speed': drop_speed,
            'drop_consistency': drop_consistency,
            'full_pattern': values.tolist(),
            'pattern_before_peak': (values_before_peak[-100:].tolist() if len(values_before_peak) > 100 else values_before_peak.tolist())
        }
        
    except Exception as e:
        print(f"Error analyzing {file_path}: {str(e)}")
        return None

def main():
    print("🎮 Memulai analisis pola Beat the Rug...")
    
    # Buat direktori untuk hasil analisis
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"rug_analysis_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    # Analisis semua file game
    game_files = [f for f in os.listdir() if f.startswith('game_data_') and (f.endswith('.json') or f.endswith('.parquet'))]
    results = []
    
    for file in game_files:
        analysis = analyze_rug_pattern(file)
        if analysis:
            results.append(analysis)
    
    # Simpan hasil analisis
    if results:
        df_results = pd.DataFrame(results)
        output_file = os.path.join(output_dir, f"rug_analysis_{timestamp}.csv")
        df_results.to_csv(output_file, index=False)
        print(f"\nHasil analisis disimpan di: {output_file}")
        
        # Simpan pola menuju puncak
        df_patterns_before_peak = df_results[['file', 'highest_value', 'highest_index', 'pattern_before_peak']]
        patterns_output_file = os.path.join(output_dir, f"pola_menuju_puncak_{timestamp}.csv")
        df_patterns_before_peak.to_csv(patterns_output_file, index=False)
        print(f"Pola menuju puncak disimpan di: {patterns_output_file}")
        
        # Tampilkan statistik umum
        print("\nStatistik Analisis Rug Pull:")
        print(f"Rata-rata nilai tertinggi: {df_results['highest_value'].mean():.2f}")
        print(f"Rata-rata penurunan setelah puncak: {df_results['drop_after_peak'].mean():.2f}")
        print(f"Rata-rata persentase penurunan: {df_results['drop_percentage'].mean():.2f}%")
        print(f"Rata-rata data sebelum rug pull: {df_results['data_before_rug'].mean():.1f}")
        
        # Tampilkan statistik pola
        print("\nAnalisis Pola Kenaikan:")
        print(f"Rata-rata kecepatan kenaikan: {df_results['rise_speed'].mean():.2f} per data")
        print(f"Rata-rata konsistensi kenaikan: {df_results['rise_consistency'].mean():.2f}")
        print(f"Rata-rata fluktuasi sebelum puncak: {df_results['fluctuations_before_peak'].mean():.1f}")
        
        print("\nAnalisis Pola Penurunan:")
        print(f"Rata-rata kecepatan penurunan: {df_results['drop_speed'].mean():.2f} per data")
        print(f"Rata-rata konsistensi penurunan: {df_results['drop_consistency'].mean():.2f}")
        
        # Tampilkan contoh pola terbaik dan terburuk
        best_pattern = df_results.loc[df_results['highest_value'].idxmax()]
        worst_pattern = df_results.loc[df_results['drop_percentage'].idxmax()]
        
        print("\nContoh Pola Terbaik (Nilai Tertinggi):")
        print(f"File: {best_pattern['file']}")
        print(f"Nilai tertinggi: {best_pattern['highest_value']:.2f}")
        print(f"Kecepatan kenaikan: {best_pattern['rise_speed']:.2f}")
        print(f"Pola nilai: {best_pattern['full_pattern']}")
        
        print("\nContoh Pola Terburuk (Penurunan Terbesar):")
        print(f"File: {worst_pattern['file']}")
        print(f"Nilai tertinggi: {worst_pattern['highest_value']:.2f}")
        print(f"Persentase penurunan: {worst_pattern['drop_percentage']:.2f}%")
        print(f"Pola nilai: {worst_pattern['full_pattern']}")

if __name__ == "__main__":
    main() 