@echo off
echo.
echo ========================================
echo    COMPLETE AUTO-SELL WORKFLOW
========================================
echo.
echo This will:
echo   1. Setup Chrome with Beat The Rug game
echo   2. Debug Chrome window detection
echo   3. Start simple auto-sell system
echo.
echo Starting complete workflow...
echo.

echo.
echo ========================================
echo    STEP 1: CHROME GAME SETUP
========================================
echo.
python ensure_chrome_game.py

echo.
echo ========================================
echo    STEP 2: CHROME WINDOW DEBUG
========================================
echo.
python check_chrome_windows.py

echo.
echo ========================================
echo    STEP 3: SIMPLE AUTO-SELL SYSTEM
========================================
echo.
echo Starting simple auto-sell system...
echo Press Ctrl+C to stop the auto-sell system
echo.
python simple_auto_sell.py

echo.
echo ========================================
echo    WORKFLOW COMPLETE
========================================
echo.
pause 