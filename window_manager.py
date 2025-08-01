import win32gui
import win32con
import win32api
import time
import subprocess
import sys

def get_screen_size():
    """Get screen resolution"""
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    return width, height

def find_chrome_windows():
    """Find all Chrome windows"""
    chrome_windows = []
    
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if "Chrome" in window_text and "Beat The Rug" in window_text:
                windows.append((hwnd, window_text))
        return True
    
    win32gui.EnumWindows(enum_windows_callback, chrome_windows)
    return chrome_windows

def arrange_windows_grid():
    """Arrange Chrome windows in a 2x3 grid (5 windows)"""
    screen_width, screen_height = get_screen_size()
    
    # Calculate window dimensions
    # Leave some space for taskbar and margins
    usable_width = screen_width - 50
    usable_height = screen_height - 100
    
    # Grid layout: 2 columns, 3 rows (5 windows)
    window_width = usable_width // 2
    window_height = usable_height // 3
    
    print(f"📐 Screen size: {screen_width}x{screen_height}")
    print(f"📐 Window size: {window_width}x{window_height}")
    
    # Find Chrome windows
    chrome_windows = find_chrome_windows()
    print(f"🔍 Found {len(chrome_windows)} Chrome windows")
    
    if len(chrome_windows) == 0:
        print("❌ No Chrome windows found. Make sure Chrome is running with Beat The Rug game.")
        return
    
    # Position windows in grid
    positions = [
        (0, 0),           # Top-left
        (window_width, 0), # Top-right
        (0, window_height), # Middle-left
        (window_width, window_height), # Middle-right
        (usable_width//4, window_height*2) # Bottom-center (centered)
    ]
    
    for i, (hwnd, window_text) in enumerate(chrome_windows[:5]):
        if i < len(positions):
            x, y = positions[i]
            
            # Set window position and size
            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_TOP,
                x, y,
                window_width, window_height,
                win32con.SWP_SHOWWINDOW
            )
            
            print(f"✅ Positioned window {i+1}: {window_text[:30]}... at ({x}, {y})")
        else:
            print(f"⚠️ Skipping window {i+1}: {window_text[:30]}... (max 5 windows)")

def arrange_windows_custom():
    """Arrange windows in a custom layout optimized for 5 windows"""
    screen_width, screen_height = get_screen_size()
    
    # Custom layout for 5 windows
    # 2x2 grid + 1 centered bottom
    window_width = (screen_width - 100) // 2
    window_height = (screen_height - 150) // 3
    
    print(f"📐 Screen size: {screen_width}x{screen_height}")
    print(f"📐 Window size: {window_width}x{window_height}")
    
    chrome_windows = find_chrome_windows()
    print(f"🔍 Found {len(chrome_windows)} Chrome windows")
    
    if len(chrome_windows) == 0:
        print("❌ No Chrome windows found. Make sure Chrome is running with Beat The Rug game.")
        return
    
    # Custom positions for 5 windows
    positions = [
        (50, 50),                                    # Top-left
        (50 + window_width + 20, 50),               # Top-right
        (50, 50 + window_height + 20),              # Middle-left
        (50 + window_width + 20, 50 + window_height + 20), # Middle-right
        (50 + window_width//2, 50 + (window_height + 20)*2) # Bottom-center
    ]
    
    for i, (hwnd, window_text) in enumerate(chrome_windows[:5]):
        if i < len(positions):
            x, y = positions[i]
            
            # Set window position and size
            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_TOP,
                x, y,
                window_width, window_height,
                win32con.SWP_SHOWWINDOW
            )
            
            print(f"✅ Positioned window {i+1}: {window_text[:30]}... at ({x}, {y})")
        else:
            print(f"⚠️ Skipping window {i+1}: {window_text[:30]}... (max 5 windows)")

def main():
    """Main function"""
    print("🎯 CHROME WINDOW ARRANGER")
    print("=" * 40)
    
    try:
        # Wait a bit for Chrome to load
        print("⏳ Waiting for Chrome windows to load...")
        time.sleep(3)
        
        # Arrange windows
        print("📐 Arranging Chrome windows...")
        arrange_windows_custom()
        
        print("✅ Window arrangement complete!")
        print("💡 Tips:")
        print("   - Use Alt+Tab to switch between windows")
        print("   - Each window is now optimized for monitoring")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Make sure:")
        print("   - Chrome is running with Beat The Rug game")
        print("   - You have pywin32 installed: pip install pywin32")

if __name__ == "__main__":
    main() 
 