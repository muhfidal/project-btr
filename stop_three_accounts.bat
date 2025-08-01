@echo off
echo.
echo ========================================
echo    STOPPING THREE ACCOUNT MONITORING
echo ========================================
echo.

echo Stopping Chrome processes...
taskkill /f /im chrome.exe 2>nul
echo ✅ Chrome processes stopped

echo.
echo Stopping Python monitoring processes...
taskkill /f /im python.exe 2>nul
echo ✅ Python processes stopped

echo.
echo Cleaning up temporary files...
if exist "monitor_*.py" del "monitor_*.py"
echo ✅ Temporary files cleaned

echo.
echo ========================================
echo    ALL PROCESSES STOPPED
echo ========================================
echo.
pause 
 