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

def create_telegram_perfect_script(screen_info):
    """Create perfect Telegram-style arrangement script"""
    
    screen_width = screen_info['width']
    screen_height = screen_info['height']
    working_width = screen_info['working_width']
    working_height = screen_info['working_height']
    
    # Calculate perfect spacing for 5 windows (like Telegram)
    # Leave space for taskbar and other applications
    margin = 5  # Very small margin for tight spacing
    top_margin = 5
    left_margin = 5
    
    if screen_width >= 1920:  # Full HD or higher
        # Telegram style: 5 windows in a perfect grid
        # Calculate window size to fit perfectly
        window_width = (working_width - 6 * margin) // 3  # 3 columns
        window_height = (working_height - 3 * margin) // 2  # 2 rows
        
        # Perfect Telegram-style positions
        positions = [
            (left_margin, top_margin),                                    # Top-left
            (left_margin + window_width + margin, top_margin),            # Top-middle
            (left_margin + (window_width + margin) * 2, top_margin),      # Top-right
            (left_margin + window_width//2, top_margin + window_height + margin), # Bottom-left (centered)
            (left_margin + window_width//2 + window_width + margin, top_margin + window_height + margin), # Bottom-right (centered)
        ]
        
        layout = "telegram_perfect"
    else:  # Smaller screens
        # Compact layout
        window_width = (working_width - 3 * margin) // 2
        window_height = (working_height - 4 * margin) // 3
        
        positions = [
            (left_margin, top_margin),                                    # Top-left
            (left_margin + window_width + margin, top_margin),            # Top-right
            (left_margin, top_margin + window_height + margin),           # Middle-left
            (left_margin + window_width + margin, top_margin + window_height + margin), # Middle-right
            (left_margin + window_width//2, top_margin + (window_height + margin) * 2) # Bottom-center
        ]
        
        layout = "compact"
    
    ps_script = f'''
# Telegram Perfect Window Arranger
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

Write-Host "Telegram Perfect Window Arranger" -ForegroundColor Cyan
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

# Define perfect Telegram-style positions (no overlap)
$positions = @(
    @{{X = {positions[0][0]}; Y = {positions[0][1]}}},
    @{{X = {positions[1][0]}; Y = {positions[1][1]}}},
    @{{X = {positions[2][0]}; Y = {positions[2][1]}}},
    @{{X = {positions[3][0]}; Y = {positions[3][1]}}},
    @{{X = {positions[4][0]}; Y = {positions[4][1]}}}
)

Write-Host "Arranging windows in perfect Telegram style..." -ForegroundColor Cyan

# Arrange windows with perfect spacing (like Telegram)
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
    Start-Sleep -Milliseconds 100
}}

Write-Host "Perfect Telegram-style arrangement complete!" -ForegroundColor Green
Write-Host "All windows should now be perfectly arranged like Telegram!" -ForegroundColor Cyan
'''
    
    return ps_script

def arrange_windows_telegram_perfect():
    """Perfect Telegram-style window arrangement"""
    print("Telegram Perfect Window Arranger")
    print("=" * 50)
    
    # Get screen information
    screen_info = get_screen_info()
    print(f"Screen: {screen_info['width']}x{screen_info['height']}")
    print(f"Working Area: {screen_info['working_width']}x{screen_info['working_height']}")
    
    # Create and execute perfect Telegram-style arrangement script
    ps_script = create_telegram_perfect_script(screen_info)
    
    try:
        result = subprocess.run([
            'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Perfect Telegram-style arrangement completed successfully!")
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
        
        arrange_windows_telegram_perfect()
        
        print("\nTips:")
        print("   - Windows should now be perfectly arranged like Telegram")
        print("   - No overlap with other applications")
        print("   - Perfect spacing and alignment")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is running")

if __name__ == "__main__":
    main() 
 