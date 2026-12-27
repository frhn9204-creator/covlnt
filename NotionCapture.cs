using System;
using System.Runtime.InteropServices;
using System.Drawing;
using System.Drawing.Imaging;
using System.Diagnostics;

public class NotionCapture {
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
    public static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);

    public struct RECT { public int Left, Top, Right, Bottom; }

    public static void Main() {
        // Search by title containing "Calendar" or "Notion"
        IntPtr hWnd = IntPtr.Zero;
        foreach (Process p in Process.GetProcessesByName("Notion")) {
            try {
                string title = p.MainWindowTitle;
                if (!string.IsNullOrEmpty(title) && (title.Contains("Calendar") || title.Contains("Notion"))) {
                    hWnd = p.MainWindowHandle;
                    Console.WriteLine("Found via Process: PID=" + p.Id + " HWND=" + hWnd + " TITLE=" + title);
                    break;
                }
            } catch {}
        }
        if (hWnd == IntPtr.Zero) {
            hWnd = FindWindow(IntPtr.Zero, "Event Calendar");
            Console.WriteLine("Found via FindWindow: HWND=" + hWnd);
        }
        if (hWnd == IntPtr.Zero) {
            Console.WriteLine("Window not found!");
            return;
        }

        if (IsIconic(hWnd)) ShowWindow(hWnd, 9); // SW_RESTORE
        SetForegroundWindow(hWnd);

        // Get window bounds
        RECT rect;
        GetWindowRect(hWnd, out rect);
        int width = rect.Right - rect.Left;
        int height = rect.Bottom - rect.Top;
        Console.WriteLine("Window rect: L=" + rect.Left + " T=" + rect.Top + " W=" + width + " H=" + height);

        // Capture
        Bitmap bmp = new Bitmap(width, height, PixelFormat.Format32bppArgb);
        using (Graphics g = Graphics.FromImage(bmp)) {
            g.CopyFromScreen(rect.Left, rect.Top, 0, 0, new Size(width, height), CopyPixelOperation.SourceCopy);
        }
        string outPath = @"D:\open claw\workspace\notion-shot.png";
        bmp.Save(outPath, ImageFormat.Png);
        bmp.Dispose();
        Console.WriteLine("Saved: " + outPath);
    }
}
