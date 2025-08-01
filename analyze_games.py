import pandas as pd
import os
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
from datetime import datetime
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from scipy.signal import find_peaks
from sklearn.metrics import silhouette_score

def create_output_dirs():
    # Buat folder utama untuk output
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"analisis_game_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    # Buat subfolder untuk setiap jenis analisis
    subdirs = {
        'ringkasan': os.path.join(output_dir, 'ringkasan'),
    }
    
    # Buat folder ringkasan
    os.makedirs(subdirs['ringkasan'], exist_ok=True)
    
    # Buat folder untuk setiap kelompok pola
    for i in range(1, 6):
        pattern_dir = os.path.join(output_dir, f'kelompok_pola_{i}')
        os.makedirs(pattern_dir, exist_ok=True)
        subdirs[f'kelompok_pola_{i}'] = pattern_dir
    
    return output_dir, subdirs

def load_all_games():
    game_data_dir = "game_data"
    all_games = []
    game_names = []
    all_dfs = []
    
    for filename in os.listdir(game_data_dir):
        if filename.endswith(".parquet"):
            file_path = os.path.join(game_data_dir, filename)
            try:
                df = pd.read_parquet(file_path)
                all_games.append(df['Nilai Grafik'].values)
                game_names.append(filename)
                all_dfs.append(df)
            except Exception as e:
                print(f"Error membaca file {filename}: {e}")
    
    return all_games, game_names, all_dfs

def normalize_sequence(sequence):
    # Normalisasi sequence agar bisa dibandingkan
    return (sequence - np.mean(sequence)) / np.std(sequence)

def extract_pattern_features(sequence):
    """Ekstrak fitur-fitur dari pola grafik"""
    # Normalisasi sequence
    norm_seq = normalize_sequence(sequence)
    
    # Hitung statistik dasar
    mean = np.mean(norm_seq)
    std = np.std(norm_seq)
    
    # Hitung perubahan nilai
    changes = np.diff(norm_seq)
    positive_changes = np.sum(changes > 0)
    negative_changes = np.sum(changes < 0)
    
    # Hitung panjang sequence
    length = len(sequence)
    
    return np.array([mean, std, positive_changes/length, negative_changes/length])

def analyze_peak_points(sequence):
    """Menganalisis 3 titik tertinggi dalam sequence"""
    # Temukan puncak
    peaks, properties = find_peaks(sequence, distance=5, prominence=0.5)
    
    if len(peaks) > 0:
        # Urutkan puncak berdasarkan nilai
        peak_values = sequence[peaks]
        sorted_indices = np.argsort(peak_values)[::-1]  # Urutkan dari tertinggi ke terendah
        sorted_peaks = peaks[sorted_indices]
        sorted_values = peak_values[sorted_indices]
        
        # Ambil 3 titik tertinggi
        top_3_peaks = sorted_peaks[:3] if len(sorted_peaks) >= 3 else sorted_peaks
        top_3_values = sorted_values[:3] if len(sorted_values) >= 3 else sorted_values
        
        # Hitung posisi relatif
        sequence_length = len(sequence)
        top_3_positions = [peak / sequence_length for peak in top_3_peaks]
        
        return {
            'peak_indices': sorted_peaks,
            'peak_values': sorted_values,
            'num_peaks': len(peaks),
            'top_3_indices': top_3_peaks,
            'top_3_values': top_3_values,
            'top_3_positions': top_3_positions,
            'sequence_length': sequence_length
        }
    else:
        return {
            'peak_indices': np.array([]),
            'peak_values': np.array([]),
            'num_peaks': 0,
            'top_3_indices': np.array([]),
            'top_3_values': np.array([]),
            'top_3_positions': [],
            'sequence_length': len(sequence)
        }

def analyze_pattern_groups(all_games, game_names, n_clusters=5):
    """Menganalisis dan mengelompokkan pola-pola game"""
    # Ekstrak fitur untuk setiap game
    features = np.array([extract_pattern_features(game) for game in all_games])
    
    # Normalisasi fitur
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    # Clustering menggunakan KMeans
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    clusters = kmeans.fit_predict(features_scaled)
    
    # Kelompokkan game berdasarkan cluster
    pattern_groups = defaultdict(list)
    for i, cluster_id in enumerate(clusters):
        # Analisis titik tertinggi
        peak_analysis = analyze_peak_points(all_games[i])
        
        pattern_groups[cluster_id].append({
            'name': game_names[i],
            'values': all_games[i],
            'features': features[i],
            'peak_analysis': peak_analysis
        })
    
    return pattern_groups, kmeans.cluster_centers_

def plot_pattern_groups(pattern_groups, cluster_centers, output_dir):
    """Visualisasi kelompok pola"""
    # Plot untuk setiap kelompok
    for cluster_id, games in pattern_groups.items():
        # Buat folder untuk kelompok ini jika belum ada
        group_dir = os.path.join(output_dir, f'kelompok_pola_{cluster_id + 1}')
        os.makedirs(group_dir, exist_ok=True)
        
        # Plot semua game dalam kelompok
        plt.figure(figsize=(15, 8))
        for game in games:
            plt.plot(game['values'], alpha=0.5, label=game['name'])
            
            # Tandai 3 titik tertinggi
            if game['peak_analysis']['num_peaks'] > 0:
                for i, (peak_idx, peak_val) in enumerate(zip(
                    game['peak_analysis']['top_3_indices'],
                    game['peak_analysis']['top_3_values']
                )):
                    color = 'ro' if i == 0 else 'go' if i == 1 else 'bo'
                    plt.plot(peak_idx, peak_val, color, markersize=4)
        
        plt.title(f"Kelompok Pola {cluster_id + 1} ({len(games)} game)")
        plt.xlabel("Index")
        plt.ylabel("Nilai Grafik")
        plt.legend(fontsize=6)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        # Simpan grafik utama
        output_path = os.path.join(group_dir, f'pattern_group_{cluster_id + 1}.png')
        plt.savefig(output_path)
        plt.close()
        print(f"Grafik kelompok pola {cluster_id + 1} disimpan sebagai {output_path}")
        
        # Plot analisis titik tertinggi
        plt.figure(figsize=(15, 12))
        
        # Kumpulkan data titik tertinggi
        peak_positions = [[], [], []]  # Untuk 3 titik tertinggi
        peak_values = [[], [], []]     # Untuk 3 titik tertinggi
        
        for game in games:
            if game['peak_analysis']['num_peaks'] > 0:
                for i, (pos, val) in enumerate(zip(
                    game['peak_analysis']['top_3_positions'],
                    game['peak_analysis']['top_3_values']
                )):
                    if i < 3:  # Pastikan hanya 3 titik tertinggi
                        peak_positions[i].append(pos)
                        peak_values[i].append(val)
        
        # Plot untuk setiap titik tertinggi
        for i in range(3):
            if peak_positions[i]:
                # Plot histogram posisi
                plt.subplot(3, 2, i*2 + 1)
                plt.hist(peak_positions[i], bins=20, alpha=0.7, color=['r', 'g', 'b'][i])
                plt.title(f"Distribusi Posisi Titik Tertinggi #{i+1} - Kelompok {cluster_id + 1}")
                plt.xlabel("Posisi Relatif")
                plt.ylabel("Jumlah Game")
                plt.grid(True, linestyle='--', alpha=0.7)
                
                # Plot histogram nilai
                plt.subplot(3, 2, i*2 + 2)
                plt.hist(peak_values[i], bins=20, alpha=0.7, color=['r', 'g', 'b'][i])
                plt.title(f"Distribusi Nilai Titik Tertinggi #{i+1} - Kelompok {cluster_id + 1}")
                plt.xlabel("Nilai")
                plt.ylabel("Jumlah Game")
                plt.grid(True, linestyle='--', alpha=0.7)
        
        plt.tight_layout()
        
        # Simpan grafik analisis titik tertinggi
        output_path = os.path.join(group_dir, f'peak_analysis_group_{cluster_id + 1}.png')
        plt.savefig(output_path)
        plt.close()
        print(f"Grafik analisis titik tertinggi kelompok {cluster_id + 1} disimpan sebagai {output_path}")
        
        # Plot beberapa contoh game individual
        for i, game in enumerate(games[:5]):  # Ambil 5 game pertama sebagai contoh
            plt.figure(figsize=(12, 6))
            plt.plot(game['values'], 'b-', label='Nilai Grafik')
            
            # Tandai titik tertinggi
            if game['peak_analysis']['num_peaks'] > 0:
                for j, (peak_idx, peak_val) in enumerate(zip(
                    game['peak_analysis']['top_3_indices'],
                    game['peak_analysis']['top_3_values']
                )):
                    color = 'ro' if j == 0 else 'go' if j == 1 else 'bo'
                    plt.plot(peak_idx, peak_val, color, markersize=6, label=f'Titik Tertinggi #{j+1}')
            
            plt.title(f"Contoh Game {i+1} - Kelompok Pola {cluster_id + 1}")
            plt.xlabel("Index")
            plt.ylabel("Nilai Grafik")
            plt.legend()
            plt.grid(True, linestyle='--', alpha=0.7)
            plt.tight_layout()
            
            # Simpan grafik contoh game
            output_path = os.path.join(group_dir, f'contoh_game_{i+1}.png')
            plt.savefig(output_path)
            plt.close()
            print(f"Grafik contoh game {i+1} kelompok {cluster_id + 1} disimpan sebagai {output_path}")

def save_pattern_analysis(pattern_groups, output_dir):
    """Simpan analisis pola ke file teks"""
    report_path = os.path.join(output_dir, 'ringkasan', 'analisis_pola.txt')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("ANALISIS POLA GAME\n")
        f.write("=" * 50 + "\n\n")
        
        total_games = sum(len(games) for games in pattern_groups.values())
        f.write(f"Total game yang dianalisis: {total_games}\n")
        f.write(f"Jumlah kelompok pola: {len(pattern_groups)}\n\n")
        
        for cluster_id, games in pattern_groups.items():
            f.write(f"\nKelompok Pola {cluster_id + 1} ({len(games)} game):\n")
            f.write("-" * 50 + "\n")
            
            # Analisis titik tertinggi untuk kelompok ini
            peak_positions = [[], [], []]  # Untuk 3 titik tertinggi
            peak_values = [[], [], []]     # Untuk 3 titik tertinggi
            
            for game in games:
                if game['peak_analysis']['num_peaks'] > 0:
                    for i, (pos, val) in enumerate(zip(
                        game['peak_analysis']['top_3_positions'],
                        game['peak_analysis']['top_3_values']
                    )):
                        if i < 3:  # Pastikan hanya 3 titik tertinggi
                            peak_positions[i].append(pos)
                            peak_values[i].append(val)
            
            # Tulis analisis untuk setiap titik tertinggi
            for i in range(3):
                if peak_positions[i]:
                    f.write(f"\nAnalisis Titik Tertinggi #{i+1}:\n")
                    f.write(f"  Rata-rata posisi: {np.mean(peak_positions[i]):.2f}\n")
                    f.write(f"  Rata-rata nilai: {np.mean(peak_values[i]):.2f}\n")
                    f.write(f"  Nilai tertinggi: {np.max(peak_values[i]):.2f}\n")
                    f.write(f"  Nilai terendah: {np.min(peak_values[i]):.2f}\n")
                    
                    # Analisis peluang sell
                    early_peaks = sum(1 for pos in peak_positions[i] if pos < 0.33)
                    mid_peaks = sum(1 for pos in peak_positions[i] if 0.33 <= pos <= 0.66)
                    late_peaks = sum(1 for pos in peak_positions[i] if pos > 0.66)
                    
                    f.write(f"  Distribusi Posisi:\n")
                    f.write(f"    Awal (0-33%): {early_peaks} game ({early_peaks/len(peak_positions[i])*100:.1f}%)\n")
                    f.write(f"    Tengah (33-66%): {mid_peaks} game ({mid_peaks/len(peak_positions[i])*100:.1f}%)\n")
                    f.write(f"    Akhir (66-100%): {late_peaks} game ({late_peaks/len(peak_positions[i])*100:.1f}%)\n")
            
            f.write("\nDetail Game:\n")
            for game in games:
                f.write(f"\nGame: {game['name']}\n")
                f.write(f"  Rata-rata: {game['features'][0]:.2f}\n")
                f.write(f"  Standar Deviasi: {game['features'][1]:.2f}\n")
                f.write(f"  Proporsi Perubahan Positif: {game['features'][2]:.2f}\n")
                f.write(f"  Proporsi Perubahan Negatif: {game['features'][3]:.2f}\n")
                if game['peak_analysis']['num_peaks'] > 0:
                    f.write(f"  Jumlah Puncak: {game['peak_analysis']['num_peaks']}\n")
                    for i, (pos, val) in enumerate(zip(
                        game['peak_analysis']['top_3_positions'],
                        game['peak_analysis']['top_3_values']
                    )):
                        if i < 3:
                            f.write(f"  Titik Tertinggi #{i+1}:\n")
                            f.write(f"    Posisi: {pos:.2f}\n")
                            f.write(f"    Nilai: {val:.2f}\n")
    
    print(f"\nLaporan analisis pola disimpan sebagai {report_path}")

def detect_pattern_and_sell_signals(sequence, kmeans_model, scaler, pattern_groups):
    """Deteksi pola dan berikan sinyal sell berdasarkan analisis real-time"""
    # Ekstrak fitur dari sequence
    features = extract_pattern_features(sequence)
    features_scaled = scaler.transform(features.reshape(1, -1))
    
    # Prediksi kelompok pola
    cluster_id = kmeans_model.predict(features_scaled)[0]
    
    # Analisis titik tertinggi
    peak_analysis = analyze_peak_points(sequence)
    
    # Dapatkan karakteristik kelompok pola ini
    group_games = pattern_groups[cluster_id]
    
    # Analisis distribusi titik tertinggi untuk kelompok ini
    peak_positions = [[], [], []]
    for game in group_games:
        if game['peak_analysis']['num_peaks'] > 0:
            for i, pos in enumerate(game['peak_analysis']['top_3_positions']):
                if i < 3:
                    peak_positions[i].append(pos)
    
    # Hitung probabilitas titik tertinggi di setiap bagian
    sell_signals = []
    current_position = len(sequence) / 100  # Posisi relatif saat ini
    
    for i in range(3):
        if peak_positions[i]:
            early_peaks = sum(1 for pos in peak_positions[i] if pos < 0.33)
            mid_peaks = sum(1 for pos in peak_positions[i] if 0.33 <= pos <= 0.66)
            late_peaks = sum(1 for pos in peak_positions[i] if pos > 0.66)
            
            total_peaks = len(peak_positions[i])
            early_prob = early_peaks / total_peaks
            mid_prob = mid_peaks / total_peaks
            late_prob = late_peaks / total_peaks
            
            # Berikan sinyal berdasarkan probabilitas dan posisi saat ini
            if current_position < 0.33 and early_prob > 0.5:
                sell_signals.append({
                    'type': f'Titik Tertinggi #{i+1}',
                    'confidence': early_prob,
                    'position': 'Awal',
                    'message': f"Peluang tinggi titik tertinggi #{i+1} di awal game"
                })
            elif 0.33 <= current_position <= 0.66 and mid_prob > 0.5:
                sell_signals.append({
                    'type': f'Titik Tertinggi #{i+1}',
                    'confidence': mid_prob,
                    'position': 'Tengah',
                    'message': f"Peluang tinggi titik tertinggi #{i+1} di tengah game"
                })
            elif current_position > 0.66 and late_prob > 0.5:
                sell_signals.append({
                    'type': f'Titik Tertinggi #{i+1}',
                    'confidence': late_prob,
                    'position': 'Akhir',
                    'message': f"Peluang tinggi titik tertinggi #{i+1} di akhir game"
                })
    
    return {
        'pattern_group': cluster_id + 1,
        'sell_signals': sell_signals,
        'current_position': current_position,
        'peak_analysis': peak_analysis
    }

def analyze_real_time_game(game_sequence, kmeans_model, scaler, pattern_groups):
    """Analisis game secara real-time dan berikan rekomendasi"""
    result = detect_pattern_and_sell_signals(game_sequence, kmeans_model, scaler, pattern_groups)
    
    print(f"\nAnalisis Game Real-time:")
    print(f"Kelompok Pola: {result['pattern_group']}")
    print(f"Posisi Saat Ini: {result['current_position']*100:.1f}% dari durasi game")
    
    if result['sell_signals']:
        print("\nSinyal Sell yang Terdeteksi:")
        for signal in result['sell_signals']:
            print(f"- {signal['message']} (Confidence: {signal['confidence']*100:.1f}%)")
    else:
        print("\nBelum ada sinyal sell yang terdeteksi")
    
    return result

def analyze_optimal_clusters(all_games):
    print("\nAnalisis jumlah cluster optimal (berdasarkan kemiripan pola)...")
    features = np.array([extract_pattern_features(game) for game in all_games])
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    inertia = []
    silhouette = []
    K = range(2, 11)
    for k in K:
        kmeans = KMeans(n_clusters=k, random_state=42)
        labels = kmeans.fit_predict(features_scaled)
        inertia.append(kmeans.inertia_)
        silhouette.append(silhouette_score(features_scaled, labels))
    
    # Plot Elbow
    plt.figure(figsize=(10,5))
    plt.plot(K, inertia, 'bx-')
    plt.xlabel('Jumlah Cluster (k)')
    plt.ylabel('Inertia')
    plt.title('Elbow Method untuk Menentukan k Optimal')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig('elbow_method.png')
    plt.close()
    print('Grafik Elbow Method disimpan sebagai elbow_method.png')
    
    # Plot Silhouette
    plt.figure(figsize=(10,5))
    plt.plot(K, silhouette, 'go-')
    plt.xlabel('Jumlah Cluster (k)')
    plt.ylabel('Silhouette Score')
    plt.title('Silhouette Score untuk Menentukan k Optimal')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig('silhouette_score.png')
    plt.close()
    print('Grafik Silhouette Score disimpan sebagai silhouette_score.png')
    
    # Cari k dengan silhouette score tertinggi
    best_k = K[np.argmax(silhouette)]
    print(f'Jumlah cluster optimal menurut Silhouette Score: {best_k}')
    return best_k

def main():
    print("Membuat folder output...")
    output_dir, subdirs = create_output_dirs()
    
    print("\nMemuat data game...")
    all_games, game_names, all_dfs = load_all_games()
    print(f"Total game yang dimuat: {len(all_games)}")
    
    # Analisis jumlah cluster optimal
    best_k = analyze_optimal_clusters(all_games)
    print(f"\nSaran jumlah cluster berdasarkan kemiripan pola: {best_k}\n")
    
    print("\nMenganalisis pola-pola game...")
    pattern_groups, cluster_centers = analyze_pattern_groups(all_games, game_names, n_clusters=5)
    
    # Simpan model untuk analisis real-time
    features = np.array([extract_pattern_features(game) for game in all_games])
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    kmeans = KMeans(n_clusters=5, random_state=42)
    kmeans.fit(features_scaled)
    
    print(f"\nDitemukan {len(pattern_groups)} kelompok pola:")
    for cluster_id, games in pattern_groups.items():
        print(f"\nKelompok Pola {cluster_id + 1}: {len(games)} game")
    
    print("\nMembuat visualisasi kelompok pola...")
    plot_pattern_groups(pattern_groups, cluster_centers, output_dir)
    
    print("\nMenyimpan analisis pola...")
    save_pattern_analysis(pattern_groups, output_dir)
    
    # Contoh analisis real-time untuk game pertama
    print("\nContoh Analisis Real-time:")
    analyze_real_time_game(all_games[0], kmeans, scaler, pattern_groups)
    
    print(f"\nSemua hasil analisis telah disimpan di folder: {output_dir}")

if __name__ == "__main__":
    main() 