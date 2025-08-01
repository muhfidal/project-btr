import json
import os
import time
import threading
import subprocess
import sys
from datetime import datetime

class MultiAccountManager:
    def __init__(self):
        self.accounts = []
        self.processes = []
        self.account_configs = []
        
    def load_account_configs(self):
        """Load account configurations from file"""
        config_file = "account_configs.json"
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                self.account_configs = json.load(f)
        else:
            # Default configuration for 5 accounts
            self.account_configs = [
                {
                    "account_id": "account_1",
                    "name": "Akun 1",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9222,
                    "enabled": True
                },
                {
                    "account_id": "account_2", 
                    "name": "Akun 2",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631683%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9223,
                    "enabled": True
                },
                {
                    "account_id": "account_3",
                    "name": "Akun 3", 
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631684%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9224,
                    "enabled": True
                },
                {
                    "account_id": "account_4",
                    "name": "Akun 4",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631685%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9225,
                    "enabled": True
                },
                {
                    "account_id": "account_5",
                    "name": "Akun 5",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631686%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1749903303%26signature%3DIgBdlj1PlQvIfPP63hgwZ0uFYM4u91SUpHQKpdtm3AaTnR09pd5d4UVK6fA0vlH7A-oPYI98QaU4Akw4X2mUAQ%26hash%3D41ab5e2dd855921ab4a6801800b2312f792bb46332ad24ec16f0585f26c3bdfa&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9226,
                    "enabled": True
                }
            ]
            # Save default config
            with open(config_file, 'w') as f:
                json.dump(self.account_configs, f, indent=2)
        
        print(f"✅ Loaded {len(self.account_configs)} account configurations")
        
    def start_chrome_instances(self):
        """Start Chrome instances for each account"""
        print("🚀 Starting Chrome instances for all accounts...")
        
        # Try different Chrome paths
        chrome_paths = [
            "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            "chrome.exe",
            "google-chrome",
            "google-chrome-stable"
        ]
        
        chrome_path = None
        for path in chrome_paths:
            try:
                subprocess.run([path, "--version"], capture_output=True, check=True)
                chrome_path = path
                print(f"✅ Found Chrome at: {path}")
                break
            except:
                continue
        
        if not chrome_path:
            print("❌ Chrome not found! Please install Chrome or update the path.")
            return
        
        for config in self.account_configs:
            if not config.get("enabled", True):
                continue
                
            account_id = config["account_id"]
            debug_port = config["debug_port"]
            
            # Start Chrome with unique debug port (using your working format)
            chrome_cmd = [
                "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                f"--remote-debugging-port={debug_port}",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir=%LOCALAPPDATA%\\Google\\Chrome\\Debug_{account_id}",
                "--remote-allow-origins=*"
            ]
            
            try:
                process = subprocess.Popen(chrome_cmd)
                self.processes.append(process)
                print(f"✅ Started Chrome for {config['name']} on port {debug_port}")
                time.sleep(2)  # Wait between starts
            except Exception as e:
                print(f"❌ Failed to start Chrome for {config['name']}: {e}")
                
    def start_monitoring_instances(self):
        """Start monitoring instances for each account"""
        print("📊 Starting monitoring instances for all accounts...")
        
        for config in self.account_configs:
            if not config.get("enabled", True):
                continue
                
            account_id = config["account_id"]
            name = config["name"]
            debug_port = config["debug_port"]
            url = config["url"]
            
            # Start monitoring process using simple_monitor.py
            monitor_cmd = ["python", "simple_monitor.py", name, str(debug_port), url]
            
            try:
                process = subprocess.Popen(monitor_cmd)
                self.processes.append(process)
                print(f"✅ Started monitoring for {name} (Port {debug_port})")
                time.sleep(2)  # Wait between starts
            except Exception as e:
                print(f"❌ Failed to start monitoring for {name}: {e}")
                
    def create_account_monitor(self, account_id, name, debug_port, url):
        """Create individual monitor script for each account"""
        monitor_script = f'''import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

# Import the monitor
from realtime_prediction_monitor import RealtimePredictionMonitor, TARGET_URL

# Override the target URL and debug port for this account
TARGET_URL = "{url}"

class AccountMonitor(RealtimePredictionMonitor):
    def __init__(self, debugger_url="http://localhost:{debug_port}"):
        super().__init__(debugger_url)
        self.account_name = "{name}"
        self.account_id = "{account_id}"
        
    def log_message(self, message, color):
        # Add account prefix to all messages
        super().log_message(f"[{self.account_name}] {{message}}", color)

if __name__ == "__main__":
    print(f"🎮 Starting monitoring for {name} (Account ID: {account_id})")
    monitor = AccountMonitor()
    
    try:
        monitor.connect()
        monitor.start_network_events_listener()
        monitor.navigate_to_url(TARGET_URL)
        monitor.send_command("Network.enable")
        
        print(f"✅ {name} monitoring active!")
        
        # Keep running
        import time
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print(f"🛑 {name} monitoring stopped")
    except Exception as e:
        print(f"❌ {name} monitoring error: {{e}}")
    finally:
        monitor.close()
'''
        
        with open(f"monitor_{account_id}.py", 'w') as f:
            f.write(monitor_script)
            
        print(f"✅ Created monitor script for {name}")
        
    def stop_all(self):
        """Stop all processes"""
        print("🛑 Stopping all processes...")
        
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                process.kill()
                
        # Clean up monitor scripts
        for config in self.account_configs:
            account_id = config["account_id"]
            try:
                os.remove(f"monitor_{account_id}.py")
            except:
                pass
                
        print("✅ All processes stopped")

def main():
    print("🎮 MULTI-ACCOUNT PREDICTION MONITOR")
    print("=" * 50)
    
    manager = MultiAccountManager()
    
    try:
        # Load configurations
        manager.load_account_configs()
        
        # Chrome instances should be started by batch file
        print("⏳ Chrome instances should be started by batch file...")
        print("⏳ Waiting for Chrome instances to be ready...")
        time.sleep(3)
        
        # Start monitoring instances
        manager.start_monitoring_instances()
        
        print("\n🎯 ALL ACCOUNTS MONITORING ACTIVE!")
        print("Press Ctrl+C to stop all monitoring")
        
        # Keep running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Stopping all monitoring...")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        manager.stop_all()
        print("👋 Multi-account monitoring finished")

if __name__ == "__main__":
    main() 