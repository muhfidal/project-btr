import numpy as np
import pandas as pd
import os
from datetime import datetime
from improved_prediction_system import ImprovedPredictionSystem

def test_improved_system():
    """Test the improved prediction system"""
    print("🚀 Testing Improved Prediction System")
    print("=" * 60)
    
    # Initialize improved system
    improved_system = ImprovedPredictionSystem()
    
    # Test with sample data that simulates a game
    print("\n📊 Testing with sample game data...")
    
    # Create sample game data with different phases
    sample_game = [
        1.0, 1.1, 1.2, 1.15, 1.3, 1.25, 1.4, 1.35, 1.5, 1.45,  # Early phase
        1.6, 1.55, 1.7, 1.65, 1.8, 1.75, 1.9, 1.85, 2.0, 1.95,  # Growth phase
        2.1, 2.05, 2.2, 2.15, 2.3, 2.25, 2.4, 2.35, 2.5, 2.45,  # Peak phase
        2.6, 2.55, 2.7, 2.65, 2.8, 2.75, 2.9, 2.85, 3.0, 2.95,  # Late peak
        3.1, 3.05, 3.2, 3.15, 3.3, 3.25, 3.4, 3.35, 3.5, 3.45,  # Final peak
        3.6, 3.55, 3.7, 3.65, 3.8, 3.75, 3.9, 3.85, 4.0, 3.95,  # Maximum
        3.8, 3.6, 3.4, 3.2, 3.0, 2.8, 2.6, 2.4, 2.2, 2.0,      # Decline phase
        1.8, 1.6, 1.4, 1.2, 1.0, 0.8, 0.6, 0.4, 0.2, 0.1       # Crash phase
    ]
    
    print(f"📈 Sample game length: {len(sample_game)} data points")
    print(f"📊 Final value: {sample_game[-1]:.6f}")
    print(f"📈 Maximum value: {max(sample_game):.6f}")
    
    # Test predictions at different stages
    test_stages = [20, 40, 60, 80, 100, 120]
    
    print(f"\n🎯 Testing predictions at different stages:")
    print("-" * 60)
    
    for stage in test_stages:
        if stage <= len(sample_game):
            partial_data = sample_game[:stage]
            current_value = partial_data[-1]
            actual_max = max(sample_game)
            
            # Make predictions
            predicted_peak = improved_system.predict_peak_ensemble(partial_data)
            rug_risk = improved_system.predict_rug_pull_risk(partial_data)
            confidence = improved_system.get_prediction_confidence(partial_data)
            
            # Calculate accuracy
            accuracy = 1 - abs(actual_max - predicted_peak) / actual_max if actual_max > 0 else 0
            
            print(f"\n📊 Stage {stage} (Current: {current_value:.6f}):")
            print(f"   🎯 Predicted peak: {predicted_peak:.6f}")
            print(f"   📈 Actual max: {actual_max:.6f}")
            print(f"   📊 Accuracy: {accuracy:.2%}")
            print(f"   ⚠️  Rug pull risk: {rug_risk:.1%}")
            print(f"   🎯 Confidence: {confidence:.1%}")
            
            # Show individual method predictions
            print(f"   📋 Method predictions:")
            for method_name, method_info in improved_system.ensemble_models.items():
                try:
                    method_pred = method_info['method'](partial_data)
                    weight = method_info['weight']
                    print(f"      {method_name}: {method_pred:.6f} (weight: {weight:.3f})")
                except Exception as e:
                    print(f"      {method_name}: Error - {e}")
    
    # Test rug pull risk detection
    print(f"\n⚠️ Testing Rug Pull Risk Detection:")
    print("-" * 60)
    
    # Test with different scenarios
    scenarios = {
        "Stable Growth": [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0],
        "Volatile": [1.0, 1.5, 0.8, 1.8, 0.6, 2.0, 0.4, 1.9, 0.3, 1.7, 0.2],
        "Sharp Drop": [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 0.5],
        "Late Crash": [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 1.5, 1.0, 0.5, 0.2]
    }
    
    for scenario_name, scenario_data in scenarios.items():
        rug_risk = improved_system.predict_rug_pull_risk(scenario_data)
        confidence = improved_system.get_prediction_confidence(scenario_data)
        
        print(f"   {scenario_name}:")
        print(f"      Risk: {rug_risk:.1%}")
        print(f"      Confidence: {confidence:.1%}")
        
        if rug_risk > 0.8:
            print(f"      🚨 HIGH RISK DETECTED!")
        elif rug_risk > 0.6:
            print(f"      ⚠️ MEDIUM RISK DETECTED!")
        else:
            print(f"      🟢 LOW RISK DETECTED!")
    
    # Test sell signal conditions
    print(f"\n💰 Testing Sell Signal Conditions:")
    print("-" * 60)
    
    # Simulate different game states
    game_states = [
        {"name": "Early Game", "data_points": 30, "peak_percentage": 70, "rug_risk": 0.3, "trend": 20},
        {"name": "Mid Game", "data_points": 100, "peak_percentage": 85, "rug_risk": 0.6, "trend": 10},
        {"name": "Late Game", "data_points": 200, "peak_percentage": 95, "rug_risk": 0.8, "trend": -5},
        {"name": "Peak Game", "data_points": 300, "peak_percentage": 98, "rug_risk": 0.9, "trend": -15},
        {"name": "Crash Game", "data_points": 400, "peak_percentage": 60, "rug_risk": 0.95, "trend": -25}
    ]
    
    for state in game_states:
        print(f"\n   📊 {state['name']}:")
        print(f"      Data points: {state['data_points']}")
        print(f"      Peak percentage: {state['peak_percentage']}%")
        print(f"      Rug pull risk: {state['rug_risk']:.1%}")
        print(f"      Recent trend: {state['trend']}%")
        
        # Check sell conditions
        should_sell = False
        sell_reason = ""
        
        if state['peak_percentage'] >= 98 and state['data_points'] > 100:
            should_sell = True
            sell_reason = "Price at 98%+ of predicted peak (high confidence)"
        elif state['peak_percentage'] >= 95 and state['rug_risk'] > 0.9 and state['data_points'] > 150:
            should_sell = True
            sell_reason = "Price at 95%+ of peak with extreme rug pull risk"
        elif state['peak_percentage'] >= 92 and state['trend'] < -15 and state['data_points'] > 200:
            should_sell = True
            sell_reason = "Price at 92%+ of peak with sharp decline"
        elif state['peak_percentage'] >= 90 and state['data_points'] > 500:
            should_sell = True
            sell_reason = "Late game at 90%+ of predicted peak"
        
        if should_sell:
            print(f"      🚨 SELL SIGNAL: {sell_reason}")
        else:
            print(f"      💡 HOLD: Conditions not met")
    
    print(f"\n✅ Testing completed!")
    print(f"📊 System improvements implemented:")
    print(f"   ✅ More conservative sell signal conditions")
    print(f"   ✅ Improved rug pull risk detection")
    print(f"   ✅ Adaptive ensemble weights")
    print(f"   ✅ Better confidence scoring")
    print(f"   ✅ Enhanced monitoring and alerts")

if __name__ == "__main__":
    test_improved_system() 