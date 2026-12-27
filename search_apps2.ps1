$items = New-Object System.Collections.Generic.List[PSObject]

# Search desktop
$desktop = Join-Path $env:USERPROFILE "Desktop"
if (Test-Path $desktop) {
    Get-ChildItem -Path $desktop -ErrorAction SilentlyContinue | ForEach-Object {
        $name = $_.Name
        if ($name -match 'oblint|coblm|cobalt|oblivion|obsidian|omni|freellm|tap|router') {
            $items.Add([pscustomobject]@{Location="Desktop"; Name=$name; FullName=$_.FullName})
        }
    }
}

# Search workspace
$ws = "D:\open claw\workspace"
if (Test-Path $ws) {
    Get-ChildItem -Path $ws -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
        $name = $_.Name
        if ($name -match 'oblint|coblm|cobalt|oblivion|obsidian|omni|freellm|tap|router' -and $_.Extension -in @('.exe', '.bat', '.cmd', '.ps1', '.js', '.lnk')) {
            $items.Add([pscustomobject]@{Location="Workspace"; Name=$name; FullName=$_.FullName})
        }
    }
}

# Search start menu
$sm1 = "C:\ProgramData\Microsoft\Windows\Start Menu\Programs"
$sm2 = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
foreach ($path in @($sm1, $sm2)) {
    if (Test-Path $path) {
        Get-ChildItem -Path $path -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
            $name = $_.Name
            if ($name -match 'oblint|coblm|cobalt|oblivion|obsidian|omni|freellm|tap|router') {
                $items.Add([pscustomobject]@{Location="StartMenu"; Name=$name; FullName=$_.FullName})
            }
        }
    }
}

# Search Program Files dirs
foreach ($pf in @("C:\Program Files", "C:\Program Files (x86)")) {
    if (Test-Path $pf) {
        Get-ChildItem -Path $pf -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $name = $_.Name
            if ($name -match 'oblint|coblm|cobalt|oblivion|obsidian|omni|freellm|tap|router') {
                $items.Add([pscustomobject]@{Location="ProgramFiles"; Name=$name; FullName=$_.FullName})
            }
        }
    }
}

# Search for any exe with these names
foreach ($root in @("C:\", "D:\")) {
    if (Test-Path $root) {
        Get-ChildItem -Path $root -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
            $_.Extension -eq '.exe' -and ($_.Name -match 'oblint|coblm|cobalt|oblivion|obsidian|tap|router')
        } | ForEach-Object {
            $items.Add([pscustomobject]@{Location="EXE:$root"; Name=$_.Name; FullName=$_.FullName})
        }
    }
}

if ($items.Count -gt 0) {
    $items | Format-Table Location, Name, FullName -AutoSize -Wrap
} else {
    Write-Host "No matching items found."
}