import subprocess
import time
import sys
import json

def find_chrome_windows():
    """Find Chrome windows with retry"""
    max_retries = 10
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            # Try to find any Chrome windows
            result = subprocess.run([
                'powershell', '-Command',
                'Get-Process chrome | Where-Object {$_.MainWindowTitle -ne ""} | Select-Object Id, ProcessName, MainWindowTitle | ConvertTo-Json'
            ], capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout.strip():
                windows = json.loads(result.stdout)
                if isinstance(windows, list) and len(windows) > 0:
                    print(f"Found {len(windows)} Chrome windows on attempt {attempt + 1}")
                    return windows
                elif isinstance(windows, dict):
                    print(f"Found 1 Chrome window on attempt {attempt + 1}")
                    return [windows]
            
            print(f"Attempt {attempt + 1}: No Chrome windows found, retrying in {retry_delay} seconds...")
            time.sleep(retry_delay)
            
        except Exception as e:
            print(f"Attempt {attempt + 1}: Error - {e}")
            time.sleep(retry_delay)
    
    return []

def get_screen_info():
    """Get screen information"""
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

def create_arrangement_script(screen_info):
    """Create arrangement script"""
    screen_width = screen_info['width']
    screen_height = screen_info['height']
    
    # Calculate window sizes
    if screen_width >= 1920:  # Full HD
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

Write-Host "Arranging Chrome windows..." -ForegroundColor Cyan

$chromeWindows = New-Object System.Collections.ArrayList
$windowWidth = {window_width}
$windowHeight = {window_height}

# Find Chrome windows
$enumWindows = {{
    param([IntPtr]$hwnd, [IntPtr]$lParam)
    
    if ([Win32]::IsWindowVisible($hwnd)) {{
        $title = New-Object System.Text.StringBuilder 256
        [Win32]::GetWindowText($hwnd, $title, 256)
        $titleStr = $title.ToString()
        
        if ($titleStr -like "*Chrome*" -and $titleStr -ne "") {{
            $chromeWindows.Add($hwnd)
            Write-Host "Found: $($titleStr.Substring(0, [Math]::Min(40, $titleStr.Length)))" -ForegroundColor Green
        }}
    }}
    return $true
}}

[Win32]::EnumWindows($enumWindows, [IntPtr]::Zero)

Write-Host "Total Chrome windows found: $($chromeWindows.Count)" -ForegroundColor Yellow

if ($chromeWindows.Count -eq 0) {{
    Write-Host "No Chrome windows found!" -ForegroundColor Red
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
    }} else {{
        Write-Host "Failed to position window $($i+1)" -ForegroundColor Red
    }}
    
    Start-Sleep -Milliseconds 300
}}

Write-Host "Window arrangement complete!" -ForegroundColor Green
'''
    
    return ps_script

def main():
    """Main function with retry logic"""
    print("Wait and Arrange Chrome Windows")
    print("=" * 40)
    
    # Get screen info
    screen_info = get_screen_info()
    print(f"Screen: {screen_info['width']}x{screen_info['height']}")
    
    # Wait for Chrome windows
    print("Waiting for Chrome windows to appear...")
    chrome_windows = find_chrome_windows()
    
    if not chrome_windows:
        print("No Chrome windows found after all retries!")
        print("Make sure Chrome is running.")
        return
    
    print(f"Successfully found {len(chrome_windows)} Chrome windows")
    
    # Create and execute arrangement script
    ps_script = create_arrangement_script(screen_info)
    
    try:
        result = subprocess.run([
            'powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Window arrangement completed successfully!")
            print(result.stdout)
        else:
            print("Error arranging windows:")
            print(result.stderr)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 
 