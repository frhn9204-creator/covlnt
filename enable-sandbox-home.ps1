# Enable Windows Sandbox on Windows 11 Home
# Run this script as Administrator in PowerShell

Write-Host "=== Enabling Windows Sandbox on Windows 11 Home ===" -ForegroundColor Cyan

# Step 1: Find the required container packages
$sandboxPkg = Get-ChildItem "C:\Windows\servicing\Packages\Microsoft-Windows-Containers-Sandbox-Package~*.mum" -ErrorAction SilentlyContinue
$containerPkg = Get-ChildItem "C:\Windows\servicing\Packages\Microsoft-Windows-Containers-Package~*.mum" -ErrorAction SilentlyContinue

if (-not $sandboxPkg -or -not $containerPkg) {
    Write-Host "ERROR: Required sandbox packages not found on this system." -ForegroundColor Red
    Write-Host "Your Windows build may not support this workaround." -ForegroundColor Red
    exit 1
}

Write-Host "Found $($sandboxPkg.Count) sandbox package(s) and $($containerPkg.Count) container package(s)" -ForegroundColor Green

# Step 2: Install the packages using DISM
Write-Host "`nInstalling packages (this may take a few minutes)..." -ForegroundColor Yellow

foreach ($pkg in $containerPkg) {
    Write-Host "  Installing: $($pkg.Name)" -ForegroundColor Gray
    dism /online /add-package /packagepath:"$($pkg.FullName)" /norestart 2>&1 | Out-Null
}

foreach ($pkg in $sandboxPkg) {
    Write-Host "  Installing: $($pkg.Name)" -ForegroundColor Gray
    dism /online /add-package /packagepath:"$($pkg.FullName)" /norestart 2>&1 | Out-Null
}

# Step 3: Enable the Windows Sandbox feature
Write-Host "`nEnabling Containers-DisposableClientVM feature..." -ForegroundColor Yellow
dism /online /enable-feature /featurename:Containers-DisposableClientVM /all /norestart 2>&1

# Step 4: Check if restart is needed
Write-Host "`n=== Done! ===" -ForegroundColor Cyan
Write-Host "A RESTART IS REQUIRED for Windows Sandbox to work." -ForegroundColor Yellow
Write-Host ""

$restart = Read-Host "Restart now? (Y/N)"
if ($restart -eq 'Y' -or $restart -eq 'y') {
    Write-Host "Restarting in 5 seconds..." -ForegroundColor Red
    Start-Sleep -Seconds 5
    Restart-Computer
} else {
    Write-Host "Please restart manually before using Windows Sandbox." -ForegroundColor Yellow
}
