@echo off
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --no-first-run --no-default-browser-check --user-data-dir="%LOCALAPPDATA%\Google\Chrome\Debug_Muhfid" --remote-allow-origins=*
exit 