@echo off
echo 🚀 Installing OmniRoute System...
echo.

:: Create installation directory
set INSTALL_DIR=%APPDATA%\OpenClaw-OmniRoute
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

echo 📁 Creating installation directory...
xcopy /E /I /Y "D:\open claw\workspace" "%INSTALL_DIR%"

:: Create desktop shortcut
set DESKTOP_SHORTCUT=%USERPROFILE%\Desktop\OmniRoute.lnk
echo 🖥️ Creating desktop shortcut...

:: Create VBScript to create shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%TEMP%\create_shortcut.vbs"
echo sLinkFile = "%DESKTOP_SHORTCUT%" >> "%TEMP%\create_shortcut.vbs"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%TEMP%\create_shortcut.vbs"
echo oLink.TargetPath = "%INSTALL_DIR%\start_omniroute_standalone.bat" >> "%TEMP%\create_shortcut.vbs"
echo oLink.WorkingDirectory = "%INSTALL_DIR%" >> "%TEMP%\create_shortcut.vbs"
echo oLink.Description = "OpenClaw OmniRoute Smart Router" >> "%TEMP%\create_shortcut.vbs"
echo oLink.Save >> "%TEMP%\create_shortcut.vbs"

:: Run the VBScript
cscript "%TEMP%\create_shortcut.vbs" >nul 2>&1
del "%TEMP%\create_shortcut.vbs"

:: Add to PATH (optional)
set PATH=%PATH%;%INSTALL_DIR%

echo ✅ Installation complete!
echo.
echo 🎯 You can now start OmniRoute from:
echo    1. Desktop: Double-click "OmniRoute" shortcut
echo    2. Command line: cd "%INSTALL_DIR%" && start_omniroute_standalone.bat
echo    3. Anywhere: omniroute (if PATH was updated)
echo.
echo 📍 Installation directory: %INSTALL_DIR%
echo 🌐 OmniRoute will run on: http://localhost:20128
echo.
pause