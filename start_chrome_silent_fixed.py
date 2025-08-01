import subprocess
import time
import sys
import os

def start_chrome_silent():
    """Start 3 Chrome instances silently without CMD windows"""
    print("Starting 3 Chrome instances silently...")
    print("No CMD windows will appear!")
    print()
    
    # Chrome configurations for 3 accounts
    chrome_configs = [
        {
            "name": "Muhfid",
            "port": 9222,
            "user_data_dir": "Debug_Muhfid"
        },
        {
            "name": "aqil", 
            "port": 9223,
            "user_data_dir": "Debug_aqil"
        },
        {
            "name": "fhmxxid",
            "port": 9224,
            "user_data_dir": "Debug_fhmxxid"
        }
    ]
    
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    
    # Get LOCALAPPDATA environment variable
    local_app_data = os.environ.get('LOCALAPPDATA', r'C:\Users\%USERNAME%\AppData\Local')
    
    for config in chrome_configs:
        name = config["name"]
        port = config["port"]
        user_data_dir = config["user_data_dir"]
        
        print(f"Starting {name} (Port {port})...")
        
        # Create full path for user data directory
        full_user_data_path = os.path.join(local_app_data, "Google", "Chrome", user_data_dir)
        
        # Create directory if it doesn't exist
        try:
            os.makedirs(full_user_data_path, exist_ok=True)
            print(f"✅ Created directory: {full_user_data_path}")
        except Exception as e:
            print(f"⚠️ Warning: Could not create directory: {e}")
        
        # Build Chrome command with proper path
        chrome_cmd = [
            chrome_path,
            f"--remote-debugging-port={port}",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={full_user_data_path}",
            "--remote-allow-origins=*"
        ]
        
        try:
            # Start Chrome with hidden window (no CMD visible)
            subprocess.Popen(
                chrome_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            print(f"✅ {name} started successfully")
            time.sleep(2)  # Longer delay between starts
            
        except Exception as e:
            print(f"❌ Failed to start {name}: {e}")
    
    print()
    print("All 3 Chrome instances started silently!")
    print("No CMD windows are visible.")
    print("Now you can run: python three_account_manager.py")

def main():
    """Main function"""
    try:
        start_chrome_silent()
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is installed at the default location")

if __name__ == "__main__":
    main() 