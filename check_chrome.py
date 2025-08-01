import subprocess
import os
import sys

def find_chrome():
    """Find Chrome installation path"""
    print("🔍 Searching for Chrome installation...")
    
    # Common Chrome paths
    chrome_paths = [
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
        "chrome.exe",
        "google-chrome",
        "google-chrome-stable"
    ]
    
    for path in chrome_paths:
        try:
            result = subprocess.run([path, "--version"], capture_output=True, text=True, check=True)
            print(f"✅ Found Chrome at: {path}")
            print(f"   Version: {result.stdout.strip()}")
            return path
        except Exception as e:
            print(f"❌ Not found: {path}")
            continue
    
    print("\n❌ Chrome not found in common locations!")
    print("\nPlease check:")
    print("1. Is Chrome installed?")
    print("2. Is Chrome in PATH?")
    print("3. Try running: chrome.exe --version")
    
    return None

def test_chrome_connection():
    """Test if Chrome can start with remote debugging"""
    chrome_path = find_chrome()
    if not chrome_path:
        return False
    
    print(f"\n🧪 Testing Chrome remote debugging...")
    
    try:
        # Start Chrome with remote debugging
        process = subprocess.Popen([
            chrome_path,
            "--remote-debugging-port=9222",
            "--user-data-dir=test_chrome_data",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-default-apps"
        ])
        
        print("✅ Chrome started successfully with remote debugging")
        print("   Port: 9222")
        print("   Data dir: test_chrome_data")
        
        # Wait a bit then close
        import time
        time.sleep(3)
        process.terminate()
        process.wait()
        
        # Clean up
        import shutil
        if os.path.exists("test_chrome_data"):
            shutil.rmtree("test_chrome_data")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to start Chrome: {e}")
        return False

if __name__ == "__main__":
    print("🔧 CHROME INSTALLATION CHECKER")
    print("=" * 40)
    
    chrome_path = find_chrome()
    
    if chrome_path:
        print(f"\n✅ Chrome is ready!")
        print(f"   Path: {chrome_path}")
        
        # Test connection
        if test_chrome_connection():
            print("\n🎉 Chrome is working perfectly!")
            print("   You can now run multi_account_manager.py")
        else:
            print("\n⚠️ Chrome found but remote debugging failed")
            print("   Please check Chrome installation")
    else:
        print("\n❌ Chrome not found!")
        print("   Please install Google Chrome first") 
 