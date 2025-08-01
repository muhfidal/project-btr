@echo off
echo.
echo ========================================
echo    MONITORING AUTO-SELL CONNECTOR
========================================
echo.
echo This system will:
echo   - Connect to existing monitoring system
echo   - Detect sell signals automatically
echo   - Trigger auto-sell for all accounts
echo   - Use pyautogui for clicking (no selenium)
echo   - Show detailed success/failure summary
echo   - Include timestamps for better tracking
echo.
echo Starting monitoring auto-sell connector...
echo.

python connect_to_monitoring.py

echo.
echo ========================================
echo    MONITORING CONNECTOR COMPLETE
========================================
echo.
pause 