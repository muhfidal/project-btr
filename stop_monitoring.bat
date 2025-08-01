@echo off
echo.
echo ========================================
echo    STOPPING ALL MONITORING PROCESSES
echo ========================================
echo.

echo Stopping Chrome processes...
taskkill /f /im chrome.exe 2>nul
taskkill /f /im chrome.exe 2>nul

echo Stopping Python monitoring processes...
taskkill /f /im python.exe 2>nul

echo Cleaning up temporary files...
del /q monitor_account_*.py 2>nul

echo.
echo All monitoring processes stopped.
echo.
pause 