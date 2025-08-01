import win32gui
import win32con
import win32api
import time
import sys

def get_screen_size():
    """Get screen resolution"""
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    return width, height

def find_chrome_windows():
    """Find all Chrome windows with Beat The Rug"""
    chrome_windows = []
    
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if "Chrome" in window_text and "Beat The Rug" in window_text:
                windows.append((hwnd, window_text))
        return True
    
    win32gui.EnumWindows(enum_windows_callback, chrome_windows)
    return chrome_windows

def layout_2x3_grid(screen_width, screen_height):
    """2x3 grid layout (5 windows)"""
    window_width = (screen_width - 100) // 2
    window_height = (screen_height - 150) // 3
    
    return [
        (50, 50),                                    # Top-left
        (50 + window_width + 20, 50),               # Top-right
        (50, 50 + window_height + 20),              # Middle-left
        (50 + window_width + 20, 50 + window_height + 20), # Middle-right
        (50 + window_width//2, 50 + (window_height + 20)*2) # Bottom-center
    ], window_width, window_height

def layout_3x2_grid(screen_width, screen_height):
    """3x2 grid layout (5 windows)"""
    window_width = (screen_width - 120) // 3
    window_height = (screen_height - 100) // 2
    
    return [
        (30, 50),                                    # Top-left
        (30 + window_width + 20, 50),               # Top-middle
        (30 + (window_width + 20)*2, 50),           # Top-right
        (30, 50 + window_height + 20),              # Bottom-left
        (30 + window_width + 20, 50 + window_height + 20), # Bottom-middle
    ], window_width, window_height

def layout_cross(screen_width, screen_height):
    """Cross layout (5 windows)"""
    center_width = (screen_width - 100) // 3
    center_height = (screen_height - 100) // 3
    side_width = center_width
    side_height = center_height
    
    center_x = (screen_width - center_width) // 2
    center_y = (screen_height - center_height) // 2
    
    return [
        (center_x, center_y),                        # Center
        (center_x - side_width - 20, center_y),     # Left
        (center_x + center_width + 20, center_y),   # Right
        (center_x, center_y - side_height - 20),    # Top
        (center_x, center_y + center_height + 20),  # Bottom
    ], center_width, center_height

def layout_compact(screen_width, screen_height):
    """Compact layout for smaller screens"""
    window_width = (screen_width - 80) // 2
    window_height = (screen_height - 120) // 3
    
    return [
        (20, 20),                                    # Top-left
        (20 + window_width + 20, 20),               # Top-right
        (20, 20 + window_height + 20),              # Middle-left
        (20 + window_width + 20, 20 + window_height + 20), # Middle-right
        (20 + window_width//2, 20 + (window_height + 20)*2) # Bottom-center
    ], window_width, window_height

def arrange_windows(layout_name="2x3"):
    """Arrange Chrome windows in specified layout"""
    screen_width, screen_height = get_screen_size()
    
    print(f"📐 Screen size: {screen_width}x{screen_height}")
    
    # Choose layout
    if layout_name == "2x3":
        positions, window_width, window_height = layout_2x3_grid(screen_width, screen_height)
    elif layout_name == "3x2":
        positions, window_width, window_height = layout_3x2_grid(screen_width, screen_height)
    elif layout_name == "cross":
        positions, window_width, window_height = layout_cross(screen_width, screen_height)
    elif layout_name == "compact":
        positions, window_width, window_height = layout_compact(screen_width, screen_height)
    else:
        print(f"❌ Unknown layout: {layout_name}")
        return
    
    print(f"📐 Window size: {window_width}x{window_height}")
    print(f"🎯 Layout: {layout_name}")
    
    # Find Chrome windows
    chrome_windows = find_chrome_windows()
    print(f"🔍 Found {len(chrome_windows)} Chrome windows")
    
    if len(chrome_windows) == 0:
        print("❌ No Chrome windows found. Make sure Chrome is running with Beat The Rug game.")
        return
    
    # Arrange windows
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
    print("🎯 ADVANCED CHROME WINDOW ARRANGER")
    print("=" * 50)
    
    # Get layout from command line or use default
    layout = sys.argv[1] if len(sys.argv) > 1 else "2x3"
    
    print(f"🎯 Available layouts:")
    print("   - 2x3 (default): 2 columns, 3 rows")
    print("   - 3x2: 3 columns, 2 rows")
    print("   - cross: center + 4 sides")
    print("   - compact: smaller windows")
    print(f"🎯 Using layout: {layout}")
    
    try:
        # Wait a bit for Chrome to load
        print("⏳ Waiting for Chrome windows to load...")
        time.sleep(3)
        
        # Arrange windows
        print("📐 Arranging Chrome windows...")
        arrange_windows(layout)
        
        print("✅ Window arrangement complete!")
        print("💡 Tips:")
        print("   - Use Alt+Tab to switch between windows")
        print("   - Each window is now optimized for monitoring")
        print("   - Run this script again if windows get moved")
        print(f"   - Try different layouts: python advanced_window_manager.py 3x2")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Make sure:")
        print("   - Chrome is running with Beat The Rug game")
        print("   - You have pywin32 installed: pip install pywin32")

if __name__ == "__main__":
    main() 
 