@echo off
echo Starting OmniRoute Gateway...
echo.
echo This may take a few minutes for first-time installation...
echo.

cd /d C:\Users\farha\.omniroute

echo Installing OmniRoute via npx...
npx -y omniroute@latest --config config.json

pause