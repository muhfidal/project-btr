import numpy as np
import pandas as pd
import joblib
import os
from datetime import datetime
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

class ImprovedPredictionSystem:
    def __init__(self, model_dir="advanced_prediction_models_20250705_225339"):
        self.model_dir = model_dir
        self.base_pipeline = None
        self.ensemble_models = {}
        self.scalers = {}
        self.feature_names = []
        self.prediction_history = []
        self.accuracy_weights = {}
        
        # Load base pipeline
        self.load_base_pipeline()
        
        # Initialize ensemble methods
        self.initialize_ensemble_methods()
    
    def load_base_pipeline(self):
        """Load the base prediction pipeline"""
        try:
            from prediction_pipeline import GamePredictionPipeline
            self.base_pipeline = GamePredictionPipeline(self.model_dir)
            print("✅ Base prediction pipeline loaded")
        except Exception as e:
            print(f"⚠️ Could not load base pipeline: {e}")
            self.base_pipeline = None
    
    def initialize_ensemble_methods(self):
        """Initialize multiple prediction methods"""
        print("🔧 Initializing ensemble prediction methods...")
        
        # Method 1: Trend Extrapolation
        self.ensemble_models['trend_extrapolation'] = {
            'name': 'Trend Extrapolation',
            'weight': 0.15,
            'method': self.predict_trend_extrapolation,
            'accuracy_history': []
        }
        
        # Method 2: Pattern Matching
        self.ensemble_models['pattern_matching'] = {
            'name': 'Pattern Matching',
            'weight': 0.35,
            'method': self.predict_pattern_matching,
            'accuracy_history': []
        }
        
        # Method 3: Statistical Analysis
        self.ensemble_models['statistical'] = {
            'name': 'Statistical Analysis',
            'weight': 0.25,
            'method': self.predict_statistical,
            'accuracy_history': []
        }
        
        # Method 4: Base ML Model
        self.ensemble_models['ml_model'] = {
            'name': 'ML Model',
            'weight': 0.25,
            'method': self.predict_ml_model,
            'accuracy_history': []
        }
        
        print(f"✅ Initialized {len(self.ensemble_models)} prediction methods with adaptive weights")
    
    def predict_trend_extrapolation(self, values):
        """Predict peak using trend extrapolation"""
        try:
            if len(values) < 10:
                return np.max(values) * 1.1  # Conservative estimate
            
            # Calculate multiple trend lines
            x = np.arange(len(values))
            
            # Linear trend
            linear_slope, linear_intercept = np.polyfit(x, values, 1)
            
            # Polynomial trend (quadratic)
            if len(values) >= 6:
                poly_coeffs = np.polyfit(x, values, 2)
                poly_trend = np.poly1d(poly_coeffs)
            else:
                poly_trend = None
            
            # Exponential trend
            try:
                # Fit exponential: y = a * exp(b * x)
                log_values = np.log(values + 1e-10)  # Add small constant to avoid log(0)
                exp_slope, exp_intercept = np.polyfit(x, log_values, 1)
                exp_trend = lambda x: np.exp(exp_intercept + exp_slope * x)
            except:
                exp_trend = None
            
            # Calculate predictions for different time horizons
            predictions = []
            
            # Linear extrapolation
            future_points = min(50, len(values) // 2)  # Predict up to 50 points or half the current length
            linear_pred = linear_intercept + linear_slope * (len(values) + future_points)
            predictions.append(linear_pred)
            
            # Polynomial extrapolation
            if poly_trend:
                poly_pred = poly_trend(len(values) + future_points)
                predictions.append(poly_pred)
            
            # Exponential extrapolation
            if exp_trend:
                exp_pred = exp_trend(len(values) + future_points)
                predictions.append(exp_pred)
            
            # Use the maximum of all predictions, but with some constraints
            if predictions:
                max_pred = max(predictions)
                current_max = np.max(values)
                
                # Don't predict more than 3x the current maximum
                max_pred = min(max_pred, current_max * 3)
                
                # Don't predict less than current maximum
                max_pred = max(max_pred, current_max * 1.05)
                
                return max_pred
            else:
                return np.max(values) * 1.2
                
        except Exception as e:
            print(f"Error in trend extrapolation: {e}")
            return np.max(values) * 1.1
    
    def predict_pattern_matching(self, values):
        """Predict peak using pattern matching with historical data"""
        try:
            if len(values) < 15:
                return np.max(values) * 1.15
            
            # Load historical data for pattern matching
            game_data_dir = "game_data"
            if not os.path.exists(game_data_dir):
                return np.max(values) * 1.2
            
            # Get current pattern characteristics
            current_pattern = self.extract_pattern_features(values)
            
            # Find similar patterns in historical data
            similar_patterns = []
            
            # Load recent game files
            game_files = [f for f in os.listdir(game_data_dir) if f.endswith('.parquet')]
            game_files.sort(key=lambda x: os.path.getmtime(os.path.join(game_data_dir, x)), reverse=True)
            
            for filename in game_files[:20]:  # Check last 20 games
                try:
                    file_path = os.path.join(game_data_dir, filename)
                    df = pd.read_parquet(file_path)
                    
                    if 'Nilai Grafik' in df.columns:
                        hist_values = df['Nilai Grafik'].values
                    elif 'graph_value' in df.columns:
                        hist_values = df['graph_value'].values
                    else:
                        continue
                    
                    # Only use games with similar length
                    if abs(len(hist_values) - len(values)) <= 10:
                        hist_pattern = self.extract_pattern_features(hist_values)
                        similarity = self.calculate_pattern_similarity(current_pattern, hist_pattern)
                        
                        if similarity > 0.7:  # High similarity threshold
                            similar_patterns.append({
                                'values': hist_values,
                                'similarity': similarity,
                                'max_value': np.max(hist_values)
                            })
                
                except Exception as e:
                    continue
            
            if similar_patterns:
                # Sort by similarity
                similar_patterns.sort(key=lambda x: x['similarity'], reverse=True)
                
                # Calculate weighted prediction based on similar patterns
                total_weight = 0
                weighted_prediction = 0
                
                for pattern in similar_patterns[:5]:  # Top 5 similar patterns
                    weight = pattern['similarity']
                    max_val = pattern['max_value']
                    
                    # Adjust prediction based on current trend
                    current_trend = (values[-1] - values[-10]) / values[-10] if len(values) >= 10 else 0
                    adjusted_max = max_val * (1 + current_trend * 0.5)
                    
                    weighted_prediction += adjusted_max * weight
                    total_weight += weight
                
                if total_weight > 0:
                    final_prediction = weighted_prediction / total_weight
                    return max(final_prediction, np.max(values) * 1.05)
            
            # Fallback: use current trend
            return self.predict_trend_extrapolation(values)
            
        except Exception as e:
            print(f"Error in pattern matching: {e}")
            return np.max(values) * 1.15
    
    def extract_pattern_features(self, values):
        """Extract pattern features for matching"""
        if len(values) < 10:
            return {}
        
        # Basic statistics
        mean_val = np.mean(values)
        std_val = np.std(values)
        max_val = np.max(values)
        min_val = np.min(values)
        
        # Trend features
        x = np.arange(len(values))
        slope, _ = np.polyfit(x, values, 1)
        
        # Volatility features
        changes = np.diff(values)
        volatility = np.std(changes)
        
        # Peak features
        try:
            peaks, _ = find_peaks(values, height=mean_val, distance=3)
            num_peaks = len(peaks)
            peak_density = num_peaks / len(values)
        except:
            num_peaks = 0
            peak_density = 0
        
        # Pattern features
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
        
        return {
            'length': len(values),
            'mean': mean_val,
            'std': std_val,
            'max': max_val,
            'min': min_val,
            'slope': slope,
            'volatility': volatility,
            'num_peaks': num_peaks,
            'peak_density': peak_density,
            'max_consecutive_ups': max_consecutive_ups,
            'max_consecutive_downs': max_consecutive_downs,
            'range': max_val - min_val,
            'current_value': values[-1],
            'value_change_ratio': (values[-1] - values[0]) / values[0] if values[0] != 0 else 0
        }
    
    def calculate_pattern_similarity(self, pattern1, pattern2):
        """Calculate similarity between two patterns"""
        try:
            # Normalize features for comparison
            features = ['mean', 'std', 'slope', 'volatility', 'peak_density', 
                       'max_consecutive_ups', 'max_consecutive_downs', 'value_change_ratio']
            
            similarities = []
            
            for feature in features:
                if feature in pattern1 and feature in pattern2:
                    val1 = pattern1[feature]
                    val2 = pattern2[feature]
                    
                    # Avoid division by zero
                    if abs(val1) < 1e-10 and abs(val2) < 1e-10:
                        similarity = 1.0
                    elif abs(val1) < 1e-10 or abs(val2) < 1e-10:
                        similarity = 0.0
                    else:
                        # Calculate relative difference
                        diff = abs(val1 - val2) / max(abs(val1), abs(val2))
                        similarity = max(0, 1 - diff)
                    
                    similarities.append(similarity)
            
            # Length similarity
            if 'length' in pattern1 and 'length' in pattern2:
                length_diff = abs(pattern1['length'] - pattern2['length']) / max(pattern1['length'], pattern2['length'])
                length_similarity = max(0, 1 - length_diff)
                similarities.append(length_similarity)
            
            return np.mean(similarities) if similarities else 0.0
            
        except Exception as e:
            print(f"Error calculating pattern similarity: {e}")
            return 0.0
    
    def predict_statistical(self, values):
        """Predict peak using statistical analysis"""
        try:
            if len(values) < 10:
                return np.max(values) * 1.1
            
            # Calculate statistical measures
            mean_val = np.mean(values)
            std_val = np.std(values)
            max_so_far = np.max(values)
            current_val = values[-1]
            
            # Calculate percentiles
            p75 = np.percentile(values, 75)
            p90 = np.percentile(values, 90)
            p95 = np.percentile(values, 95)
            
            # Calculate trend strength
            x = np.arange(len(values))
            slope, _ = np.polyfit(x, values, 1)
            trend_strength = abs(slope) / mean_val if mean_val != 0 else 0
            
            # Calculate volatility trend
            if len(values) >= 20:
                recent_volatility = np.std(values[-20:])
                early_volatility = np.std(values[:20])
                volatility_change = recent_volatility / early_volatility if early_volatility != 0 else 1
            else:
                volatility_change = 1
            
            # Predict based on statistical analysis
            if trend_strength > 0.1:  # Strong trend
                # Use trend-based prediction
                prediction = current_val + slope * 20  # Predict 20 points ahead
                prediction = max(prediction, max_so_far * 1.1)
            else:
                # Use percentile-based prediction
                if volatility_change > 1.5:  # Increasing volatility
                    prediction = p95 * 1.2
                elif volatility_change > 1.2:
                    prediction = p90 * 1.1
                else:
                    prediction = p75 * 1.05
            
            # Apply constraints
            prediction = max(prediction, max_so_far * 1.05)  # At least 5% above current max
            prediction = min(prediction, max_so_far * 3)     # At most 3x current max
            
            return prediction
            
        except Exception as e:
            print(f"Error in statistical prediction: {e}")
            return np.max(values) * 1.1
    
    def predict_ml_model(self, values):
        """Predict using the base ML model"""
        try:
            if self.base_pipeline is None:
                return np.max(values) * 1.2
            
            prediction = self.base_pipeline.predict_peak_value(values)
            
            # Apply sanity checks
            current_max = np.max(values)
            if prediction < current_max:
                prediction = current_max * 1.1
            elif prediction > current_max * 5:
                prediction = current_max * 2
            
            return prediction
            
        except Exception as e:
            print(f"Error in ML model prediction: {e}")
            return np.max(values) * 1.2
    
    def predict_peak_ensemble(self, values):
        """Make ensemble prediction using multiple methods"""
        try:
            if len(values) < 10:
                return np.max(values) * 1.1
            
            predictions = {}
            weights = {}
            
            # Get predictions from all methods
            for method_name, method_info in self.ensemble_models.items():
                try:
                    prediction = method_info['method'](values)
                    predictions[method_name] = prediction
                    weights[method_name] = method_info['weight']
                except Exception as e:
                    print(f"Error in {method_name}: {e}")
                    continue
            
            if not predictions:
                return np.max(values) * 1.1
            
            # Calculate weighted average
            total_weight = 0
            weighted_sum = 0
            
            for method_name, prediction in predictions.items():
                weight = weights.get(method_name, 0.25)
                weighted_sum += prediction * weight
                total_weight += weight
            
            if total_weight > 0:
                ensemble_prediction = weighted_sum / total_weight
            else:
                ensemble_prediction = np.mean(list(predictions.values()))
            
            # Apply final constraints
            current_max = np.max(values)
            ensemble_prediction = max(ensemble_prediction, current_max * 1.05)
            ensemble_prediction = min(ensemble_prediction, current_max * 4)
            
            # Store prediction history for accuracy tracking
            self.prediction_history.append({
                'timestamp': datetime.now(),
                'prediction': ensemble_prediction,
                'current_max': current_max,
                'method_predictions': predictions
            })
            
            return ensemble_prediction
            
        except Exception as e:
            print(f"Error in ensemble prediction: {e}")
            return np.max(values) * 1.1
    
    def predict_rug_pull_risk(self, values):
        """Predict rug pull risk using improved analysis"""
        try:
            if len(values) < 10:
                return 0.3  # Low risk for very short data
            
            # Calculate multiple risk factors
            risk_factors = []
            
            # Factor 1: Volatility risk
            volatility = np.std(np.diff(values)) / np.mean(values) if np.mean(values) > 0 else 0
            volatility_risk = min(1.0, volatility * 10)  # Scale volatility to 0-1
            risk_factors.append(volatility_risk)
            
            # Factor 2: Trend reversal risk
            if len(values) >= 20:
                recent_trend = (values[-1] - values[-20]) / values[-20] if values[-20] != 0 else 0
                overall_trend = (values[-1] - values[0]) / values[0] if values[0] != 0 else 0
                trend_reversal = abs(recent_trend - overall_trend) / (abs(overall_trend) + 1e-10)
                trend_risk = min(1.0, trend_reversal * 2)
                risk_factors.append(trend_risk)
            else:
                risk_factors.append(0.3)
            
            # Factor 3: Peak proximity risk
            current_value = values[-1]
            max_so_far = max(values)
            peak_proximity = current_value / max_so_far if max_so_far > 0 else 0
            proximity_risk = 1.0 - peak_proximity  # Higher risk when far from peak
            risk_factors.append(proximity_risk)
            
            # Factor 4: Momentum risk
            if len(values) >= 10:
                recent_momentum = (values[-1] - values[-10]) / values[-10] if values[-10] != 0 else 0
                momentum_risk = max(0, -recent_momentum)  # Higher risk when momentum is negative
                risk_factors.append(momentum_risk)
            else:
                risk_factors.append(0.2)
            
            # Factor 5: Pattern risk (based on historical patterns)
            pattern_risk = self.calculate_pattern_risk(values)
            risk_factors.append(pattern_risk)
            
            # Calculate weighted average risk
            weights = [0.2, 0.25, 0.2, 0.2, 0.15]  # Adjust weights based on importance
            total_risk = sum(r * w for r, w in zip(risk_factors, weights))
            
            # Apply confidence adjustment
            confidence = self.get_prediction_confidence(values)
            adjusted_risk = total_risk * (1.2 - confidence * 0.4)  # Higher confidence = lower risk
            
            return min(1.0, max(0.0, adjusted_risk))
            
        except Exception as e:
            print(f"Error in improved rug pull prediction: {e}")
            return 0.5
    
    def calculate_pattern_risk(self, values):
        """Calculate risk based on pattern analysis"""
        try:
            if len(values) < 20:
                return 0.3
            
            # Analyze recent pattern characteristics
            recent_values = values[-20:]
            
            # Check for sharp drops
            sharp_drops = sum(1 for i in range(1, len(recent_values)) 
                            if recent_values[i] < recent_values[i-1] * 0.9)
            drop_risk = min(1.0, sharp_drops / 10)
            
            # Check for volatility increase
            early_vol = np.std(recent_values[:10]) / np.mean(recent_values[:10])
            late_vol = np.std(recent_values[10:]) / np.mean(recent_values[10:])
            vol_increase = max(0, (late_vol - early_vol) / (early_vol + 1e-10))
            vol_risk = min(1.0, vol_increase * 2)
            
            # Check for trend weakening
            if len(recent_values) >= 10:
                early_trend = (recent_values[9] - recent_values[0]) / recent_values[0]
                late_trend = (recent_values[-1] - recent_values[10]) / recent_values[10]
                trend_weakening = max(0, (early_trend - late_trend) / (abs(early_trend) + 1e-10))
                trend_risk = min(1.0, trend_weakening)
            else:
                trend_risk = 0.3
            
            # Combine pattern risks
            pattern_risk = (drop_risk * 0.4 + vol_risk * 0.3 + trend_risk * 0.3)
            return min(1.0, pattern_risk)
            
        except Exception as e:
            print(f"Error in pattern risk calculation: {e}")
            return 0.3
    
    def update_accuracy_weights(self, actual_peak, predicted_peak):
        """Update method weights based on prediction accuracy"""
        try:
            if len(self.prediction_history) < 5:
                return
            
            # Calculate accuracy for each method
            method_accuracies = {}
            
            for method_name in self.ensemble_models.keys():
                accuracies = []
                
                for hist in self.prediction_history[-10:]:  # Last 10 predictions
                    if method_name in hist['method_predictions']:
                        pred = hist['method_predictions'][method_name]
                        actual = hist['current_max']
                        
                        if actual > 0:
                            accuracy = 1 - abs(pred - actual) / actual
                            accuracies.append(max(0, accuracy))
                
                if accuracies:
                    method_accuracies[method_name] = np.mean(accuracies)
                    # Store accuracy history
                    self.ensemble_models[method_name]['accuracy_history'].append(method_accuracies[method_name])
                    # Keep only last 20 accuracy records
                    if len(self.ensemble_models[method_name]['accuracy_history']) > 20:
                        self.ensemble_models[method_name]['accuracy_history'] = self.ensemble_models[method_name]['accuracy_history'][-20:]
            
            # Update weights based on accuracy with momentum
            if method_accuracies:
                # Calculate momentum (recent performance vs historical)
                for method_name in method_accuracies:
                    if len(self.ensemble_models[method_name]['accuracy_history']) >= 5:
                        recent_accuracy = np.mean(self.ensemble_models[method_name]['accuracy_history'][-5:])
                        historical_accuracy = np.mean(self.ensemble_models[method_name]['accuracy_history'][:-5])
                        momentum = recent_accuracy - historical_accuracy
                        
                        # Adjust weight based on momentum
                        current_weight = self.ensemble_models[method_name]['weight']
                        momentum_adjustment = momentum * 0.1  # Small adjustment
                        new_weight = max(0.05, min(0.5, current_weight + momentum_adjustment))
                        self.ensemble_models[method_name]['weight'] = new_weight
                
                # Normalize weights to sum to 1
                total_weight = sum(self.ensemble_models[method_name]['weight'] for method_name in self.ensemble_models)
                for method_name in self.ensemble_models:
                    self.ensemble_models[method_name]['weight'] /= total_weight
                
                print(f"📊 Updated method weights with momentum:")
                for method_name in self.ensemble_models:
                    print(f"   {method_name}: {self.ensemble_models[method_name]['weight']:.3f}")
            
        except Exception as e:
            print(f"Error updating accuracy weights: {e}")
    
    def get_prediction_confidence(self, values):
        """Get confidence level for the prediction"""
        try:
            if len(values) < 10:
                return 0.3
            
            # Calculate confidence based on data quality
            confidence_factors = []
            
            # Data length factor
            length_factor = min(1.0, len(values) / 50)
            confidence_factors.append(length_factor)
            
            # Trend consistency factor
            if len(values) >= 10:
                recent_trend = (values[-1] - values[-10]) / values[-10]
                overall_trend = (values[-1] - values[0]) / values[0]
                trend_consistency = 1 - abs(recent_trend - overall_trend) / (abs(overall_trend) + 1e-10)
                confidence_factors.append(max(0, trend_consistency))
            
            # Volatility factor (lower volatility = higher confidence)
            volatility = np.std(np.diff(values))
            mean_val = np.mean(values)
            volatility_factor = 1 - min(1, volatility / (mean_val + 1e-10))
            confidence_factors.append(volatility_factor)
            
            # Pattern clarity factor
            try:
                peaks, _ = find_peaks(values, height=np.mean(values), distance=3)
                pattern_clarity = 1 - len(peaks) / len(values)  # Fewer peaks = clearer pattern
                confidence_factors.append(pattern_clarity)
            except:
                confidence_factors.append(0.5)
            
            return np.mean(confidence_factors)
            
        except Exception as e:
            print(f"Error calculating confidence: {e}")
            return 0.5

# Example usage
if __name__ == "__main__":
    # Initialize improved prediction system
    improved_system = ImprovedPredictionSystem()
    
    # Test with sample data
    sample_values = [1.0, 1.1, 1.2, 1.15, 1.3, 1.25, 1.4, 1.35, 1.5, 1.45, 1.6, 1.55, 1.7]
    
    print("🎯 Testing Improved Prediction System")
    print("=" * 50)
    print(f"📊 Sample data: {len(sample_values)} points")
    print(f"📈 Current value: {sample_values[-1]:.6f}")
    print(f"📊 Max so far: {max(sample_values):.6f}")
    
    # Make ensemble prediction
    prediction = improved_system.predict_peak_ensemble(sample_values)
    rug_risk = improved_system.predict_rug_pull_risk(sample_values)
    confidence = improved_system.get_prediction_confidence(sample_values)
    
    print(f"\n🎯 PREDICTIONS:")
    print(f"   Predicted peak: {prediction:.6f}")
    print(f"   Rug pull risk: {rug_risk:.2%}")
    print(f"   Confidence: {confidence:.2%}")
    
    # Show individual method predictions
    print(f"\n📊 Individual Method Predictions:")
    for method_name, method_info in improved_system.ensemble_models.items():
        try:
            method_pred = method_info['method'](sample_values)
            weight = method_info['weight']
            print(f"   {method_name}: {method_pred:.6f} (weight: {weight:.2f})")
        except Exception as e:
            print(f"   {method_name}: Error - {e}") 