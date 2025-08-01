@echo off
echo.
echo ========================================
echo    THREE ACCOUNT MONITORING SYSTEM
echo ========================================
echo.
echo Step 1: Starting Chrome instances (SILENT)...
echo.
echo Starting Chrome for 3 accounts silently...
echo No CMD windows will appear!
echo.

python start_chrome_simple.py

echo.
echo Waiting for Chrome instances to start...
timeout /t 5 /nobreak >nul

echo.
echo Step 2: Arranging Chrome windows...
echo.
echo Arranging 3 Chrome windows ultra compactly on the right side...
python ultra_compact_arranger.py

echo.
echo Step 3: Starting monitoring...
echo.
echo Accounts to monitor:
echo   - Muhfid (Port 9222)
echo   - aqil (Port 9223)  
echo   - fhmxxid (Port 9224)
echo.

echo Starting 3 accounts monitoring...
python three_account_manager.py

echo.
echo ========================================
echo    MONITORING COMPLETE
echo ========================================
echo.
pause 

