# Simple Chrome Window Arranger PowerShell Script
# This script arranges 5 Chrome windows in a grid layout

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public class Win32 {
    [DllImport("user32.dll")]
    public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    
    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    
    [DllImport("user32.dll")]
    public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder lpString, int nMaxCount);
    
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);
    
    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);
    
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    
    public const uint SWP_SHOWWINDOW = 0x0040;
    public static readonly IntPtr HWND_TOP = new IntPtr(0);
    
    public const int SM_CXSCREEN = 0;
    public const int SM_CYSCREEN = 1;
}

public class ChromeWindow {
    public IntPtr Handle { get; set; }
    public string Title { get; set; }
}
"@

# Get screen resolution using Windows API
$screenWidth = [Win32]::GetSystemMetrics([Win32]::SM_CXSCREEN)
$screenHeight = [Win32]::GetSystemMetrics([Win32]::SM_CYSCREEN)

Write-Host "Screen size: ${screenWidth}x${screenHeight}" -ForegroundColor Cyan

# Calculate window dimensions
$windowWidth = ($screenWidth - 100) / 2
$windowHeight = ($screenHeight - 150) / 3

Write-Host "Window size: ${windowWidth}x${windowHeight}" -ForegroundColor Cyan

# Find Chrome windows
$chromeWindows = New-Object System.Collections.ArrayList

$enumWindows = {
    param([IntPtr]$hwnd, [IntPtr]$lParam)
    
    if ([Win32]::IsWindowVisible($hwnd)) {
        $title = New-Object System.Text.StringBuilder 256
        [Win32]::GetWindowText($hwnd, $title, 256)
        
        if ($title.ToString() -like "*Chrome*" -and $title.ToString() -like "*Beat The Rug*") {
            $chromeWindows.Add([ChromeWindow]@{
                Handle = $hwnd
                Title = $title.ToString()
            })
        }
    }
    return $true
}

Write-Host "Finding Chrome windows..." -ForegroundColor Yellow
[Win32]::EnumWindows($enumWindows, [IntPtr]::Zero)

Write-Host "Found $($chromeWindows.Count) Chrome windows" -ForegroundColor Green

if ($chromeWindows.Count -eq 0) {
    Write-Host "No Chrome windows found. Make sure Chrome is running with Beat The Rug game." -ForegroundColor Red
    exit
}

# Define positions for 5 windows
$positions = @(
    @{X = 50; Y = 50},                                    # Top-left
    @{X = 50 + $windowWidth + 20; Y = 50},               # Top-right
    @{X = 50; Y = 50 + $windowHeight + 20},              # Middle-left
    @{X = 50 + $windowWidth + 20; Y = 50 + $windowHeight + 20}, # Middle-right
    @{X = 50 + $windowWidth/2; Y = 50 + ($windowHeight + 20)*2} # Bottom-center
)

# Arrange windows
for ($i = 0; $i -lt [Math]::Min(5, $chromeWindows.Count); $i++) {
    $window = $chromeWindows[$i]
    $pos = $positions[$i]
    
    $result = [Win32]::SetWindowPos(
        $window.Handle,
        [Win32]::HWND_TOP,
        [int]$pos.X,
        [int]$pos.Y,
        [int]$windowWidth,
        [int]$windowHeight,
        [Win32]::SWP_SHOWWINDOW
    )
    
    if ($result) {
        Write-Host "Positioned window $($i+1): $($window.Title.Substring(0, [Math]::Min(30, $window.Title.Length)))... at ($($pos.X), $($pos.Y))" -ForegroundColor Green
    } else {
        Write-Host "Failed to position window $($i+1)" -ForegroundColor Red
    }
}

Write-Host "Window arrangement complete!" -ForegroundColor Green
Write-Host "Tips:" -ForegroundColor Cyan
Write-Host "   - Use Alt+Tab to switch between windows" -ForegroundColor White
Write-Host "   - Each window is now optimized for monitoring" -ForegroundColor White
Write-Host "   - Run this script again if windows get moved" -ForegroundColor White 
 