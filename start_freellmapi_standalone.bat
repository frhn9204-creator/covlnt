@echo off
echo 🚀 Starting Freellmapi Smart Router...
echo.
echo This is a smart model router for freellmapi's free AI platform.
echo It automatically routes requests to available providers with intelligent fallback.
echo.

cd /d "D:\open claw\workspace"

echo 📡 Starting Freellmapi router server...
echo 📍 Server will run on: http://localhost:20129
echo 🔄 Health monitoring will track all providers
echo.

node freellmapi_standalone.js

echo.
echo 🛑 Freellmapi Router stopped
pause