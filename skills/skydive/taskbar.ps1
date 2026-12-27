# Taskbar button locator for Covlnt Skydive (Windows UI Automation).
# Prints a JSON list: [{name, appid, x, y, w, h}] where x..h is the button rect.
# Locates the taskbar's XAML island via Win32 window handles rather than UIA
# root children: UIA RootElement sometimes omits Shell_TrayWnd after the shell
# or an app switches foreground, while FindWindow + EnumChildWindows still work.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class CovlntTray {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc cb, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder sb, int n);
  public static IntPtr FindDescendant(IntPtr parent, string cls) {
    IntPtr found = IntPtr.Zero;
    EnumChildWindows(parent, delegate(IntPtr h, IntPtr l) {
      StringBuilder sb = new StringBuilder(256);
      GetClassName(h, sb, 256);
      if (sb.ToString() == cls) { found = h; return false; }
      return true;
    }, IntPtr.Zero);
    return found;
  }
}
"@
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$out = @()
try {
  $tray = [CovlntTray]::FindWindow('Shell_TrayWnd', $null)
  $site = [IntPtr]::Zero
  if ($tray -ne [IntPtr]::Zero) {
    $site = [CovlntTray]::FindDescendant($tray, 'Windows.UI.Input.InputSite.WindowClass')
    if ($site -eq [IntPtr]::Zero) {
      # Fallback for shells that expose the taskbar buttons directly under the tray.
      $site = $tray
    }
  }
  if ($site -ne [IntPtr]::Zero) {
    $el = [System.Windows.Automation.AutomationElement]::FromHandle($site)
    $cond = New-Object System.Windows.Automation.PropertyCondition(
      [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
      [System.Windows.Automation.ControlType]::Button)
    $all = $el.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
    foreach ($w in $all) {
      try {
        $id = [string]$w.Current.AutomationId
        if ($id.StartsWith('Appid:')) {
          $r = $w.Current.BoundingRectangle
          if ([double]::IsInfinity($r.X) -or [double]::IsInfinity($r.Y) -or $r.Width -le 0 -or $r.Height -le 0) { continue }
          $out += [pscustomobject]@{
            name = [string]$w.Current.Name
            appid = $id.Substring(6).Trim()
            x = [int]$r.X; y = [int]$r.Y; w = [int]$r.Width; h = [int]$r.Height
          }
        }
      } catch {}
    }
  }
} catch {
  $out = @()
}
ConvertTo-Json -InputObject @($out) -Compress
