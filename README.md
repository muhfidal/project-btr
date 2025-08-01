# Real-time Prediction Monitor for Beat The Rug Game

A sophisticated real-time monitoring and prediction system for the Beat The Rug game, featuring machine learning-based predictions, automated trading signals, and multi-account management.

## 🚀 Features

### Core Functionality
- **Real-time Game Monitoring**: Live tracking of game data via WebSocket connections
- **ML-Powered Predictions**: Advanced machine learning models for peak value prediction
- **Automated Trading Signals**: Intelligent sell signal generation with risk assessment
- **Multi-Account Support**: Manage multiple game accounts simultaneously
- **Window Management**: Automated window arrangement for optimal monitoring

### Advanced Features
- **Ensemble Prediction System**: Multiple ML models for improved accuracy
- **Risk Assessment**: Rug pull risk evaluation and alerts
- **Stable Prediction System**: Confidence-based prediction stabilization
- **Auto-Sell Functionality**: Automated sell button clicking with timing optimization
- **Performance Tracking**: Comprehensive logging and analytics

## 📁 Project Structure

```
├── realtime_prediction_monitor.py      # Main monitoring script
├── auto_sell.py                       # Automated selling functionality
├── multi_account_manager.py           # Multi-account management
├── window_manager.py                  # Window arrangement utilities
├── advanced_prediction_models_*/      # ML model directories
├── game_data/                         # Game data storage
├── prediction_results/                # Prediction analytics
└── chrome_data_*/                     # Chrome profiles for different accounts
```

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone <your-repository-url>
   cd <project-directory>
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Chrome with remote debugging**:
   ```bash
   # Start Chrome with remote debugging enabled
   chrome.exe --remote-debugging-port=9222 --user-data-dir="chrome_data"
   ```

## 🎯 Usage

### Basic Monitoring
```bash
python realtime_prediction_monitor.py
```

### Multi-Account Setup
```bash
# Start multiple Chrome instances
start_chrome_three.bat

# Arrange windows automatically
python three_window_arranger.py

# Start monitoring
python multi_account_manager.py
```

### Automated Trading
```bash
# Run with auto-sell enabled
python integrated_monitor_with_auto_sell.py
```

## 🔧 Configuration

### Account Configuration
Edit `account_configs.json` to configure multiple accounts:
```json
{
  "accounts": [
    {
      "name": "account1",
      "chrome_profile": "chrome_data_account1",
      "enabled": true
    }
  ]
}
```

### Window Arrangement
Configure window positions in the respective arranger scripts for optimal monitoring layout.

## 📊 Features in Detail

### Real-time Prediction System
- **Peak Value Prediction**: ML models predict optimal selling points
- **Risk Assessment**: Evaluate rug pull probability
- **Trend Analysis**: Monitor price movements and volatility
- **Confidence Scoring**: Assess prediction reliability

### Automated Trading
- **Signal Generation**: Intelligent sell signal detection
- **Timing Optimization**: Optimal sell timing based on multiple factors
- **Risk Management**: Automatic risk assessment and alerts
- **Performance Tracking**: Track prediction accuracy and profit/loss

### Multi-Account Management
- **Parallel Monitoring**: Monitor multiple accounts simultaneously
- **Window Management**: Automated window arrangement
- **Account Isolation**: Separate Chrome profiles for each account
- **Centralized Control**: Unified monitoring interface

## 🎮 Game Integration

The system integrates with the Beat The Rug game through:
- **WebSocket Monitoring**: Real-time data capture
- **Chrome DevTools Protocol**: Browser automation
- **Image Recognition**: Automated button clicking
- **Data Analysis**: Pattern recognition and prediction

## 📈 Performance Metrics

- **Prediction Accuracy**: Track ML model performance
- **Profit/Loss Tracking**: Monitor trading performance
- **Risk Assessment**: Evaluate trading risk levels
- **Signal Quality**: Assess signal reliability

## 🔒 Security & Privacy

- **Local Data Storage**: All data stored locally
- **Chrome Profile Isolation**: Separate profiles for each account
- **No External APIs**: Self-contained system
- **Configurable Logging**: Control data logging levels

## 🚨 Alerts & Notifications

- **High Risk Alerts**: Rug pull risk warnings
- **Signal Notifications**: Trading signal alerts
- **Performance Alerts**: Accuracy and profit warnings
- **System Alerts**: Technical issue notifications

## 📝 Logging

Comprehensive logging system with:
- **Real-time Monitoring**: Live game data tracking
- **Prediction Logs**: ML model predictions and accuracy
- **Trading Logs**: Sell signals and execution
- **Performance Logs**: System performance metrics

## 🔄 Maintenance

### Model Retraining
```bash
python retrain_lstm_on_failed.py
```

### Data Cleanup
```bash
# Clean old game data
# Clean old prediction results
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is for educational and research purposes. Please ensure compliance with relevant terms of service.

## ⚠️ Disclaimer

This software is provided as-is for educational purposes. Trading involves risk, and past performance does not guarantee future results. Use at your own risk.

## 🆘 Support

For issues and questions:
1. Check the documentation
2. Review existing issues
3. Create a new issue with detailed information

---

**Note**: This system is designed for educational purposes and should be used responsibly in accordance with applicable terms of service and regulations. 