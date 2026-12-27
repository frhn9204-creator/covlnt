@echo off
title My Assistant Chat UI
cd /d "%~dp0chat-ui"
set PORT=8733
echo.
echo ====================================================
echo   My Assistant Chat UI
echo ====================================================
echo.
echo   Local Web Interface: http://127.0.0.1:8733
echo.
echo   Keep this window open while using the chat UI.
echo ====================================================
echo.
node server.js
pause
