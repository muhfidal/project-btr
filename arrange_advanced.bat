@echo off
echo.
echo ========================================
echo    ADVANCED WINDOW ARRANGER
echo ========================================
echo.
echo Choose layout:
echo 1. 2x3 Grid (default)
echo 2. 3x2 Grid
echo 3. Cross Layout
echo 4. Compact Layout
echo.
set /p choice="Enter choice (1-4): "

if "%choice%"=="1" set layout=2x3
if "%choice%"=="2" set layout=3x2
if "%choice%"=="3" set layout=cross
if "%choice%"=="4" set layout=compact
if "%choice%"=="" set layout=2x3

echo.
echo Using layout: %layout%
echo.

python advanced_window_manager.py %layout%

echo.
echo Window arrangement complete!
echo.
pause 
 