using System;
using System.Runtime.InteropServices;
using System.Diagnostics;

public class NotionDebug {
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")]
    public static extern int GetWindowTextLength(IntPtr hWnd);

    public static void Main() {
        foreach (Process p in Process.GetProcessesByName("Notion")) {
            try {
                IntPtr hwnd = p.MainWindowHandle;
                string title = p.MainWindowTitle;
                string vis = IsWindowVisible(hwnd) ? "VISIBLE" : "hidden";
                Console.WriteLine("PID=" + p.Id + " HWND=" + hwnd + " Title=" + title + " Visible=" + vis + " Responding=" + p.Responding);
            } catch (Exception ex) {
                Console.WriteLine("PID=" + p.Id + " ERROR=" + ex.Message);
            }
        }
    }
}
