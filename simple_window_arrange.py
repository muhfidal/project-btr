import subprocess
import time
import sys

def get_screen_size():
    """Get screen resolution using PowerShell"""
    try:
        result = subprocess.run([
            'powershell', '-Command', 
            'Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Screen]::PrimaryScreen.Bounds'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            # Parse the output to get width and height
            output = result.stdout.strip()
            # Extract width and height from the output
            if 'Width=' in output and 'Height=' in output:
                width = int(output.split('Width=')[1].split(',')[0])
                height = int(output.split('Height=')[1].split(',')[0])
                return width, height
    except:
        pass
    
    # Fallback to default values
    return 1920, 1080

def find_chrome_windows():
    """Find Chrome windows using PowerShell"""
    try:
        result = subprocess.run([
            'powershell', '-Command',
            'Get-Process chrome | Where-Object {$_.MainWindowTitle -like "*Beat The Rug*"} | Select-Object -First 5'
        ], capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            return True
    except:
        pass
    
    return False

def arrange_windows_simple():
    """Simple window arrangement using PowerShell"""
    print("Simple Chrome Window Arranger")
    print("=" * 40)
    
    # Get screen size
    width, height = get_screen_size()
    print(f"Screen size: {width}x{height}")
    
    # Calculate window dimensions
    window_width = (width - 100) // 2
    window_height = (height - 150) // 3
    
    print(f"Window size: {window_width}x{window_height}")
    
    # Check if Chrome is running
    if not find_chrome_windows():
        print("No Chrome windows found. Make sure Chrome is running with Beat The Rug game.")
        return
    
    print("Found Chrome windows. Arranging...")
    
    # PowerShell script to arrange windows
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
        
        public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
        
        public const uint SWP_SHOWWINDOW = 0x0040;
        public static readonly IntPtr HWND_TOP = new IntPtr(0);
    }}
"@

    $chromeWindows = New-Object System.Collections.ArrayList
    $windowWidth = {window_width}
    $windowHeight = {window_height}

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

    $positions = @(
        @{{X = 50; Y = 50}},
        @{{X = 50 + $windowWidth + 20; Y = 50}},
        @{{X = 50; Y = 50 + $windowHeight + 20}},
        @{{X = 50 + $windowWidth + 20; Y = 50 + $windowHeight + 20}},
        @{{X = 50 + $windowWidth/2; Y = 50 + ($windowHeight + 20)*2}}
    )

    for ($i = 0; $i -lt [Math]::Min(5, $chromeWindows.Count); $i++) {{
        $window = $chromeWindows[$i]
        $pos = $positions[$i]
        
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
            Write-Host "Positioned window $($i+1) at ($($pos.X), $($pos.Y))" -ForegroundColor Green
        }}
    }}

    Write-Host "Window arrangement complete!" -ForegroundColor Green
    '''
    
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

def main():
    """Main function"""
    try:
        print("Waiting for Chrome windows to load...")
        time.sleep(3)
        
        arrange_windows_simple()
        
        print("Tips:")
        print("   - Use Alt+Tab to switch between windows")
        print("   - Each window is now optimized for monitoring")
        print("   - Run this script again if windows get moved")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Chrome is running with Beat The Rug game")

if __name__ == "__main__":
    main() 
 