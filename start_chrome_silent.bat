@echo off
echo.
echo ========================================
echo    STARTING 3 CHROME INSTANCES (SILENT)
echo ========================================
echo.
echo Starting Chrome for 3 accounts silently...
echo No CMD windows will appear!
echo.

powershell -ExecutionPolicy Bypass -File "start_chrome_silent.ps1"

echo.
echo ========================================
echo    CHROME STARTED SUCCESSFULLY
echo ========================================
echo.
echo All 3 Chrome instances are now running!
echo No CMD windows are visible.
echo.
echo Now you can run: python three_account_manager.py
echo.
pause 
 