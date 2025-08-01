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

def create_compact_three_script(screen_info):
    """Create compact three window arrangement script - right side only"""
    
    screen_width = screen_info['width']
    screen_height = screen_info['height']
    working_width = screen_info['working_width']
    working_height = screen_info['working_height']
    
    # Calculate compact layout for right side only
    # Leave space on the left for other applications
    left_margin = 300  # Leave 300px on the left for other apps
    right_margin = 5   # Small margin on the right
    top_margin = 5
    margin_between = 3  # Very small margin between windows
    
    # Calculate available width for 3 windows
    available_width = working_width - left_margin - right_margin
    window_width = (available_width - 2 * margin_between) // 3  # 3 windows, 2 margins between
    window_height = working_height - 2 * top_margin
    
    # Compact positions on the right side
    positions = [
        (left_margin, top_margin),                                    # Left window
        (left_margin + window_width + margin_between, top_margin),    # Middle window
        (left_margin + (window_width + margin_between) * 2, top_margin), # Right window
    ]
    
    layout = "compact_right_side"
    
    ps_script = f'''
# Compact Three Window Arranger (Right Side Only)
# Layout: {layout}
# Screen: {screen_width}x{screen_height}
# Working Area: {working_width}x{working_height}
# Left margin: {left_margin}px (space for other apps)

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

Write-Host "Compact Three Window Arranger (Right Side)" -ForegroundColor Cyan
Write-Host "Layout: {layout}" -ForegroundColor Yellow
Write-Host "Screen: {screen_width}x{screen_height}" -ForegroundColor Yellow
Write-Host "Working Area: {working_width}x{working_height}" -ForegroundColor Yellow
Write-Host "Left margin: {left_margin}px (space for other apps)" -ForegroundColor Yellow

$chromeWindows = New-Object System.Collections.ArrayList
$windowWidth = {window_width}
$windowHeight = {window_height}

Write-Host "Window size: $windowWidth x $windowHeight" -ForegroundColor Cyan
Write-Host "Available width: {available_width}px" -ForegroundColor Cyan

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

# Define compact positions on the right side
$positions = @(
    @{{X = {positions[0][0]}; Y = {positions[0][1]}}},
    @{{X = {positions[1][0]}; Y = {positions[1][1]}}},
    @{{X = {positions[2][0]}; Y = {positions[2][1]}}}
)

Write-Host "Arranging 3 windows compactly on the right side..." -ForegroundColor Cyan

# Arrange exactly 3 windows compactly on the right side
for ($i = 0; $i -lt [Math]::Min(3, $chromeWindows.Count); $i++) {{
    $window = $chromeWindows[$i]
    $pos = $positions[$i]
    
    # Show and restore window
    [Win32]::ShowWindow($window, [Win32]::SW_RESTORE)
    [Win32]::SetForegroundWindow($window)
    [Win32]::BringWindowToTop($window)
    
    # Set window position and size with compact precision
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
        Write-Host "Window $($i+1) positioned at ($($pos.X), $($pos.Y)) - Size: $windowWidth x $windowHeight" -ForegroundColor Green
    }} else {{
        Write-Host "Failed to position window $($i+1)" -ForegroundColor Red
    }}
    
    # Small delay between windows for smooth arrangement
    Start-Sleep -Milliseconds 100
}}

Write-Host "Compact three window arrangement complete!" -ForegroundColor Green
Write-Host "All 3 windows are now compactly arranged on the right side!" -ForegroundColor Cyan
Write-Host "Left side has {left_margin}px space for other applications!" -ForegroundColor Yellow
'''
    
    return ps_script

def arrange_compact_three():
    """Compact three window arrangement on the right side"""
    print("Compact Three Window Arranger (Right Side)")
    print("=" * 60)
    
    # Get screen information
    screen_info = get_screen_info()
    print(f"Screen: {screen_info['width']}x{screen_info['height']}")
    print(f"Working Area: {screen_info['working_width']}x{screen_info['working_height']}")
    
    # Create and execute compact arrangement script
    ps_script = create_compact_three_script(screen_info)
    
    try:
        result = subprocess.run([
            'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Compact three window arrangement completed successfully!")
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
        
        arrange_compact_three()
        
        print("\nTips:")
        print("   - 3 windows are now compactly arranged on the right side")
        print("   - Left side has 300px space for other applications")
        print("   - No wasted space on the right")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is running")

if __name__ == "__main__":
    main() 
 