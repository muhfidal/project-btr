import win32gui
import time

def find_all_windows():
    """Find all visible windows"""
    all_windows = []
    
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if window_text:  # Only windows with titles
                windows.append({
                    'hwnd': hwnd,
                    'title': window_text,
                    'rect': win32gui.GetWindowRect(hwnd)
                })
        return True
    
    win32gui.EnumWindows(enum_windows_callback, all_windows)
    return all_windows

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

def find_game_windows():
    """Find windows that might be game windows"""
    game_windows = []
    
    def enum_game_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if any(keyword in window_text.lower() for keyword in [
                "beat", "rug", "game", "play", "web", "site"
            ]):
                windows.append({
                    'hwnd': hwnd,
                    'title': window_text,
                    'rect': win32gui.GetWindowRect(hwnd)
                })
        return True
    
    win32gui.EnumWindows(enum_game_callback, game_windows)
    return game_windows

def main():
    print("🔍 Chrome Window Detection Debug")
    print("=" * 50)
    
    # Find all Chrome windows
    chrome_windows = find_chrome_windows()
    print(f"\n📊 Found {len(chrome_windows)} Chrome windows:")
    
    for i, window in enumerate(chrome_windows):
        print(f"  {i+1}. {window['title']}")
        print(f"     Position: {window['rect']}")
    
    # Find game windows
    game_windows = find_game_windows()
    print(f"\n🎮 Found {len(game_windows)} potential game windows:")
    
    for i, window in enumerate(game_windows):
        print(f"  {i+1}. {window['title']}")
        print(f"     Position: {window['rect']}")
    
    # Find all windows (for debugging)
    all_windows = find_all_windows()
    print(f"\n📋 Found {len(all_windows)} total windows with titles:")
    
    # Show first 20 windows
    for i, window in enumerate(all_windows[:20]):
        print(f"  {i+1}. {window['title']}")
    
    if len(all_windows) > 20:
        print(f"  ... and {len(all_windows) - 20} more windows")
    
    print("\n💡 Tips:")
    print("1. Make sure Chrome is open with Beat The Rug game")
    print("2. Check if window titles contain 'Beat The Rug' or similar")
    print("3. Try refreshing the game page if needed")
    print("4. Check if Chrome windows are visible (not minimized)")

if __name__ == "__main__":
    main() 