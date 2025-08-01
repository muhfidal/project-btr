import subprocess
import time
import sys
import os

def start_chrome_simple():
    """Start 3 Chrome instances with simple, reliable paths"""
    print("Starting 3 Chrome instances...")
    print()
    
    # Chrome configurations for 3 accounts
    chrome_configs = [
        {
            "name": "Muhfid",
            "port": 9222,
            "user_data_dir": "chrome_data_muhfid"
        },
        {
            "name": "aqil", 
            "port": 9223,
            "user_data_dir": "chrome_data_aqil"
        },
        {
            "name": "fhmxxid",
            "port": 9224,
            "user_data_dir": "chrome_data_fhmxxid"
        }
    ]
    
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    
    # Use current directory for user data (more reliable)
    current_dir = os.getcwd()
    
    for config in chrome_configs:
        name = config["name"]
        port = config["port"]
        user_data_dir = config["user_data_dir"]
        
        print(f"Starting {name} (Port {port})...")
        
        # Create user data directory in current folder
        user_data_path = os.path.join(current_dir, user_data_dir)
        
        # Create directory if it doesn't exist
        try:
            os.makedirs(user_data_path, exist_ok=True)
            print(f"✅ Using directory: {user_data_path}")
        except Exception as e:
            print(f"⚠️ Warning: Could not create directory: {e}")
        
        # Build Chrome command
        chrome_cmd = [
            chrome_path,
            f"--remote-debugging-port={port}",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={user_data_path}",
            "--remote-allow-origins=*"
        ]
        
        try:
            # Start Chrome
            subprocess.Popen(
                chrome_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            print(f"✅ {name} started successfully")
            time.sleep(2)  # Delay between starts
            
        except Exception as e:
            print(f"❌ Failed to start {name}: {e}")
    
    print()
    print("All 3 Chrome instances started!")
    print("Now you can run: python three_account_manager.py")

def main():
    """Main function"""
    try:
        start_chrome_simple()
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is installed at the default location")

if __name__ == "__main__":
    main() 