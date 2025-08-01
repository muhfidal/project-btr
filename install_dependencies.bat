@echo off
echo.
echo ========================================
echo    INSTALLING DEPENDENCIES
========================================
echo.
echo Installing required packages...
echo.

echo Installing pyautogui...
pip install pyautogui

echo.
echo Installing pywin32...
pip install pywin32

echo.
echo Installing opencv-python (for pyautogui)...
pip install opencv-python

echo.
echo Installing pillow (for pyautogui)...
pip install pillow

echo.
echo ========================================
echo    DEPENDENCIES INSTALLED
========================================
echo.
echo All required packages have been installed!
echo You can now run the auto-sell system.
echo.
pause 