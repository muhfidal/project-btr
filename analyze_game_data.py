import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
from fastdtw import fastdtw
from sklearn.cluster import KMeans

GAME_DATA_DIR = "game_data"
OUTPUT_DIR = "analysis_results"

def load_all_game_data():
    all_games = []
    game_files = []

    for filename in os.listdir(GAME_DATA_DIR):
        if filename.endswith('.parquet'):
            df = pd.read_parquet(os.path.join(GAME_DATA_DIR, filename))
            if 'Nilai Grafik' in df.columns and 'ID/Counter' in df.columns:
                df = df.rename(columns={'Nilai Grafik': 'graph_value', 'ID/Counter': 'counter_or_id'})
            if 'graph_value' in df.columns and 'counter_or_id' in df.columns:
                all_games.append(df)
                game_files.append(filename)
            else:
                print(f"⚠️ File '{filename}' dilewati karena tidak punya kolom 'graph_value' atau 'counter_or_id'")
    return all_games, game_files

def analyze_game_statistics(all_games, game_files):
    stats = []
    for df, fname in zip(all_games, game_files):
        stats.append({
            'file': fname,
            'total_points': len(df),
            'min_value': df['graph_value'].min(),
            'max_value': df['graph_value'].max(),
            'mean_value': df['graph_value'].mean(),
            'std_value': df['graph_value'].std(),
            'start_counter': df['counter_or_id'].iloc[0],
            'end_counter': df['counter_or_id'].iloc[-1]
        })
    return pd.DataFrame(stats)

def plot_game_graphs(all_games, game_files):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for i, (df, fname) in enumerate(zip(all_games, game_files)):
        plt.figure(figsize=(15, 5))
        plt.plot(df['counter_or_id'], df['graph_value'], label=f'{fname}')
        plt.title(f'{fname} - {len(df)} titik data')
        plt.xlabel('Counter/ID')
        plt.ylabel('Nilai Grafik')
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, f"{fname.replace('.parquet', '')}_graph.png"))
        plt.close()

def analyze_similarity(all_games, game_files, threshold=100):
    print(f"\n🔎 Menganalisis kemiripan grafik (menggunakan DTW, threshold {threshold})...")
    os.makedirs(os.path.join(OUTPUT_DIR, "mirip"), exist_ok=True)
    similar_pairs = []

    for i in range(len(all_games)):
        for j in range(i + 1, len(all_games)):
            a = all_games[i]['graph_value'].values
            b = all_games[j]['graph_value'].values
            if abs(len(a) - len(b)) > 50:
                continue
            distance, _ = fastdtw(a, b)
            if distance < threshold:
                similar_pairs.append((game_files[i], game_files[j], distance))

                # Salin grafik ke folder mirip
                for k in [i, j]:
                    df = all_games[k]
                    fname = game_files[k]
                    plt.figure(figsize=(15, 5))
                    plt.plot(df['counter_or_id'], df['graph_value'], label=fname)
                    plt.title(f'{fname}')
                    plt.grid(True)
                    plt.legend()
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, "mirip", f"{fname.replace('.parquet', '')}_graph.png"))
                    plt.close()

    with open(os.path.join(OUTPUT_DIR, "mirip", "similar_graphs.txt"), "w", encoding="utf-8") as f:
        if not similar_pairs:
            f.write("❌ Tidak ditemukan grafik mirip berdasarkan DTW.\n")
        else:
            f.write(f"✅ Ditemukan {len(similar_pairs)} pasang grafik mirip:\n\n")
            for a, b, dist in similar_pairs:
                f.write(f"- {a} ~ {b} (DTW distance = {dist:.2f})\n")

def analyze_peak_patterns(all_games, game_files, window_size=10, n_clusters=3):
    print(f"\n🔍 Menganalisis pola sebelum harga tertinggi ({window_size} titik)...")

    patterns = []
    peaks = []
    valid_files = []

    for df, fname in zip(all_games, game_files):
        y = df['graph_value'].values
        if len(y) <= window_size:
            continue
        idx_max = np.argmax(y)
        if idx_max < window_size:
            continue
        segment = y[idx_max - window_size:idx_max]
        norm_segment = (segment - segment.min()) / (segment.max() - segment.min() + 1e-9)
        patterns.append(norm_segment)
        peaks.append(y[idx_max])
        valid_files.append(fname)

    if len(patterns) < n_clusters:
        print("❌ Data tidak cukup untuk clustering pola.")
        return

    patterns = np.array(patterns)
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    labels = kmeans.fit_predict(patterns)

    output_dir = os.path.join(OUTPUT_DIR, "pola_puncak")
    os.makedirs(output_dir, exist_ok=True)

    with open(os.path.join(output_dir, "pola_ringkasan.txt"), "w", encoding="utf-8") as f:
        f.write("=== RINGKASAN POLA MENUJU PUNCAK ===\n\n")
        for cluster in range(n_clusters):
            cluster_indices = np.where(labels == cluster)[0]
            cluster_patterns = patterns[cluster_indices]
            cluster_peaks = [peaks[i] for i in cluster_indices]
            mean_pattern = cluster_patterns.mean(axis=0)
            f.write(f"Cluster {cluster}:\n")
            f.write(f"  Jumlah game: {len(cluster_patterns)}\n")
            f.write(f"  Rata-rata harga puncak: {np.mean(cluster_peaks):.2f}\n\n")

            plt.figure(figsize=(10, 4))
            for p in cluster_patterns:
                plt.plot(p, alpha=0.2, color='gray')
            plt.plot(mean_pattern, color='red', linewidth=2, label='Rata-rata Pola')
            plt.title(f'Cluster {cluster} - Rata-rata Puncak: {np.mean(cluster_peaks):.2f}')
            plt.xlabel('Langkah sebelum puncak')
            plt.ylabel('Skala Normalisasi')
            plt.legend()
            plt.grid(True)
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, f"cluster_{cluster}.png"))
            plt.close()

    print(f"✅ Pola menuju puncak disimpan di folder: {output_dir}")

def save_analysis_results(stats_df):
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    stats_df.to_csv(os.path.join(OUTPUT_DIR, f'game_statistics_{timestamp}.csv'), index=False)
    summary = {
        'total_games': len(stats_df),
        'avg_points_per_game': stats_df['total_points'].mean(),
        'min_points': stats_df['total_points'].min(),
        'max_points': stats_df['total_points'].max(),
        'avg_min_value': stats_df['min_value'].mean(),
        'avg_max_value': stats_df['max_value'].mean(),
        'avg_mean_value': stats_df['mean_value'].mean()
    }
    with open(os.path.join(OUTPUT_DIR, f'summary_{timestamp}.txt'), 'w', encoding='utf-8') as f:
        f.write("=== RINGKASAN ANALISIS GAME ===\n\n")
        for key, value in summary.items():
            f.write(f"{key}: {value:.2f}\n")

def main():
    print("Memulai analisis data game...")
    all_games, game_files = load_all_game_data()
    print(f"Berhasil memuat {len(all_games)} game")

    print("\nMenganalisis statistik game...")
    stats_df = analyze_game_statistics(all_games, game_files)
    print(f"\nRingkasan Statistik:")
    print(f"Total Game dengan data valid: {len(stats_df)}")
    print(f"Rata-rata titik data per game: {stats_df['total_points'].mean():.2f}")
    print(f"Min-Max titik data: {stats_df['total_points'].min()} - {stats_df['total_points'].max()}")

    print("\nMembuat visualisasi grafik...")
    plot_game_graphs(all_games, game_files)

    analyze_similarity(all_games, game_files)
    analyze_peak_patterns(all_games, game_files)

    print("\nMenyimpan hasil analisis...")
    save_analysis_results(stats_df)
    print(f"\n✅ Analisis selesai! Hasil disimpan di folder '{OUTPUT_DIR}'")

if __name__ == "__main__":
    main()
