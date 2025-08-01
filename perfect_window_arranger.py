import subprocess
import time
import sys
import json

def get_screen_info():
    """Get detailed screen information"""
    try:
        result = subprocess.run([
            'powershell', '-Command', 
            'Add-Type -AssemblyName System.Windows.Forms; $screen = [System.Windows.Forms.Screen]::PrimaryScreen; Write-Host "$($screen.Bounds.Width)x$($screen.Bounds.Height)x$($screen.WorkingArea.Width)x$($screen.WorkingArea.Height)"'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            parts = result.stdout.strip().split('x')
            if len(parts) == 4:
                return {
                    'width': int(parts[0]),
                    'height': int(parts[1]),
                    'working_width': int(parts[2]),
                    'working_height': int(parts[3])
                }
    except:
        pass
    
    return {
        'width': 1920,
        'height': 1080,
        'working_width': 1920,
        'working_height': 1040
    }

def create_perfect_arrangement_script(screen_info):
    """Create perfect arrangement script like Telegram"""
    
    screen_width = screen_info['width']
    screen_height = screen_info['height']
    working_width = screen_info['working_width']
    working_height = screen_info['working_height']
    
    # Calculate perfect window sizes for 5 windows
    # Leave space for taskbar and margins
    available_width = working_width - 40  # 20px margin on each side
    available_height = working_height - 40  # 20px margin on top and bottom
    
    # For 5 windows, we can arrange them in different ways
    if screen_width >= 1920:  # Full HD or higher
        # Option 1: 3 on top, 2 on bottom (like Telegram)
        window_width = (available_width - 40) // 3  # 3 windows horizontally
        window_height = (available_height - 20) // 2  # 2 rows
        
        positions = [
            (20, 20),                                    # Top-left
            (20 + window_width + 20, 20),               # Top-middle
            (20 + (window_width + 20)*2, 20),           # Top-right
            (20 + window_width//2, 20 + window_height + 20), # Bottom-left (centered)
            (20 + window_width//2 + window_width + 20, 20 + window_height + 20), # Bottom-right (centered)
        ]
        
        layout = "telegram_style"
    else:  # Smaller screens
        # Compact layout
        window_width = (available_width - 20) // 2
        window_height = (available_height - 40) // 3
        
        positions = [
            (20, 20),                                    # Top-left
            (20 + window_width + 20, 20),               # Top-right
            (20, 20 + window_height + 20),              # Middle-left
            (20 + window_width + 20, 20 + window_height + 20), # Middle-right
            (20 + window_width//2, 20 + (window_height + 20)*2) # Bottom-center
        ]
        
        layout = "compact"
    
    ps_script = f'''
# Perfect Window Arranger (Telegram Style)
# Layout: {layout}
# Screen: {screen_width}x{screen_height}
# Working Area: {working_width}x{working_height}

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
    
    [DllImport("user32.dll")]
    public static extern bool BringWindowToTop(IntPtr hWnd);
    
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    
    public const uint SWP_SHOWWINDOW = 0x0040;
    public const uint SWP_NOZORDER = 0x0004;
    public static readonly IntPtr HWND_TOP = new IntPtr(0);
    public const int SW_RESTORE = 9;
    public const int SW_SHOW = 5;
}}
"@

Write-Host "Perfect Window Arranger (Telegram Style)" -ForegroundColor Cyan
Write-Host "Layout: {layout}" -ForegroundColor Yellow
Write-Host "Screen: {screen_width}x{screen_height}" -ForegroundColor Yellow
Write-Host "Working Area: {working_width}x{working_height}" -ForegroundColor Yellow

$chromeWindows = New-Object System.Collections.ArrayList
$windowWidth = {window_width}
$windowHeight = {window_height}

Write-Host "Window size: $windowWidth x $windowHeight" -ForegroundColor Cyan

# Find Chrome windows
$enumWindows = {{
    param([IntPtr]$hwnd, [IntPtr]$lParam)
    
    if ([Win32]::IsWindowVisible($hwnd)) {{
        $title = New-Object System.Text.StringBuilder 256
        [Win32]::GetWindowText($hwnd, $title, 256)
        $titleStr = $title.ToString()
        
        # Look for Chrome windows (any Chrome window)
        if ($titleStr -like "*Chrome*" -and $titleStr -ne "") {{
            $chromeWindows.Add($hwnd)
            Write-Host "Found Chrome window: $($titleStr.Substring(0, [Math]::Min(50, $titleStr.Length)))" -ForegroundColor Green
        }}
    }}
    return $true
}}

[Win32]::EnumWindows($enumWindows, [IntPtr]::Zero)

Write-Host "Found $($chromeWindows.Count) Chrome windows" -ForegroundColor Green

if ($chromeWindows.Count -eq 0) {{
    Write-Host "No Chrome windows found. Make sure Chrome is running." -ForegroundColor Red
    exit
}}

# Define perfect positions
$positions = @(
    @{{X = {positions[0][0]}; Y = {positions[0][1]}}},
    @{{X = {positions[1][0]}; Y = {positions[1][1]}}},
    @{{X = {positions[2][0]}; Y = {positions[2][1]}}},
    @{{X = {positions[3][0]}; Y = {positions[3][1]}}},
    @{{X = {positions[4][0]}; Y = {positions[4][1]}}}
)

Write-Host "Arranging windows in perfect positions..." -ForegroundColor Cyan

# Arrange windows with perfect positioning
for ($i = 0; $i -lt [Math]::Min(5, $chromeWindows.Count); $i++) {{
    $window = $chromeWindows[$i]
    $pos = $positions[$i]
    
    # Show and restore window
    [Win32]::ShowWindow($window, [Win32]::SW_RESTORE)
    [Win32]::SetForegroundWindow($window)
    [Win32]::BringWindowToTop($window)
    
    # Set window position and size with perfect precision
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
        Write-Host "Window $($i+1) perfectly positioned at ($($pos.X), $($pos.Y)) - Size: $windowWidth x $windowHeight" -ForegroundColor Green
    }} else {{
        Write-Host "Failed to position window $($i+1)" -ForegroundColor Red
    }}
    
    # Small delay between windows for smooth arrangement
    Start-Sleep -Milliseconds 150
}}

Write-Host "Perfect window arrangement complete!" -ForegroundColor Green
Write-Host "All windows should now be perfectly aligned like Telegram!" -ForegroundColor Cyan
'''
    
    return ps_script

def arrange_windows_perfect():
    """Perfect window arrangement like Telegram"""
    print("Perfect Window Arranger (Telegram Style)")
    print("=" * 50)
    
    # Get screen information
    screen_info = get_screen_info()
    print(f"Screen: {screen_info['width']}x{screen_info['height']}")
    print(f"Working Area: {screen_info['working_width']}x{screen_info['working_height']}")
    
    # Create and execute perfect arrangement script
    ps_script = create_perfect_arrangement_script(screen_info)
    
    try:
        result = subprocess.run([
            'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Perfect window arrangement completed successfully!")
            print(result.stdout)
        else:
            print("Error arranging windows:")
            print(result.stderr)
            
    except Exception as e:
        print(f"Error: {e}")

def main():
    """Main function"""
    try:
        print("Waiting for Chrome windows to load...")
        time.sleep(3)
        
        arrange_windows_perfect()
        
        print("\nTips:")
        print("   - Windows should now be perfectly aligned like Telegram")
        print("   - No overlap, perfect spacing")
        print("   - Each window is optimized for monitoring")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is running")

if __name__ == "__main__":
    main() 
 