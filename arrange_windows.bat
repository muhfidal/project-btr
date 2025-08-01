@echo off
echo.
echo ========================================
echo    CHROME WINDOW ARRANGER
echo ========================================
echo.
echo Arranging 5 Chrome windows in grid layout...
echo.

powershell -ExecutionPolicy Bypass -File "arrange_windows.ps1"

echo.
echo Window arrangement complete!
echo.
pause 