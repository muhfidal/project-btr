import subprocess
import time
import os
import win32gui
import win32con

def find_chrome_windows():
    """Find Chrome windows"""
    chrome_windows = []
    
    def enum_chrome_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if "Chrome" in window_text or "Google Chrome" in window_text:
                windows.append({
                    'hwnd': hwnd,
                    'title': window_text,
                    'rect': win32gui.GetWindowRect(hwnd)
                })
        return True
    
    win32gui.EnumWindows(enum_chrome_callback, chrome_windows)
    return chrome_windows

def launch_chrome_with_game():
    """Launch Chrome instances with Beat The Rug game"""
    accounts = [
        {"name": "Muhfid", "port": 9222, "data_dir": "chrome_data_muhfid"},
        {"name": "aqil", "port": 9223, "data_dir": "chrome_data_aqil"},
        {"name": "fhmxxid", "port": 9224, "data_dir": "chrome_data_fhmxxid"}
    ]
    
    game_url = "https://beattherug.com"
    
    print("🚀 Launching Chrome instances with Beat The Rug game...")
    
    for account in accounts:
        try:
            # Create user data directory
            data_dir = os.path.join(os.getcwd(), account["data_dir"])
            os.makedirs(data_dir, exist_ok=True)
            
            # Chrome command
            chrome_cmd = [
                "chrome.exe",
                f"--remote-debugging-port={account['port']}",
                f"--user-data-dir={data_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-web-security",
                "--disable-features=VizDisplayCompositor",
                game_url
            ]
            
            print(f"🎮 Launching Chrome for {account['name']}...")
            
            # Launch Chrome
            subprocess.Popen(
                chrome_cmd,
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            print(f"✅ Chrome launched for {account['name']}")
            time.sleep(2)  # Wait between launches
            
        except Exception as e:
            print(f"❌ Error launching Chrome for {account['name']}: {e}")
    
    print("🎮 All Chrome instances launched!")
    print("⏳ Waiting for Chrome windows to load...")
    time.sleep(5)

def check_game_windows():
    """Check if Chrome windows have the game loaded"""
    print("🔍 Checking Chrome windows for game...")
    
    chrome_windows = find_chrome_windows()
    
    if not chrome_windows:
        print("⚠️ No Chrome windows found!")
        return False
    
    print(f"📊 Found {len(chrome_windows)} Chrome windows:")
    
    game_windows = []
    for i, window in enumerate(chrome_windows):
        title = window['title']
        print(f"  {i+1}. {title}")
        
        # Check if window has game content
        if any(keyword in title.lower() for keyword in [
            "beat", "rug", "game", "play", "web", "site", "chrome"
        ]):
            game_windows.append(window)
    
    if game_windows:
        print(f"✅ Found {len(game_windows)} windows with game content")
        return True
    else:
        print("⚠️ No windows with game content found")
        return False

def main():
    print("🎮 Chrome Game Setup")
    print("=" * 50)
    
    # Check current Chrome windows
    print("🔍 Checking current Chrome windows...")
    if check_game_windows():
        print("✅ Chrome windows with game are already open!")
    else:
        print("⚠️ Chrome windows with game not found")
        print("🚀 Launching Chrome instances with game...")
        launch_chrome_with_game()
        
        # Check again after launch
        print("🔍 Checking Chrome windows after launch...")
        if check_game_windows():
            print("✅ Chrome windows with game are now open!")
        else:
            print("⚠️ Still no game windows found")
            print("💡 Please manually open Beat The Rug in Chrome")
    
    print("\n💡 Next steps:")
    print("1. Make sure Beat The Rug game is loaded in Chrome")
    print("2. Run 'debug_chrome_windows.bat' to check windows")
    print("3. Run 'run_simple_auto_sell.bat' to start auto-sell")

if __name__ == "__main__":
    main() 