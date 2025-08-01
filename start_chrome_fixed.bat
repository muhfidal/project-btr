@echo off
echo.
echo ========================================
echo    STARTING 3 CHROME INSTANCES (FIXED)
echo ========================================
echo.
echo Starting Chrome for 3 accounts...
echo.

echo Starting Muhfid (Port 9222)...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --no-first-run --no-default-browser-check --user-data-dir="chrome_data_muhfid" --remote-allow-origins=*

echo Starting aqil (Port 9223)...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9223 --no-first-run --no-default-browser-check --user-data-dir="chrome_data_aqil" --remote-allow-origins=*

echo Starting fhmxxid (Port 9224)...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9224 --no-first-run --no-default-browser-check --user-data-dir="chrome_data_fhmxxid" --remote-allow-origins=*

echo.
echo All 3 Chrome instances started!
echo.
echo Now you can run: python three_account_manager.py
echo.
pause 