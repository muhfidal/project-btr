import subprocess
import time
import sys
import json
import pyautogui
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class AutoClickSell:
    def __init__(self):
        self.drivers = []
        self.accounts = [
            {"name": "Muhfid", "port": 9222},
            {"name": "aqil", "port": 9223},
            {"name": "fhmxxid", "port": 9224}
        ]
        
    def connect_to_chrome_instances(self):
        """Connect to all Chrome instances"""
        print("Connecting to Chrome instances...")
        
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
            # Wait for sell button to be present
            sell_button = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, "//button[contains(text(), 'SEL') or contains(text(), 'SELL')]"))
            )
            return sell_button
        except:
            return None
    
    def click_sell_in_all_windows(self):
        """Click sell button in all Chrome windows"""
        print("🔄 Attempting to click SELL in all windows...")
        
        success_count = 0
        
        for i, driver in enumerate(self.drivers):
            try:
                account_name = self.accounts[i]["name"]
                
                # Find sell button
                sell_button = self.find_sell_button(driver)
                
                if sell_button:
                    # Click the sell button
                    sell_button.click()
                    print(f"✅ Clicked SELL in {account_name}")
                    success_count += 1
                else:
                    print(f"⚠️ No sell button found in {account_name}")
                    
            except Exception as e:
                print(f"❌ Error clicking SELL in {self.accounts[i]['name']}: {e}")
        
        print(f"🎯 Successfully clicked SELL in {success_count}/{len(self.drivers)} windows")
        return success_count > 0
    
    def monitor_and_click(self):
        """Monitor for sell signals and click automatically"""
        print("🎮 Auto-click SELL system started!")
        print("Monitoring for sell signals...")
        
        while True:
            try:
                # Check for sell signals (you can modify this logic)
                # For now, we'll just try to click every 5 seconds
                time.sleep(5)
                
                # Try to click sell in all windows
                self.click_sell_in_all_windows()
                
            except KeyboardInterrupt:
                print("\n🛑 Auto-click system stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in monitor loop: {e}")
                time.sleep(10)
    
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
    auto_click = AutoClickSell()
    
    try:
        # Connect to Chrome instances
        auto_click.connect_to_chrome_instances()
        
        if not auto_click.drivers:
            print("❌ No Chrome instances connected. Make sure Chrome is running.")
            return
        
        # Start monitoring and auto-clicking
        auto_click.monitor_and_click()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        auto_click.close_all_drivers()

if __name__ == "__main__":
    main() 