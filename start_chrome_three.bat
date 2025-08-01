@echo off
echo.
echo ========================================
echo    STARTING 3 CHROME INSTANCES
echo ========================================
echo.
echo Starting Chrome for 3 accounts...
echo.

echo Starting Muhfid (Port 9222)...
start "" "start_chrome_muhfid.bat"

echo Starting aqil (Port 9223)...
start "" "start_chrome_aqil.bat"

echo Starting fhmxxid (Port 9224)...
start "" "start_chrome_fhmxxid.bat"

echo.
echo All 3 Chrome instances started!
echo.
echo Now you can run: python three_account_manager.py
echo.
pause 
 