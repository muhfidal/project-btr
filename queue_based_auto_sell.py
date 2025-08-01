import subprocess
import time
import sys
import json
import threading
from queue import Queue
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ThreadPoolExecutor

class QueueBasedAutoSell:
    def __init__(self):
        self.drivers = []
        self.accounts = [
            {"name": "Muhfid", "port": 9222},
            {"name": "aqil", "port": 9223},
            {"name": "fhmxxid", "port": 9224}
        ]
        self.sell_queue = Queue()  # Queue for sell signals
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=3)  # Handle 3 accounts simultaneously
        self.processing = False  # Flag to prevent overlapping processing
        
    def connect_to_chrome_instances(self):
        """Connect to all Chrome instances"""
        print("🔗 Connecting to Chrome instances for queue-based auto-sell...")
        
        for account in self.accounts:
            try:
                # Connect to Chrome using CDP
                chrome_options = webdriver.ChromeOptions()
                chrome_options.add_experimental_option("debuggerAddress", f"localhost:{account['port']}")
                
                driver = webdriver.Chrome(options=chrome_options)
                self.drivers.append(driver)
                
                print(f"✅ Connected to {account['name']} (Port {account['port']})")
                
            except Exception as e:
                print(f"❌ Failed to connect to {account['name']}: {e}")
        
        print(f"Connected to {len(self.drivers)} Chrome instances")
    
    def find_sell_button(self, driver):
        """Find sell button in the current Chrome window"""
        try:
            # Multiple selectors for sell button
            selectors = [
                "//button[contains(text(), 'SEL')]",
                "//button[contains(text(), 'SELL')]",
                "//button[contains(@class, 'sell')]",
                "//button[contains(@id, 'sell')]",
                "//div[contains(text(), 'SEL')]",
                "//div[contains(text(), 'SELL')]",
                "//span[contains(text(), 'SEL')]",
                "//span[contains(text(), 'SELL')]"
            ]
            
            for selector in selectors:
                try:
                    sell_button = WebDriverWait(driver, 1).until(  # Fast detection
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    return sell_button
                except:
                    continue
            
            return None
        except:
            return None
    
    def click_sell_in_window_async(self, driver, account_name):
        """Click sell button in specific Chrome window (async)"""
        try:
            # Find sell button
            sell_button = self.find_sell_button(driver)
            
            if sell_button:
                # Click the sell button
                sell_button.click()
                print(f"🎯 AUTO-CLICKED SELL in {account_name} (QUEUE)")
                return True
            else:
                print(f"⚠️ No sell button found in {account_name}")
                return False
                
        except Exception as e:
            print(f"❌ Error clicking SELL in {account_name}: {e}")
            return False
    
    def add_sell_signal_to_queue(self, account_name):
        """Add sell signal to queue"""
        self.sell_queue.put(account_name)
        print(f"🚨 SELL SIGNAL QUEUED for {account_name}")
    
    def add_multiple_sell_signals_to_queue(self, account_names):
        """Add multiple sell signals to queue"""
        for account_name in account_names:
            self.sell_queue.put(account_name)
        print(f"🚨 MULTIPLE SELL SIGNALS QUEUED for: {', '.join(account_names)}")
    
    def process_sell_queue(self):
        """Process all sell signals in queue"""
        if self.processing or self.sell_queue.empty():
            return
        
        self.processing = True
        print("🔄 Processing sell queue...")
        
        # Get all signals from queue
        signals_to_process = []
        while not self.sell_queue.empty():
            try:
                account_name = self.sell_queue.get_nowait()
                signals_to_process.append(account_name)
            except:
                break
        
        if not signals_to_process:
            self.processing = False
            return
        
        print(f"🎯 Processing {len(signals_to_process)} sell signals: {', '.join(signals_to_process)}")
        
        # Execute sell signals in parallel
        futures = []
        for account_name in signals_to_process:
            # Find corresponding driver
            for i, account in enumerate(self.accounts):
                if account["name"] == account_name and i < len(self.drivers):
                    # Submit async task
                    future = self.executor.submit(self.click_sell_in_window_async, self.drivers[i], account_name)
                    futures.append((account_name, future))
                    break
        
        # Wait for all tasks to complete
        for account_name, future in futures:
            try:
                success = future.result(timeout=3)  # 3 second timeout
                if success:
                    print(f"✅ Sell signal processed for {account_name}")
                else:
                    print(f"⚠️ Sell signal failed for {account_name}")
            except Exception as e:
                print(f"❌ Error processing sell signal for {account_name}: {e}")
        
        self.processing = False
    
    def simulate_multiple_signals_queue(self):
        """Simulate multiple sell signals using queue"""
        print("🧪 Simulating multiple sell signals with queue...")
        
        # Add signals for all accounts to queue
        all_accounts = [account["name"] for account in self.accounts]
        self.add_multiple_sell_signals_to_queue(all_accounts)
        
        # Process queue
        self.process_sell_queue()
    
    def test_queue_auto_click(self):
        """Test queue-based auto-click functionality"""
        print("🧪 Testing queue-based auto-click functionality...")
        
        # Test all accounts simultaneously
        futures = []
        for i, driver in enumerate(self.drivers):
            if i < len(self.accounts):
                account_name = self.accounts[i]["name"]
                print(f"Testing auto-click for {account_name}...")
                
                # Submit async test
                future = self.executor.submit(self.click_sell_in_window_async, driver, account_name)
                futures.append((account_name, future))
        
        # Wait for all tests to complete
        for account_name, future in futures:
            try:
                success = future.result(timeout=5)
                if success:
                    print(f"✅ Auto-click test successful for {account_name}")
                else:
                    print(f"⚠️ Auto-click test failed for {account_name}")
            except Exception as e:
                print(f"❌ Auto-click test error for {account_name}: {e}")
    
    def monitor_sell_queue(self):
        """Monitor sell queue and process signals"""
        print("🎮 Queue-based auto-sell system started!")
        print("Monitoring sell queue (parallel processing)...")
        print("Press Ctrl+C to stop")
        
        self.running = True
        
        while self.running:
            try:
                # Process sell queue
                self.process_sell_queue()
                
                # Small delay
                time.sleep(0.2)  # Very fast checking
                
            except KeyboardInterrupt:
                print("\n🛑 Queue-based monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in queue monitor: {e}")
                time.sleep(1)
    
    def get_queue_status(self):
        """Get current queue status"""
        return {
            "queue_size": self.sell_queue.qsize(),
            "processing": self.processing,
            "running": self.running
        }
    
    def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.running = False
    
    def close_all_drivers(self):
        """Close all Chrome drivers"""
        for driver in self.drivers:
            try:
                driver.quit()
            except:
                pass
        self.drivers.clear()
        
        # Shutdown thread pool
        self.executor.shutdown(wait=True)
        print("✅ All Chrome drivers and thread pool closed")

def main():
    """Main function"""
    queue_system = QueueBasedAutoSell()
    
    try:
        # Connect to Chrome instances
        queue_system.connect_to_chrome_instances()
        
        if not queue_system.drivers:
            print("❌ No Chrome instances connected. Make sure Chrome is running.")
            return
        
        # Test queue-based auto-click functionality
        print("\n🧪 Testing queue-based auto-click functionality...")
        queue_system.test_queue_auto_click()
        
        # Simulate multiple signals with queue
        print("\n🧪 Simulating multiple sell signals with queue...")
        queue_system.simulate_multiple_signals_queue()
        
        print("\n🎮 Starting queue-based monitoring...")
        # Start monitoring sell queue
        queue_system.monitor_sell_queue()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        queue_system.close_all_drivers()

if __name__ == "__main__":
    main() 