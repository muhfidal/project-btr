import subprocess
import time
import sys
import json
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ThreadPoolExecutor

class MultiSignalAutoSell:
    def __init__(self):
        self.drivers = []
        self.accounts = [
            {"name": "Muhfid", "port": 9222},
            {"name": "aqil", "port": 9223},
            {"name": "fhmxxid", "port": 9224}
        ]
        self.sell_signals = {}  # Store sell signals for each account
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=3)  # Handle 3 accounts simultaneously
        
    def connect_to_chrome_instances(self):
        """Connect to all Chrome instances"""
        print("🔗 Connecting to Chrome instances for multi-signal auto-sell...")
        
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
                    sell_button = WebDriverWait(driver, 1).until(  # Reduced wait time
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
                print(f"🎯 AUTO-CLICKED SELL in {account_name} (ASYNC)")
                return True
            else:
                print(f"⚠️ No sell button found in {account_name}")
                return False
                
        except Exception as e:
            print(f"❌ Error clicking SELL in {account_name}: {e}")
            return False
    
    def set_sell_signal(self, account_name, should_sell):
        """Set sell signal for specific account"""
        self.sell_signals[account_name] = should_sell
        if should_sell:
            print(f"🚨 SELL SIGNAL SET for {account_name}")
    
    def set_multiple_sell_signals(self, account_names):
        """Set sell signals for multiple accounts simultaneously"""
        print(f"🚨 MULTIPLE SELL SIGNALS SET for: {', '.join(account_names)}")
        for account_name in account_names:
            self.sell_signals[account_name] = True
    
    def execute_sell_signal_async(self, driver, account_name):
        """Execute sell signal for one account (async function)"""
        if self.sell_signals.get(account_name, False):
            success = self.click_sell_in_window_async(driver, account_name)
            if success:
                self.sell_signals[account_name] = False
                print(f"✅ Sell signal executed for {account_name} (ASYNC)")
            return success
        return False
    
    def check_and_execute_sell_signals_parallel(self):
        """Check sell signals and execute clicks in parallel"""
        if not self.sell_signals:
            return
        
        print("🔄 Checking sell signals in parallel...")
        
        # Get all accounts that have sell signals
        accounts_to_sell = [name for name, should_sell in self.sell_signals.items() if should_sell]
        
        if not accounts_to_sell:
            return
        
        print(f"🎯 Executing sell signals for: {', '.join(accounts_to_sell)}")
        
        # Execute sell signals in parallel
        futures = []
        for i, driver in enumerate(self.drivers):
            if i < len(self.accounts):
                account_name = self.accounts[i]["name"]
                if account_name in accounts_to_sell:
                    # Submit async task
                    future = self.executor.submit(self.execute_sell_signal_async, driver, account_name)
                    futures.append(future)
        
        # Wait for all tasks to complete
        for future in futures:
            try:
                future.result(timeout=5)  # 5 second timeout
            except Exception as e:
                print(f"❌ Error in async sell execution: {e}")
    
    def simulate_multiple_signals(self):
        """Simulate multiple sell signals for testing"""
        print("🧪 Simulating multiple sell signals...")
        
        # Simulate signals for all accounts
        all_accounts = [account["name"] for account in self.accounts]
        self.set_multiple_sell_signals(all_accounts)
        
        # Execute in parallel
        self.check_and_execute_sell_signals_parallel()
    
    def test_parallel_auto_click(self):
        """Test parallel auto-click functionality"""
        print("🧪 Testing parallel auto-click functionality...")
        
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
    
    def monitor_sell_signals_parallel(self):
        """Monitor for sell signals and execute in parallel"""
        print("🎮 Multi-signal auto-sell system started!")
        print("Monitoring for sell signals (parallel execution)...")
        print("Press Ctrl+C to stop")
        
        self.running = True
        
        while self.running:
            try:
                # Check and execute sell signals in parallel
                self.check_and_execute_sell_signals_parallel()
                
                # Small delay
                time.sleep(0.5)  # Faster checking
                
            except KeyboardInterrupt:
                print("\n🛑 Multi-signal monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in parallel monitor: {e}")
                time.sleep(2)
    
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
    multi_signal = MultiSignalAutoSell()
    
    try:
        # Connect to Chrome instances
        multi_signal.connect_to_chrome_instances()
        
        if not multi_signal.drivers:
            print("❌ No Chrome instances connected. Make sure Chrome is running.")
            return
        
        # Test parallel auto-click functionality
        print("\n🧪 Testing parallel auto-click functionality...")
        multi_signal.test_parallel_auto_click()
        
        # Simulate multiple signals
        print("\n🧪 Simulating multiple sell signals...")
        multi_signal.simulate_multiple_signals()
        
        print("\n🎮 Starting multi-signal monitoring...")
        # Start monitoring sell signals in parallel
        multi_signal.monitor_sell_signals_parallel()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        multi_signal.close_all_drivers()

if __name__ == "__main__":
    main() 