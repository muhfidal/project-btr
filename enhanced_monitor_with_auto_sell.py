import subprocess
import time
import sys
import json
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class EnhancedMonitorWithAutoSell:
    def __init__(self):
        self.drivers = []
        self.accounts = [
            {"name": "Muhfid", "port": 9222},
            {"name": "aqil", "port": 9223},
            {"name": "fhmxxid", "port": 9224}
        ]
        self.sell_signals = {}  # Store sell signals for each account
        self.running = False
        
    def connect_to_chrome_instances(self):
        """Connect to all Chrome instances"""
        print("🔗 Connecting to Chrome instances for enhanced monitoring...")
        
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
                    sell_button = WebDriverWait(driver, 2).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    return sell_button
                except:
                    continue
            
            return None
        except:
            return None
    
    def click_sell_in_window(self, driver, account_name):
        """Click sell button in specific Chrome window"""
        try:
            # Find sell button
            sell_button = self.find_sell_button(driver)
            
            if sell_button:
                # Click the sell button
                sell_button.click()
                print(f"🎯 AUTO-CLICKED SELL in {account_name}")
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
    
    def check_and_execute_sell_signals(self):
        """Check sell signals and execute clicks"""
        if not self.sell_signals:
            return
        
        print("🔄 Checking sell signals...")
        
        for i, driver in enumerate(self.drivers):
            if i < len(self.accounts):
                account_name = self.accounts[i]["name"]
                
                # Check if this account has a sell signal
                if self.sell_signals.get(account_name, False):
                    # Execute sell click
                    success = self.click_sell_in_window(driver, account_name)
                    
                    if success:
                        # Clear the sell signal after successful click
                        self.sell_signals[account_name] = False
                        print(f"✅ Sell signal executed for {account_name}")
    
    def simulate_sell_signal(self, account_name):
        """Simulate a sell signal for testing"""
        print(f"🧪 Simulating sell signal for {account_name}")
        self.set_sell_signal(account_name, True)
    
    def test_auto_click(self):
        """Test auto-click functionality"""
        print("🧪 Testing auto-click functionality...")
        
        for i, driver in enumerate(self.drivers):
            if i < len(self.accounts):
                account_name = self.accounts[i]["name"]
                print(f"Testing auto-click for {account_name}...")
                
                # Try to click sell button
                success = self.click_sell_in_window(driver, account_name)
                
                if success:
                    print(f"✅ Auto-click test successful for {account_name}")
                else:
                    print(f"⚠️ Auto-click test failed for {account_name}")
    
    def monitor_sell_signals(self):
        """Monitor for sell signals and execute automatically"""
        print("🎮 Enhanced monitoring with auto-sell started!")
        print("Monitoring for sell signals from prediction system...")
        print("Press Ctrl+C to stop")
        
        self.running = True
        
        while self.running:
            try:
                # Check and execute sell signals
                self.check_and_execute_sell_signals()
                
                # Small delay
                time.sleep(1)
                
            except KeyboardInterrupt:
                print("\n🛑 Enhanced monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in enhanced monitor: {e}")
                time.sleep(5)
    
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
        print("✅ All Chrome drivers closed")

def main():
    """Main function"""
    enhanced_monitor = EnhancedMonitorWithAutoSell()
    
    try:
        # Connect to Chrome instances
        enhanced_monitor.connect_to_chrome_instances()
        
        if not enhanced_monitor.drivers:
            print("❌ No Chrome instances connected. Make sure Chrome is running.")
            return
        
        # Test auto-click functionality
        print("\n🧪 Testing auto-click functionality...")
        enhanced_monitor.test_auto_click()
        
        print("\n🎮 Starting enhanced monitoring with auto-sell...")
        # Start monitoring sell signals
        enhanced_monitor.monitor_sell_signals()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        enhanced_monitor.close_all_drivers()

if __name__ == "__main__":
    main() 