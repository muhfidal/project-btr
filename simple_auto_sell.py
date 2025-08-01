import subprocess
import time
import sys
import json
import threading
from queue import Queue
import pyautogui
import win32gui
import win32con

class SimpleAutoSell:
    def __init__(self):
        self.accounts = [
            {"name": "Muhfid", "port": 9222},
            {"name": "aqil", "port": 9223},
            {"name": "fhmxxid", "port": 9224}
        ]
        self.sell_queue = Queue()  # Queue for sell signals
        self.running = False
        self.processing = False  # Flag to prevent overlapping processing
        
    def find_chrome_windows(self):
        """Find Chrome windows with Beat The Rug game"""
        chrome_windows = []
        
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                # More flexible window detection
                if ("Chrome" in window_text or "Google Chrome" in window_text) and (
                    "Beat The Rug" in window_text or 
                    "beattherug" in window_text.lower() or
                    "beat the rug" in window_text.lower() or
                    "game" in window_text.lower() or
                    len(window_text) > 10  # Any Chrome window with title
                ):
                    windows.append({
                        'hwnd': hwnd,
                        'title': window_text,
                        'rect': win32gui.GetWindowRect(hwnd)
                    })
                    print(f"🔍 Found Chrome window: {window_text}")
            return True
        
        win32gui.EnumWindows(enum_windows_callback, chrome_windows)
        return chrome_windows
    
    def find_all_chrome_windows(self):
        """Find ALL Chrome windows (for debugging)"""
        all_chrome_windows = []
        
        def enum_all_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                if "Chrome" in window_text or "Google Chrome" in window_text:
                    windows.append({
                        'hwnd': hwnd,
                        'title': window_text,
                        'rect': win32gui.GetWindowRect(hwnd)
                    })
                    print(f"🔍 All Chrome window: {window_text}")
            return True
        
        win32gui.EnumWindows(enum_all_windows_callback, all_chrome_windows)
        return all_chrome_windows
    
    def click_sell_in_window(self, window_info, account_name):
        """Click sell button in specific Chrome window using pyautogui"""
        try:
            hwnd = window_info['hwnd']
            rect = window_info['rect']
            
            print(f"🎯 Attempting to click in window: {window_info['title']}")
            print(f"📐 Window rect: {rect}")
            
            # Bring window to front
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.2)
            
            # Calculate window center
            x_center = (rect[0] + rect[2]) // 2
            y_center = (rect[1] + rect[3]) // 2
            
            print(f"🎯 Window center: ({x_center}, {y_center})")
            
            # Try multiple positions for sell button (common positions)
            sell_positions = [
                (x_center, y_center + 100),      # Below center
                (x_center, y_center + 150),      # Further below
                (x_center + 50, y_center + 100), # Right side
                (x_center - 50, y_center + 100), # Left side
                (x_center, y_center + 200),      # Bottom area
                (x_center, y_center + 250),      # Very bottom
                (x_center + 100, y_center + 100), # Far right
                (x_center - 100, y_center + 100), # Far left
            ]
            
            for i, pos in enumerate(sell_positions):
                try:
                    print(f"🎯 Trying position {i+1}: {pos}")
                    # Move to position and click
                    pyautogui.click(pos[0], pos[1])
                    print(f"✅ Clicked at position {pos} for {account_name}")
                    time.sleep(0.1)
                    return True
                except Exception as e:
                    print(f"⚠️ Failed to click at {pos} for {account_name}: {e}")
                    continue
            
            print(f"⚠️ No valid sell position found for {account_name}")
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
        
        # Find Chrome windows
        chrome_windows = self.find_chrome_windows()
        
        if not chrome_windows:
            print("⚠️ No Chrome windows found with game")
            print("🔍 Searching for ALL Chrome windows...")
            all_chrome = self.find_all_chrome_windows()
            if all_chrome:
                print(f"🔍 Found {len(all_chrome)} Chrome windows total:")
                for i, window in enumerate(all_chrome):
                    print(f"  {i+1}. {window['title']}")
            else:
                print("⚠️ No Chrome windows found at all!")
            self.processing = False
            return
        
        print(f"✅ Found {len(chrome_windows)} Chrome windows with game")
        
        # Execute sell signals for each account
        for account_name in signals_to_process:
            # Find corresponding window (simple mapping)
            account_index = next((i for i, acc in enumerate(self.accounts) if acc["name"] == account_name), 0)
            
            if account_index < len(chrome_windows):
                window_info = chrome_windows[account_index]
                success = self.click_sell_in_window(window_info, account_name)
                
                if success:
                    print(f"✅ Sell signal processed for {account_name}")
                else:
                    print(f"⚠️ Sell signal failed for {account_name}")
            else:
                print(f"⚠️ No window found for {account_name}")
        
        self.processing = False
    
    def simulate_multiple_signals_queue(self):
        """Simulate multiple sell signals using queue"""
        print("🧪 Simulating multiple sell signals with queue...")
        
        # Add signals for all accounts to queue
        all_accounts = [account["name"] for account in self.accounts]
        self.add_multiple_sell_signals_to_queue(all_accounts)
        
        # Process queue
        self.process_sell_queue()
    
    def test_auto_click(self):
        """Test auto-click functionality"""
        print("🧪 Testing auto-click functionality...")
        
        # Find Chrome windows
        chrome_windows = self.find_chrome_windows()
        
        if not chrome_windows:
            print("⚠️ No Chrome windows found for testing")
            print("🔍 Searching for ALL Chrome windows...")
            all_chrome = self.find_all_chrome_windows()
            if all_chrome:
                print(f"🔍 Found {len(all_chrome)} Chrome windows total:")
                for i, window in enumerate(all_chrome):
                    print(f"  {i+1}. {window['title']}")
            else:
                print("⚠️ No Chrome windows found at all!")
            return
        
        print(f"Found {len(chrome_windows)} Chrome windows with game")
        
        # Test all accounts
        for i, account in enumerate(self.accounts):
            account_name = account["name"]
            print(f"Testing auto-click for {account_name}...")
            
            if i < len(chrome_windows):
                window_info = chrome_windows[i]
                success = self.click_sell_in_window(window_info, account_name)
                
                if success:
                    print(f"✅ Auto-click test successful for {account_name}")
                else:
                    print(f"⚠️ Auto-click test failed for {account_name}")
            else:
                print(f"⚠️ No window available for {account_name}")
    
    def monitor_sell_queue(self):
        """Monitor sell queue and process signals"""
        print("🎮 Simple auto-sell system started!")
        print("Monitoring sell queue...")
        print("Press Ctrl+C to stop")
        
        self.running = True
        
        while self.running:
            try:
                # Process sell queue
                self.process_sell_queue()
                
                # Small delay
                time.sleep(0.5)
                
            except KeyboardInterrupt:
                print("\n🛑 Simple auto-sell monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in simple monitor: {e}")
                time.sleep(2)
    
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

def main():
    """Main function"""
    simple_sell = SimpleAutoSell()
    
    try:
        # Test auto-click functionality
        print("🧪 Testing auto-click functionality...")
        simple_sell.test_auto_click()
        
        # Simulate multiple signals with queue
        print("\n🧪 Simulating multiple sell signals with queue...")
        simple_sell.simulate_multiple_signals_queue()
        
        print("\n🎮 Starting simple auto-sell monitoring...")
        # Start monitoring sell queue
        simple_sell.monitor_sell_queue()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 