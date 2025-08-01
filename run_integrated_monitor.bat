@echo off
echo.
echo ========================================
echo    INTEGRATED MONITOR WITH AUTO-SELL
========================================
echo.
echo This system will:
echo   - Handle multiple sell signals simultaneously
echo   - Use pyautogui for clicking (no selenium needed)
echo   - Use queue system for reliable execution
echo   - Click SELL in ALL Chrome windows
echo   - Prevent duplicate signals
echo   - Show detailed success/failure summary
echo   - Include timestamps for better tracking
echo   - Simulate sell signals from log pattern
echo.
echo Starting integrated monitor with auto-sell...
echo.

python integrated_monitor_with_auto_sell.py

echo.
echo ========================================
echo    INTEGRATED MONITOR COMPLETE
========================================
echo.
pause 