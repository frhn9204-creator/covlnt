@echo off
echo 🚀 Starting Standalone OmniRoute for OpenClaw
echo.
echo This is a smart model router that works independently
echo when your other models get exhausted.
echo.

cd /d "D:\open claw\workspace"

echo 📡 Starting OmniRoute server...
echo 📍 Server will run on: http://localhost:20128
echo 🔄 Health monitoring will track all providers
echo.

node omniroute_standalone.js

echo.
echo 🛑 OmniRoute stopped
pause