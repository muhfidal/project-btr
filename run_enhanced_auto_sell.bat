@echo off
echo.
echo ========================================
echo    ENHANCED AUTO-SELL SYSTEM
========================================
echo.
echo This system will:
echo   - Handle multiple sell signals simultaneously
echo   - Use pyautogui for clicking (no selenium needed)
echo   - Use queue system for reliable execution
echo   - Click SELL in ALL Chrome windows
echo   - Prevent duplicate signals
echo   - Show detailed success/failure summary
echo.
echo Starting enhanced auto-sell system...
echo.

python enhanced_auto_sell.py

echo.
echo ========================================
echo    ENHANCED AUTO-SELL COMPLETE
========================================
echo.
pause 