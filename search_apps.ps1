$results = New-Object System.Collections.Generic.List[PSObject]

# Search Start Menu
$startMenuPaths = @(
    "C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
    "$env:APPDATA\Microsoft\Windows\Start Menu\Programs"
)
foreach ($path in $startMenuPaths) {
    if (Test-Path $path) {
        Get-ChildItem -Path $path -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -match 'oblint|coblm|cobalt|oblivion|obsidian|tap|omni|freellm') {
                $results.Add([pscustomobject]@{Type="StartMenu"; Name=$_.Name; FullName=$_.FullName})
            }
        }
    }
}

# Search Program Files
foreach ($pf in @("C:\Program Files", "C:\Program Files (x86)")) {
    if (Test-Path $pf) {
        Get-ChildItem -Path $pf -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -match 'oblint|coblm|cobalt|oblivion|obsidian|tap|omni|freellm') {
                $results.Add([pscustomobject]@{Type="ProgramDir"; Name=$_.Name; FullName=$_.FullName})
            }
        }
    }
}

# Search desktop
$desktop = Join-Path $env:USERPROFILE "Desktop"
if (Test-Path $desktop) {
    Get-ChildItem -Path $desktop -ErrorAction SilentlyContinue | ForEach-Object {
        if ($_.Name -match 'oblint|coblm|cobalt|oblivion|obsidian|tap|omni|freellm') {
            $results.Add([pscustomobject]@{Type="Desktop"; Name=$_.Name; FullName=$_.FullName})
        }
    }
}

# Search workspace
$ws = "D:\open claw\workspace"
if (Test-Path $ws) {
    Get-ChildItem -Path $ws -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in @('.exe', '.bat', '.cmd') } | ForEach-Object {
        if ($_.Name -match 'oblint|coblm|cobalt|oblivion|obsidian|tap|omni|freellm') {
            $results.Add([pscustomobject]@{Type="Workspace"; Name=$_.Name; FullName=$_.FullName})
        }
    }
}

$results | Format-Table -AutoSize