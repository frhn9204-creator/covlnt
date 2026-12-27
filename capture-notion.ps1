Add-Type -AssemblyName System.Drawing.Common
Add-Type -AssemblyName System.Windows.Forms

$notion = Get-Process -Name "Notion" -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -match "Calendar|Notion" } | Select-Object -First 1
if (-not $notion) { Write-Output "No Notion window found"; exit }
$hwnd = $notion.MainWindowHandle
Write-Output "Window handle: $hwnd Title: $($notion.MainWindowTitle)"

$sig = @"
[DllImport("user32.dll")]
public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
[DllImport("user32.dll")]
public static extern bool IsIconic(IntPtr hWnd);
[DllImport("user32.dll")]
public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
[DllImport("user32.dll")]
public static extern bool SetForegroundWindow(IntPtr hWnd);
public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
"@
$win32 = Add-Type -MemberDefinition $sig -Name NativeMethods -Namespace Win32Interop -PassThru -ErrorAction Stop

$rectObj = New-Object Win32Interop.NativeMethods+RECT
$win32::GetWindowRect($hwnd, [ref]$rectObj)
$width = $rectObj.Right - $rectObj.Left
$height = $rectObj.Bottom - $rectObj.Top
Write-Output "Rect: L=$($rectObj.Left) T=$($rectObj.Top) W=$width H=$height"

if ($win32::IsIconic($hwnd)) { $win32::ShowWindow($hwnd, 9) }
$win32::SetForegroundWindow($hwnd)

Start-Sleep -Milliseconds 500

$size = New-Object System.Drawing.Size($width, $height)
$bmp = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bmp)
$graphics.CopyFromScreen($rectObj.Left, $rectObj.Top, 0, 0, $size)
$graphics.Dispose()

$outPath = "D:\open claw\workspace\notion-shot.png"
$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

Write-Output "Saved: $outPath"
if (Test-Path $outPath) { $file = Get-Item $outPath; Write-Output "Size: $($file.Length) bytes" } else { Write-Output "FILE NOT SAVED" }
