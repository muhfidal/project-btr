# Silent Chrome Launcher for 3 Accounts
# This script starts Chrome without showing CMD windows

Write-Host "Starting 3 Chrome instances silently..." -ForegroundColor Cyan

# Start Chrome for Muhfid (Port 9222)
Write-Host "Starting Muhfid (Port 9222)..." -ForegroundColor Green
Start-Process -FilePath "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList @(
    "--remote-debugging-port=9222",
    "--no-first-run",
    "--no-default-browser-check",
    "--user-data-dir=$env:LOCALAPPDATA\Google\Chrome\Debug_Muhfid",
    "--remote-allow-origins=*"
) -WindowStyle Hidden

# Start Chrome for aqil (Port 9223)
Write-Host "Starting aqil (Port 9223)..." -ForegroundColor Green
Start-Process -FilePath "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList @(
    "--remote-debugging-port=9223",
    "--no-first-run",
    "--no-default-browser-check",
    "--user-data-dir=$env:LOCALAPPDATA\Google\Chrome\Debug_aqil",
    "--remote-allow-origins=*"
) -WindowStyle Hidden

# Start Chrome for fhmxxid (Port 9224)
Write-Host "Starting fhmxxid (Port 9224)..." -ForegroundColor Green
Start-Process -FilePath "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList @(
    "--remote-debugging-port=9224",
    "--no-first-run",
    "--no-default-browser-check",
    "--user-data-dir=$env:LOCALAPPDATA\Google\Chrome\Debug_fhmxxid",
    "--remote-allow-origins=*"
) -WindowStyle Hidden

Write-Host "All 3 Chrome instances started silently!" -ForegroundColor Green
Write-Host "No CMD windows will appear." -ForegroundColor Yellow
Write-Host "Now you can run: python three_account_manager.py" -ForegroundColor Cyan 
 