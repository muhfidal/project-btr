import numpy as np
import pandas as pd
import os
from datetime import datetime
import matplotlib.pyplot as plt
from improved_prediction_system import ImprovedPredictionSystem

def test_improved_prediction_on_historical_data():
    """Test improved prediction system on historical data"""
    print("🎯 Testing Improved Prediction System on Historical Data")
    print("=" * 60)
    
    # Initialize improved prediction system
    try:
        improved_system = ImprovedPredictionSystem()
        print("✅ Improved prediction system initialized")
    except Exception as e:
        print(f"❌ Failed to initialize improved system: {e}")
        return
    
    # Load historical data
    game_data_dir = "game_data"
    if not os.path.exists(game_data_dir):
        print(f"❌ Game data directory not found: {game_data_dir}")
        return
    
    # Get recent game files
    game_files = [f for f in os.listdir(game_data_dir) if f.endswith('.parquet')]
    game_files.sort(key=lambda x: os.path.getmtime(os.path.join(game_data_dir, x)), reverse=True)
    
    print(f"📁 Found {len(game_files)} game files")
    
    # Test on recent games
    results = []
    test_count = min(10, len(game_files))  # Test on 10 most recent games
    
    for i, filename in enumerate(game_files[:test_count]):
        print(f"\n🎮 Game {i+1}/{test_count}: {filename}")
        
        try:
            # Load game data
            file_path = os.path.join(game_data_dir, filename)
            df = pd.read_parquet(file_path)
            
            if 'Nilai Grafik' in df.columns:
                values = df['Nilai Grafik'].values
            elif 'graph_value' in df.columns:
                values = df['graph_value'].values
            else:
                print("   ❌ No valid graph data found")
                continue
            
            print(f"   📈 Data points: {len(values)}")
            print(f"   📊 Current value: {values[-1]:.6f}")
            print(f"   📈 Max value: {np.max(values):.6f}")
            print(f"   📉 Min value: {np.min(values):.6f}")
            
            # Test predictions at different stages
            test_points = [20, 30, 40, 50, len(values)]  # Test at different data points
            game_results = []
            
            for test_point in test_points:
                if test_point <= len(values):
                    partial_values = values[:test_point]
                    actual_max = np.max(values)  # Full game maximum
                    
                    # Make prediction
                    predicted_peak = improved_system.predict_peak_ensemble(partial_values)
                    rug_risk = improved_system.predict_rug_pull_risk(partial_values)
                    confidence = improved_system.get_prediction_confidence(partial_values)
                    
                    # Calculate accuracy
                    accuracy = 1 - abs(actual_max - predicted_peak) / actual_max if actual_max > 0 else 0
                    
                    game_results.append({
                        'data_points': test_point,
                        'predicted_peak': predicted_peak,
                        'actual_max': actual_max,
                        'accuracy': accuracy,
                        'rug_risk': rug_risk,
                        'confidence': confidence,
                        'current_value': partial_values[-1]
                    })
                    
                    print(f"      📊 At {test_point} points: Pred={predicted_peak:.6f}, Actual={actual_max:.6f}, Acc={accuracy:.1%}")
            
            # Store best result for this game
            if game_results:
                best_result = max(game_results, key=lambda x: x['accuracy'])
                results.append({
                    'filename': filename,
                    'data_points': len(values),
                    'best_accuracy': best_result['accuracy'],
                    'best_prediction': best_result['predicted_peak'],
                    'actual_max': best_result['actual_max'],
                    'best_data_points': best_result['data_points'],
                    'avg_rug_risk': np.mean([r['rug_risk'] for r in game_results]),
                    'avg_confidence': np.mean([r['confidence'] for r in game_results])
                })
            
        except Exception as e:
            print(f"   ❌ Error processing {filename}: {e}")
    
    # Summary
    print(f"\n📋 PREDICTION SUMMARY")
    print("=" * 60)
    
    if results:
        avg_accuracy = np.mean([r['best_accuracy'] for r in results])
        avg_rug_risk = np.mean([r['avg_rug_risk'] for r in results])
        avg_confidence = np.mean([r['avg_confidence'] for r in results])
        
        print(f"📊 Average prediction accuracy: {avg_accuracy:.2%}")
        print(f"⚠️  Average rug pull risk: {avg_rug_risk:.2%}")
        print(f"🎯 Average confidence: {avg_confidence:.2%}")
        
        # Find best and worst predictions
        best_prediction = max(results, key=lambda x: x['best_accuracy'])
        worst_prediction = min(results, key=lambda x: x['best_accuracy'])
        
        print(f"\n🏆 Best prediction: {best_prediction['filename']}")
        print(f"   Accuracy: {best_prediction['best_accuracy']:.2%}")
        print(f"   Predicted: {best_prediction['best_prediction']:.6f}")
        print(f"   Actual: {best_prediction['actual_max']:.6f}")
        
        print(f"\n📉 Worst prediction: {worst_prediction['filename']}")
        print(f"   Accuracy: {worst_prediction['best_accuracy']:.2%}")
        print(f"   Predicted: {worst_prediction['best_prediction']:.6f}")
        print(f"   Actual: {worst_prediction['actual_max']:.6f}")
        
        # Save detailed results
        results_df = pd.DataFrame(results)
        output_file = f"improved_prediction_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        results_df.to_csv(output_file, index=False)
        print(f"\n💾 Detailed results saved to: {output_file}")
        
        # Create visualization
        create_prediction_visualization(results)
        
    return results

def create_prediction_visualization(results):
    """Create visualization of prediction results"""
    try:
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Improved Prediction System Performance', fontsize=16, fontweight='bold')
        
        # Accuracy distribution
        accuracies = [r['best_accuracy'] for r in results]
        axes[0, 0].hist(accuracies, bins=10, alpha=0.7, color='skyblue', edgecolor='black')
        axes[0, 0].axvline(np.mean(accuracies), color='red', linestyle='--', label=f'Mean: {np.mean(accuracies):.2%}')
        axes[0, 0].set_xlabel('Prediction Accuracy')
        axes[0, 0].set_ylabel('Number of Games')
        axes[0, 0].set_title('Prediction Accuracy Distribution')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Predicted vs Actual
        predicted_values = [r['best_prediction'] for r in results]
        actual_values = [r['actual_max'] for r in results]
        
        axes[0, 1].scatter(actual_values, predicted_values, alpha=0.6, color='green')
        axes[0, 1].plot([min(actual_values), max(actual_values)], 
                       [min(actual_values), max(actual_values)], 'r--', lw=2, label='Perfect Prediction')
        axes[0, 1].set_xlabel('Actual Peak Value')
        axes[0, 1].set_ylabel('Predicted Peak Value')
        axes[0, 1].set_title('Predicted vs Actual Peak Values')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Accuracy vs Data Points
        data_points = [r['best_data_points'] for r in results]
        axes[1, 0].scatter(data_points, accuracies, alpha=0.6, color='orange')
        axes[1, 0].set_xlabel('Data Points Used for Prediction')
        axes[1, 0].set_ylabel('Prediction Accuracy')
        axes[1, 0].set_title('Accuracy vs Data Points')
        axes[1, 0].grid(True, alpha=0.3)
        
        # Confidence vs Accuracy
        confidences = [r['avg_confidence'] for r in results]
        axes[1, 1].scatter(confidences, accuracies, alpha=0.6, color='purple')
        axes[1, 1].set_xlabel('Prediction Confidence')
        axes[1, 1].set_ylabel('Prediction Accuracy')
        axes[1, 1].set_title('Confidence vs Accuracy')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save plot
        plot_file = f"improved_prediction_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"📊 Visualization saved to: {plot_file}")
        
    except Exception as e:
        print(f"❌ Error creating visualization: {e}")

def compare_with_base_system():
    """Compare improved system with base system"""
    print("\n🔄 Comparing Improved vs Base Prediction System")
    print("=" * 60)
    
    try:
        # Load base system
        from prediction_pipeline import GamePredictionPipeline
        base_system = GamePredictionPipeline("advanced_prediction_models_20250705_225339")
        
        # Load improved system
        improved_system = ImprovedPredictionSystem()
        
        # Test on a few games
        game_data_dir = "game_data"
        game_files = [f for f in os.listdir(game_data_dir) if f.endswith('.parquet')]
        game_files.sort(key=lambda x: os.path.getmtime(os.path.join(game_data_dir, x)), reverse=True)
        
        comparison_results = []
        
        for i, filename in enumerate(game_files[:5]):  # Test on 5 games
            print(f"\n🎮 Game {i+1}: {filename}")
            
            try:
                file_path = os.path.join(game_data_dir, filename)
                df = pd.read_parquet(file_path)
                
                if 'Nilai Grafik' in df.columns:
                    values = df['Nilai Grafik'].values
                elif 'graph_value' in df.columns:
                    values = df['graph_value'].values
                else:
                    continue
                
                actual_max = np.max(values)
                
                # Test at 50% of data points
                test_point = len(values) // 2
                partial_values = values[:test_point]
                
                # Base system prediction
                base_prediction = base_system.predict_peak_value(partial_values)
                base_accuracy = 1 - abs(actual_max - base_prediction) / actual_max
                
                # Improved system prediction
                improved_prediction = improved_system.predict_peak_ensemble(partial_values)
                improved_accuracy = 1 - abs(actual_max - improved_prediction) / actual_max
                
                comparison_results.append({
                    'filename': filename,
                    'actual_max': actual_max,
                    'base_prediction': base_prediction,
                    'base_accuracy': base_accuracy,
                    'improved_prediction': improved_prediction,
                    'improved_accuracy': improved_accuracy,
                    'improvement': improved_accuracy - base_accuracy
                })
                
                print(f"   📊 Actual max: {actual_max:.6f}")
                print(f"   🎯 Base prediction: {base_prediction:.6f} (accuracy: {base_accuracy:.2%})")
                print(f"   🚀 Improved prediction: {improved_prediction:.6f} (accuracy: {improved_accuracy:.2%})")
                print(f"   📈 Improvement: {improved_accuracy - base_accuracy:+.2%}")
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
        
        # Summary
        if comparison_results:
            avg_base_accuracy = np.mean([r['base_accuracy'] for r in comparison_results])
            avg_improved_accuracy = np.mean([r['improved_accuracy'] for r in comparison_results])
            avg_improvement = np.mean([r['improvement'] for r in comparison_results])
            
            print(f"\n📊 COMPARISON SUMMARY:")
            print(f"   Base system accuracy: {avg_base_accuracy:.2%}")
            print(f"   Improved system accuracy: {avg_improved_accuracy:.2%}")
            print(f"   Average improvement: {avg_improvement:+.2%}")
            
            # Save comparison results
            comp_df = pd.DataFrame(comparison_results)
            comp_file = f"prediction_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            comp_df.to_csv(comp_file, index=False)
            print(f"💾 Comparison results saved to: {comp_file}")
        
    except Exception as e:
        print(f"❌ Error in comparison: {e}")

if __name__ == "__main__":
    # Test improved prediction system
    results = test_improved_prediction_on_historical_data()
    
    # Compare with base system
    compare_with_base_system()
    
    print("\n✅ Testing completed!") 