@echo off
echo.
echo ========================================
echo    STARTING ALL CHROME INSTANCES
echo ========================================
echo.
echo Starting Chrome for all accounts...
echo.

echo Starting Muhfid (Port 9222)...
start "" "start_chrome_muhfid.bat"

echo Starting aqil (Port 9223)...
start "" "start_chrome_aqil.bat"

echo Starting fhmxxid (Port 9224)...
start "" "start_chrome_fhmxxid.bat"

echo Starting yoyoanzx (Port 9225)...
start "" "start_chrome_yoyoanzx.bat"

echo Starting ekaniv (Port 9226)...
start "" "start_chrome_ekaniv.bat"

echo.
echo All Chrome instances started!
echo.
echo Now you can run: python multi_account_manager.py
echo.
pause 
 