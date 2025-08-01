@echo off
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9223 --no-first-run --no-default-browser-check --user-data-dir="%LOCALAPPDATA%\Google\Chrome\Debug_aqil" --remote-allow-origins=*
exit 