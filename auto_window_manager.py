import subprocess
import time
import sys
import threading
import json

class AutoWindowManager:
    def __init__(self):
        self.running = False
        self.screen_info = None
        self.positions = []
        self.window_size = None
        
    def get_screen_info(self):
        """Get detailed screen information"""
        try:
            result = subprocess.run([
                'powershell', '-Command', 
                'Add-Type -AssemblyName System.Windows.Forms; $screen = [System.Windows.Forms.Screen]::PrimaryScreen; Write-Host "$($screen.Bounds.Width)x$($screen.Bounds.Height)"'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                parts = result.stdout.strip().split('x')
                if len(parts) == 2:
                    return {
                        'width': int(parts[0]),
                        'height': int(parts[1])
                    }
        except:
            pass
        
        return {'width': 1920, 'height': 1080}
    
    def calculate_layout(self):
        """Calculate optimal layout based on screen size"""
        screen_width = self.screen_info['width']
        screen_height = self.screen_info['height']
        
        if screen_width >= 2560:  # 4K or ultra-wide
            self.layout = "ultra_wide"
            window_width = (screen_width - 120) // 3
            window_height = (screen_height - 100) // 2
            self.positions = [
                (60, 50),                                    # Top-left
                (60 + window_width + 20, 50),               # Top-middle
                (60 + (window_width + 20)*2, 50),           # Top-right
                (60, 50 + window_height + 20),              # Bottom-left
                (60 + window_width + 20, 50 + window_height + 20), # Bottom-middle
            ]
        elif screen_width >= 1920:  # Full HD
            self.layout = "full_hd"
            window_width = (screen_width - 100) // 2
            window_height = (screen_height - 120) // 3
            self.positions = [
                (50, 40),                                    # Top-left
                (50 + window_width + 20, 40),               # Top-right
                (50, 40 + window_height + 20),              # Middle-left
                (50 + window_width + 20, 40 + window_height + 20), # Middle-right
                (50 + window_width//2, 40 + (window_height + 20)*2) # Bottom-center
            ]
        else:  # Smaller screens
            self.layout = "compact"
            window_width = (screen_width - 80) // 2
            window_height = (screen_height - 100) // 3
            self.positions = [
                (20, 20),                                    # Top-left
                (20 + window_width + 20, 20),               # Top-right
                (20, 20 + window_height + 20),              # Middle-left
                (20 + window_width + 20, 20 + window_height + 20), # Middle-right
                (20 + window_width//2, 20 + (window_height + 20)*2) # Bottom-center
            ]
        
        self.window_size = (window_width, window_height)
    
    def create_arrangement_script(self):
        """Create PowerShell script for window arrangement"""
        window_width, window_height = self.window_size
        
        ps_script = f'''
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public class Win32 {{
    [DllImport("user32.dll")]
    public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    
    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    
    [DllImport("user32.dll")]
    public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder lpString, int nMaxCount);
    
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);
    
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    
    public const uint SWP_SHOWWINDOW = 0x0040;
    public static readonly IntPtr HWND_TOP = new IntPtr(0);
    public const int SW_RESTORE = 9;
}}
"@

$chromeWindows = New-Object System.Collections.ArrayList
$windowWidth = {window_width}
$windowHeight = {window_height}

# Find Chrome windows
$enumWindows = {{
    param([IntPtr]$hwnd, [IntPtr]$lParam)
    
    if ([Win32]::IsWindowVisible($hwnd)) {{
        $title = New-Object System.Text.StringBuilder 256
        [Win32]::GetWindowText($hwnd, $title, 256)
        
        if ($title.ToString() -like "*Chrome*" -and $title.ToString() -like "*Beat The Rug*") {{
            $chromeWindows.Add($hwnd)
        }}
    }}
    return $true
}}

[Win32]::EnumWindows($enumWindows, [IntPtr]::Zero)

# Define positions
$positions = @(
    @{{X = {self.positions[0][0]}; Y = {self.positions[0][1]}}},
    @{{X = {self.positions[1][0]}; Y = {self.positions[1][1]}}},
    @{{X = {self.positions[2][0]}; Y = {self.positions[2][1]}}},
    @{{X = {self.positions[3][0]}; Y = {self.positions[3][1]}}},
    @{{X = {self.positions[4][0]}; Y = {self.positions[4][1]}}}
)

# Arrange windows
for ($i = 0; $i -lt [Math]::Min(5, $chromeWindows.Count); $i++) {{
    $window = $chromeWindows[$i]
    $pos = $positions[$i]
    
    # Show and restore window
    [Win32]::ShowWindow($window, [Win32]::SW_RESTORE)
    [Win32]::SetForegroundWindow($window)
    
    # Set window position and size
    $result = [Win32]::SetWindowPos(
        $window,
        [Win32]::HWND_TOP,
        [int]$pos.X,
        [int]$pos.Y,
        [int]$windowWidth,
        [int]$windowHeight,
        [Win32]::SWP_SHOWWINDOW
    )
    
    if ($result) {{
        Write-Host "Window $($i+1) positioned at ($($pos.X), $($pos.Y))" -ForegroundColor Green
    }}
    
    Start-Sleep -Milliseconds 50
}}

Write-Host "Auto arrangement complete!" -ForegroundColor Green
'''
        
        return ps_script
    
    def arrange_windows(self):
        """Arrange windows using PowerShell"""
        ps_script = self.create_arrangement_script()
        
        try:
            result = subprocess.run([
                'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("Windows arranged successfully!")
            else:
                print("Error arranging windows")
                
        except Exception as e:
            print(f"Error: {e}")
    
    def auto_maintain(self):
        """Auto maintain window positions"""
        while self.running:
            try:
                self.arrange_windows()
                time.sleep(5)  # Check every 5 seconds
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Auto maintain error: {e}")
                time.sleep(10)
    
    def start(self):
        """Start auto window manager"""
        print("Auto Window Manager Starting...")
        print("=" * 40)
        
        # Get screen info
        self.screen_info = self.get_screen_info()
        print(f"Screen: {self.screen_info['width']}x{self.screen_info['height']}")
        
        # Calculate layout
        self.calculate_layout()
        print(f"Layout: {self.layout}")
        print(f"Window size: {self.window_size[0]}x{self.window_size[1]}")
        
        # Initial arrangement
        print("Performing initial arrangement...")
        self.arrange_windows()
        
        # Start auto maintain
        self.running = True
        print("Auto maintain started. Press Ctrl+C to stop.")
        
        try:
            self.auto_maintain()
        except KeyboardInterrupt:
            print("\nAuto maintain stopped.")
            self.running = False

def main():
    """Main function"""
    manager = AutoWindowManager()
    
    try:
        print("Waiting for Chrome windows to load...")
        time.sleep(3)
        
        manager.start()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 
 