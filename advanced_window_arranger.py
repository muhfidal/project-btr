import subprocess
import time
import sys
import json
import os

def get_screen_info():
    """Get detailed screen information"""
    try:
        # Get screen resolution using PowerShell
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
    
    # Fallback values
    return {
        'width': 1920,
        'height': 1080,
        'working_width': 1920,
        'working_height': 1040
    }

def find_chrome_windows():
    """Find all Chrome windows with detailed info"""
    try:
        result = subprocess.run([
            'powershell', '-Command',
            'Get-Process chrome | Where-Object {$_.MainWindowTitle -like "*Beat The Rug*"} | Select-Object Id, ProcessName, MainWindowTitle | ConvertTo-Json'
        ], capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout)
    except:
        pass
    
    return []

def create_advanced_arrangement_script(screen_info):
    """Create advanced PowerShell script for perfect window arrangement"""
    
    # Calculate optimal window sizes based on screen
    screen_width = screen_info['width']
    screen_height = screen_info['height']
    
    # Different layouts based on screen size
    if screen_width >= 2560:  # 4K or ultra-wide
        layout = "ultra_wide"
        window_width = (screen_width - 120) // 3
        window_height = (screen_height - 100) // 2
        positions = [
            (60, 50),                                    # Top-left
            (60 + window_width + 20, 50),               # Top-middle
            (60 + (window_width + 20)*2, 50),           # Top-right
            (60, 50 + window_height + 20),              # Bottom-left
            (60 + window_width + 20, 50 + window_height + 20), # Bottom-middle
        ]
    elif screen_width >= 1920:  # Full HD
        layout = "full_hd"
        window_width = (screen_width - 100) // 2
        window_height = (screen_height - 120) // 3
        positions = [
            (50, 40),                                    # Top-left
            (50 + window_width + 20, 40),               # Top-right
            (50, 40 + window_height + 20),              # Middle-left
            (50 + window_width + 20, 40 + window_height + 20), # Middle-right
            (50 + window_width//2, 40 + (window_height + 20)*2) # Bottom-center
        ]
    else:  # Smaller screens
        layout = "compact"
        window_width = (screen_width - 80) // 2
        window_height = (screen_height - 100) // 3
        positions = [
            (20, 20),                                    # Top-left
            (20 + window_width + 20, 20),               # Top-right
            (20, 20 + window_height + 20),              # Middle-left
            (20 + window_width + 20, 20 + window_height + 20), # Middle-right
            (20 + window_width//2, 20 + (window_height + 20)*2) # Bottom-center
        ]
    
    ps_script = f'''
# Advanced Chrome Window Arranger
# Layout: {layout}
# Screen: {screen_width}x{screen_height}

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
    public const uint SWP_NOZORDER = 0x0004;
    public static readonly IntPtr HWND_TOP = new IntPtr(0);
    public static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);
    
    public const int SW_SHOW = 5;
    public const int SW_RESTORE = 9;
}}
"@

Write-Host "Advanced Chrome Window Arranger" -ForegroundColor Cyan
Write-Host "Layout: {layout}" -ForegroundColor Yellow
Write-Host "Screen: {screen_width}x{screen_height}" -ForegroundColor Yellow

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
        
        if ($title.ToString() -like "*Chrome*" -and $title.ToString() -like "*Beat The Rug*") {{
            $chromeWindows.Add($hwnd)
            Write-Host "Found Chrome window: $($title.ToString().Substring(0, [Math]::Min(50, $title.ToString().Length)))" -ForegroundColor Green
        }}
    }}
    return $true
}}

[Win32]::EnumWindows($enumWindows, [IntPtr]::Zero)

Write-Host "Found $($chromeWindows.Count) Chrome windows" -ForegroundColor Green

if ($chromeWindows.Count -eq 0) {{
    Write-Host "No Chrome windows found. Make sure Chrome is running with Beat The Rug game." -ForegroundColor Red
    exit
}}

# Define positions
$positions = @(
    @{{X = {positions[0][0]}; Y = {positions[0][1]}}},
    @{{X = {positions[1][0]}; Y = {positions[1][1]}}},
    @{{X = {positions[2][0]}; Y = {positions[2][1]}}},
    @{{X = {positions[3][0]}; Y = {positions[3][1]}}},
    @{{X = {positions[4][0]}; Y = {positions[4][1]}}}
)

# Arrange windows with advanced positioning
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
        Write-Host "Positioned window $($i+1) at ($($pos.X), $($pos.Y)) - Size: $windowWidth x $windowHeight" -ForegroundColor Green
    }} else {{
        Write-Host "Failed to position window $($i+1)" -ForegroundColor Red
    }}
    
    # Small delay between windows
    Start-Sleep -Milliseconds 100
}}

Write-Host "Advanced window arrangement complete!" -ForegroundColor Green
Write-Host "All windows should now be perfectly arranged." -ForegroundColor Cyan
'''
    
    return ps_script

def arrange_windows_advanced():
    """Advanced window arrangement like emulator"""
    print("Advanced Chrome Window Arranger")
    print("=" * 50)
    
    # Get screen information
    screen_info = get_screen_info()
    print(f"Screen: {screen_info['width']}x{screen_info['height']}")
    print(f"Working area: {screen_info['working_width']}x{screen_info['working_height']}")
    
    # Find Chrome windows
    chrome_windows = find_chrome_windows()
    if not chrome_windows:
        print("No Chrome windows found. Make sure Chrome is running with Beat The Rug game.")
        return
    
    print(f"Found {len(chrome_windows)} Chrome windows")
    
    # Create and execute advanced arrangement script
    ps_script = create_advanced_arrangement_script(screen_info)
    
    try:
        result = subprocess.run([
            'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Advanced window arrangement completed successfully!")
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
        
        arrange_windows_advanced()
        
        print("\nTips:")
        print("   - Windows should now be perfectly arranged")
        print("   - Use Alt+Tab to switch between windows")
        print("   - Each window is optimized for monitoring")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is running with Beat The Rug game")

if __name__ == "__main__":
    main() 
 