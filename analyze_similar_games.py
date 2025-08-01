import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.spatial.distance import euclidean
from fastdtw import fastdtw
from sklearn.preprocessing import StandardScaler
from scipy.signal import find_peaks
import os
from datetime import datetime
from collections import defaultdict

def load_all_games():
    """Memuat semua data game dari folder game_data"""
    game_data_dir = "game_data"
    all_games = []
    game_names = []
    
    for filename in os.listdir(game_data_dir):
        if filename.endswith(".parquet"):
            file_path = os.path.join(game_data_dir, filename)
            try:
                df = pd.read_parquet(file_path)
                all_games.append(df['Nilai Grafik'].values)
                game_names.append(filename)
            except Exception as e:
                print(f"Error membaca file {filename}: {e}")
    
    return all_games, game_names

def normalize_sequence(sequence):
    """Normalisasi sequence agar bisa dibandingkan"""
    return (sequence - np.mean(sequence)) / np.std(sequence)

def analyze_peaks(sequence):
    """Analisis titik tertinggi dalam sequence"""
    peaks, properties = find_peaks(sequence, distance=5, prominence=0.5)
    
    if len(peaks) > 0:
        # Urutkan puncak berdasarkan nilai
        peak_values = sequence[peaks]
        sorted_indices = np.argsort(peak_values)[::-1]
        sorted_peaks = peaks[sorted_indices]
        sorted_values = peak_values[sorted_indices]
        
        # Ambil 3 titik tertinggi
        top_3_peaks = sorted_peaks[:3] if len(sorted_peaks) >= 3 else sorted_peaks
        top_3_values = sorted_values[:3] if len(sorted_values) >= 3 else sorted_values
        
        return {
            'peak_indices': top_3_peaks,
            'peak_values': top_3_values,
            'num_peaks': len(peaks)
        }
    return {
        'peak_indices': np.array([]),
        'peak_values': np.array([]),
        'num_peaks': 0
    }

def calculate_similarity(game1, game2):
    """Hitung kemiripan antara dua game menggunakan DTW dan analisis statistik"""
    try:
        # Normalisasi kedua sequence
        norm1 = normalize_sequence(game1)
        norm2 = normalize_sequence(game2)
        
        # Pastikan sequence 1-D dan dalam tipe float
        norm1 = np.asarray(norm1, dtype=np.float64).flatten()
        norm2 = np.asarray(norm2, dtype=np.float64).flatten()
        
        # Handle kasus jika salah satu sequence kosong atau terlalu pendek
        if len(norm1) == 0 or len(norm2) == 0:
            return 0, None, None
        
        # Hitung DTW distance
        # print(f"Shape norm1: {norm1.shape}, Shape norm2: {norm2.shape}") # Debugging line
        distance, _ = fastdtw(norm1, norm2, dist=euclidean)
        
        # Analisis statistik
        stats1 = {
            'mean': np.mean(game1),
            'std': np.std(game1),
            'max': np.max(game1),
            'min': np.min(game1),
            'peaks': analyze_peaks(game1)
        }
        
        stats2 = {
            'mean': np.mean(game2),
            'std': np.std(game2),
            'max': np.max(game2),
            'min': np.min(game2),
            'peaks': analyze_peaks(game2)
        }
        
        # Hitung perbedaan statistik
        stat_diff = abs(stats1['mean'] - stats2['mean']) + \
                    abs(stats1['std'] - stats2['std']) + \
                    abs(stats1['max'] - stats2['max']) + \
                    abs(stats1['min'] - stats2['min'])
        
        # Hitung perbedaan jumlah puncak
        peak_diff = abs(stats1['peaks']['num_peaks'] - stats2['peaks']['num_peaks'])
        
        # Gabungkan semua metrik (DTW distance lebih diutamakan)
        # Normalisasi stat_diff dan peak_diff agar skalanya sebanding dengan distance
        similarity_score = 1 / (1 + distance + (stat_diff / 100) + (peak_diff / 10))
        
        return similarity_score, stats1, stats2
    except Exception as e:
        # print(f"Error dalam calculate_similarity: {e}") # Debugging line
        return 0, None, None

def find_similar_games(all_games, game_names, threshold=0.65): # Menurunkan threshold
    """Temukan game-game yang mirip"""
    similar_groups = []
    processed = set()
    
    for i, (game1, name1) in enumerate(zip(all_games, game_names)):
        if name1 in processed:
            continue
            
        current_group_members = []
        current_group_members.append({
            'name': name1,
            'similarity': 1.0, # Game itu sendiri memiliki kemiripan 1.0
            'stats': {
                'mean': np.mean(game1),
                'std': np.std(game1),
                'max': np.max(game1),
                'min': np.min(game1),
                'peaks': analyze_peaks(game1)
            },
            'values': game1
        })

        for j, (game2, name2) in enumerate(zip(all_games, game_names)):
            if i != j and name2 not in processed:
                similarity, stats1, stats2 = calculate_similarity(game1, game2)
                if similarity >= threshold:
                    current_group_members.append({
                        'name': name2,
                        'similarity': similarity,
                        'stats': stats2,
                        'values': game2
                    })
        
        if len(current_group_members) > 1: # Hanya tambahkan jika ada game lain yang mirip
            similar_groups.append(current_group_members)
            for game_member in current_group_members:
                processed.add(game_member['name'])
    
    return similar_groups

def plot_similar_games(group, output_dir):
    """Plot game-game yang mirip (menampilkan seluruh pola)"""
    try:
        base_game_info = group[0] # Game pertama di grup adalah base game
        base_game_values = base_game_info['values']
        base_game_name = base_game_info['name']

        # Pisahkan base game dari similar games lainnya
        other_similar_games = group[1:]

        plt.figure(figsize=(15, 8))
        
        # Plot base game
        plt.plot(base_game_values, label=f"Base Game: {base_game_name} (Akhir: {base_game_values[-1]:.2f})", color='blue', linewidth=2)
        
        # Plot similar games
        for game in other_similar_games:
            plt.plot(game['values'], label=f"{game['name']} (Akhir: {game['values'][-1]:.2f}, Kemiripan: {game['similarity']:.3f})", alpha=0.7)
            
        plt.title(f"Pola Mirip (Base Game: {base_game_name})")
        plt.xlabel("Index")
        plt.ylabel("Nilai Grafik")
        plt.legend()
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        # Simpan plot
        output_filename = f"similar_patterns_group_{base_game_name.replace('.parquet', '')}.png"
        output_path = os.path.join(output_dir, output_filename)
        plt.savefig(output_path)
        plt.close()
        print(f"Plot disimpan sebagai {output_path}")
    except Exception as e:
        print(f"Error dalam plot_similar_games: {e}")

def main():
    # Buat folder output
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"analisis_game_mirip_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    print("Memuat data game...")
    all_games, game_names = load_all_games()
    print(f"Total game yang dimuat: {len(all_games)}")
    
    print("\nMencari game-game yang mirip...")
    # Menyesuaikan threshold untuk menemukan lebih banyak kemiripan
    similar_groups = find_similar_games(all_games, game_names, threshold=0.65) # Sesuaikan threshold jika perlu
    
    print(f"\nDitemukan {len(similar_groups)} kelompok game yang mirip:")
    total_similar_games_found = 0
    for i, group in enumerate(similar_groups, 1):
        base_game_info = group[0]
        other_similar_games = group[1:]
        total_similar_games_found += len(other_similar_games)

        print(f"\nKelompok {i}:")
        print(f"Base Game: {base_game_info['name']}")
        print(f"Jumlah game mirip dalam kelompok ini: {len(other_similar_games)}")
        for game in other_similar_games:
            print(f"- {game['name']} (Kemiripan: {game['similarity']:.3f})")
        
        # Plot game-game yang mirip
        plot_similar_games(group, output_dir)
    
    print(f"\nTotal game yang memiliki kemiripan (termasuk base game dalam kelompok): {total_similar_games_found + len(similar_groups)}")
    print(f"Semua hasil analisis telah disimpan di folder: {output_dir}")

if __name__ == "__main__":
    main() 