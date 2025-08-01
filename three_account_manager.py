import subprocess
import time
import json
import os
import sys

class ThreeAccountManager:
    def __init__(self):
        self.processes = []
        self.config_file = "three_account_configs.json"
        
    def create_three_account_configs(self):
        """Create configuration for 3 accounts"""
        configs = {
            "accounts": [
                {
                    "account_id": "muhfid",
                    "name": "Muhfid",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A578631682%252C%2522first_name%2522%253A%2522Muhfid%2522%252C%2522last_name%2522%253A%2522Al%2520Munawar%2522%252C%2522username%2522%253A%2522MuhfidAl%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FPwDybhw4XkF0zrYm3eFkB_DSjFxVG2hx2SAYukgSuQs.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1753595078%26signature%3DhHdM5xvKvhysG0TLrAjW3A1Z5mcDkZlenyopmMPwyGxohrrh8_EY3EjCDjXmC1TclkBNlw-CVDEMxg-mkYdqCw%26hash%3Dd079d731b26e67757a4f79866767513910466201340ad6be6d3fe04818749725&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9222,
                    "enabled": True
                },
                {
                    "account_id": "aqil",
                    "name": "aqil",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A6885977637%252C%2522first_name%2522%253A%2522yoyomand%2522%252C%2522last_name%2522%253A%2522%2522%252C%2522username%2522%253A%2522yoyomand%2522%252C%2522language_code%2522%253A%2522en%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252Fmv-31puTNmyJKfQw46DgdGRQodEPjRLjl2TjsrRDHY_Roi4Lj1u21sfzaHNFQIie.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1753595131%26signature%3DyISl4IbBPxe9n_wIsICLtpfWPGbEsz_XoGvtHEwsPMn97iGRIHwy9VrQd3OcaNuXTIH7ac1VseMVk_Z1Wi8eDQ%26hash%3D66db3b6d954a507f2beae59e063822d60f4e3e1ad5d785a899ba8e5f9721e264&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9223,
                    "enabled": True
                },
                {
                    "account_id": "fhmxxid",
                    "name": "fhmxxid",
                    "url": "https://tg.rewardsninja.com/tg/beatTheRug/#tgWebAppData=user%3D%257B%2522id%2522%253A1270311032%252C%2522first_name%2522%253A%2522upitt%2522%252C%2522last_name%2522%253A%2522%2522%252C%2522username%2522%253A%2522fhmxxid%2522%252C%2522language_code%2522%253A%2522id%2522%252C%2522allows_write_to_pm%2522%253Atrue%252C%2522photo_url%2522%253A%2522https%253A%255C%252F%255C%252Ft.me%255C%252Fi%255C%252Fuserpic%255C%252F320%255C%252FtmlLnxaobC-emaQhuPXVr-VO7HBGB0RYdOcojnuSEhU.svg%2522%257D%26chat_instance%3D691523179571906621%26chat_type%3Dsupergroup%26auth_date%3D1753595204%26signature%3DvmDoxziRMAnMjOLPiXSNDPln-B9cVMScWe7mVaAXRlKNM-1rYKv6KVSo_YinbBYEXqfv7spp8CTKQitMMFe8AQ%26hash%3Dfff10d4f07ea0327afdfa9a536df4f65616a659894588bb51acb4d8c57689007&tgWebAppVersion=9.0&tgWebAppPlatform=weba&tgWebAppThemeParams=%7B%22bg_color%22%3A%22%23212121%22%2C%22text_color%22%3A%22%23ffffff%22%2C%22hint_color%22%3A%22%23aaaaaa%22%2C%22link_color%22%3A%22%238774e1%22%2C%22button_color%22%3A%22%238774e1%22%2C%22button_text_color%22%3A%22%23ffffff%22%2C%22secondary_bg_color%22%3A%22%230f0f0f%22%2C%22header_bg_color%22%3A%22%23212121%22%2C%22accent_text_color%22%3A%22%238774e1%22%2C%22section_bg_color%22%3A%22%23212121%22%2C%22section_header_text_color%22%3A%22%23aaaaaa%22%2C%22subtitle_text_color%22%3A%22%23aaaaaa%22%2C%22destructive_text_color%22%3A%22%23e53935%22%7D",
                    "debug_port": 9224,
                    "enabled": True
                }
            ]
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(configs, f, indent=2)
        print(f"✅ Created {self.config_file} with 3 accounts")
    
    def load_account_configs(self):
        """Load account configurations"""
        if not os.path.exists(self.config_file):
            self.create_three_account_configs()
        
        with open(self.config_file, 'r') as f:
            configs = json.load(f)
        
        self.accounts = [acc for acc in configs["accounts"] if acc["enabled"]]
        print(f"✅ Loaded {len(self.accounts)} accounts")
        
        for account in self.accounts:
            print(f"   📱 {account['name']} (Port {account['debug_port']})")
    
    def start_monitoring_instances(self):
        """Start monitoring for all 3 accounts"""
        print("\n🚀 Starting monitoring for 3 accounts...")
        
        for account in self.accounts:
            account_id = account["account_id"]
            name = account["name"]
            debug_port = account["debug_port"]
            url = account["url"]
            
            # Start monitoring process using simple_monitor.py
            monitor_cmd = ["python", "simple_monitor.py", name, str(debug_port), url]
            
            try:
                process = subprocess.Popen(monitor_cmd)
                self.processes.append(process)
                print(f"✅ Started monitoring for {name} (Port {debug_port})")
                time.sleep(2)  # Wait between starts
            except Exception as e:
                print(f"❌ Failed to start monitoring for {name}: {e}")
    
    def stop_all_processes(self):
        """Stop all monitoring processes"""
        print("\n🛑 Stopping all monitoring processes...")
        
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
                print("✅ Process terminated")
            except:
                process.kill()
                print("⚠️ Process killed")
        
        self.processes.clear()
        print("✅ All processes stopped")

def main():
    print("🎮 THREE ACCOUNT MONITORING SYSTEM")
    print("=" * 50)
    
    manager = ThreeAccountManager()
    
    try:
        # Load account configurations
        manager.load_account_configs()
        
        # Chrome instances should be started by batch file
        print("⏳ Chrome instances should be started by batch file...")
        print("⏳ Waiting for Chrome instances to be ready...")
        time.sleep(3)
        
        # Start monitoring instances
        manager.start_monitoring_instances()
        
        print("\n🎯 All 3 accounts are now being monitored!")
        print("📊 Each account will show real-time predictions")
        print("💡 Press Ctrl+C to stop all monitoring")
        
        # Keep running until interrupted
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopping monitoring...")
            manager.stop_all_processes()
            print("👋 Monitoring stopped")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        manager.stop_all_processes()

if __name__ == "__main__":
    main() 
 