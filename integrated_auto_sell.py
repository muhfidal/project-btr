import subprocess
import time
import sys
import json
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class IntegratedAutoSell:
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
        print("🔗 Connecting to Chrome instances for auto-sell...")
        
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
                "//div[contains(text(), 'SELL')]"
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
                print(f"🎯 Clicked SELL in {account_name}")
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
    
    def monitor_sell_signals(self):
        """Monitor for sell signals and execute automatically"""
        print("🎮 Integrated auto-sell system started!")
        print("Monitoring for sell signals from prediction system...")
        
        self.running = True
        
        while self.running:
            try:
                # Check and execute sell signals
                self.check_and_execute_sell_signals()
                
                # Small delay
                time.sleep(1)
                
            except KeyboardInterrupt:
                print("\n🛑 Auto-sell system stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in auto-sell monitor: {e}")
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
    auto_sell = IntegratedAutoSell()
    
    try:
        # Connect to Chrome instances
        auto_sell.connect_to_chrome_instances()
        
        if not auto_sell.drivers:
            print("❌ No Chrome instances connected. Make sure Chrome is running.")
            return
        
        # Start monitoring sell signals
        auto_sell.monitor_sell_signals()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        auto_sell.close_all_drivers()

if __name__ == "__main__":
    main() 