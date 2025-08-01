import sys
import os
import time
import json

# Add current directory to path
sys.path.append(os.getcwd())

# Import the monitor
from realtime_prediction_monitor import RealtimePredictionMonitor

def run_monitor(account_name, debug_port, target_url):
    """Run monitor for specific account"""
    print(f"🎮 Starting monitoring for {account_name} (Port: {debug_port})")
    
    # Create monitor instance
    debugger_url = f"http://localhost:{debug_port}"
    monitor = RealtimePredictionMonitor(debugger_url)
    
    try:
        # Connect to Chrome
        monitor.connect()
        print(f"✅ Connected to Chrome for {account_name}")
        
        # Start network listener
        monitor.start_network_events_listener()
        print(f"✅ Network listener started for {account_name}")
        
        # Navigate to target URL
        monitor.navigate_to_url(target_url)
        print(f"✅ Navigated to target URL for {account_name}")
        
        # Enable network tracking
        monitor.send_command("Network.enable")
        print(f"✅ Network tracking enabled for {account_name}")
        
        print(f"🎯 {account_name} monitoring active!")
        print(f"   Debug port: {debug_port}")
        print(f"   Target URL: {target_url[:50]}...")
        
        # Keep running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print(f"🛑 {account_name} monitoring stopped by user")
    except Exception as e:
        print(f"❌ {account_name} monitoring error: {e}")
    finally:
        monitor.close()
        print(f"👋 {account_name} monitoring finished")

def main():
    """Main function to run monitor based on command line arguments"""
    if len(sys.argv) != 4:
        print("Usage: python simple_monitor.py <account_name> <debug_port> <target_url>")
        print("Example: python simple_monitor.py Muhfid 9222 'https://tg.rewardsninja.com/...'")
        return
    
    account_name = sys.argv[1]
    debug_port = int(sys.argv[2])
    target_url = sys.argv[3]
    
    run_monitor(account_name, debug_port, target_url)

if __name__ == "__main__":
    main() 
 