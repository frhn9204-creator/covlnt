using System;
using System.Runtime.InteropServices;
using System.Text;
using System.Diagnostics;
using System.IO;

public class Win32 {
    [DllImport("user32.dll")]
    public static extern IntPtr FindWindow(IntPtr lpClassName, string lpWindowName);
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")]
    public static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")]
    public static extern int GetWindowTextLength(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
    public struct RECT { public int Left, Top, Right, Bottom; }

    public static void Main() {
        string logPath = @"D:\open claw\workspace\win32-log.txt";
        try {
            File.WriteAllText(logPath, "Starting...\n");
            foreach (Process p in Process.GetProcessesByName("Notion")) {
                try {
                    IntPtr hwnd = p.MainWindowHandle;
                    string title = p.MainWindowTitle;
                    bool vis = IsWindowVisible(hwnd);
                    File.AppendAllText(logPath, "PID=" + p.Id + " HWND=" + hwnd + " Title=[" + title + "] Visible=" + vis + " Responding=" + p.Responding + "\n");
                } catch (Exception ex) {
                    File.AppendAllText(logPath, "PID=" + p.Id + " ERR=" + ex.Message + "\n");
                }
            }
            IntPtr foundWnd = FindWindow(IntPtr.Zero, "Event Calendar");
            File.AppendAllText(logPath, "FindWindow Event Calendar => HWND=" + foundWnd + "\n");
            File.AppendAllText(logPath, "Done.\n");
        } catch (Exception ex) {
            try { File.WriteAllText(logPath, "FATAL: " + ex.Message + "\n" + ex.StackTrace + "\n"); } catch {}
        }
    }
}
