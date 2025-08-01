@echo off
echo.
echo ========================================
echo    MULTI-ACCOUNT PREDICTION MONITOR
echo ========================================
echo.
echo Step 1: Starting Chrome instances...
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
echo Waiting for Chrome instances to start...
timeout /t 5 /nobreak >nul

echo.
echo Step 2: Arranging Chrome windows...
echo.
echo Arranging Chrome windows like Telegram (compact, no overlap)...
python compact_telegram_arranger.py

echo.
echo Step 3: Starting monitoring...
echo.
echo Accounts to monitor:
echo 1. Muhfid (Port 9222)
echo 2. aqil (Port 9223) 
echo 3. fhmxxid (Port 9224)
echo 4. yoyoanzx (Port 9225)
echo 5. ekaniv (Port 9226)
echo.
echo Press any key to start monitoring...
pause >nul

echo.
echo Starting multi-account manager...
python multi_account_manager.py

echo.
echo Monitoring finished.
pause 
 