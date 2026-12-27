Add-Type -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public class DpiScreenshot {
    [DllImport("user32.dll")] public static extern IntPtr GetDC(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr hwnd, IntPtr hdc);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleDC(IntPtr hdc);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleBitmap(IntPtr hdc, int w, int h);
    [DllImport("gdi32.dll")] public static extern IntPtr SelectObject(IntPtr hdc, IntPtr obj);
    [DllImport("gdi32.dll")] public static extern bool BitBlt(IntPtr hdcDest, int xDest, int yDest, int wDest, int hDest, IntPtr hdcSrc, int xSrc, int ySrc, int rop);
    [DllImport("gdi32.dll")] public static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] public static extern bool DeleteDC(IntPtr hdc);
    [DllImport("gdi32.dll")] public static extern int GetDeviceCaps(IntPtr hdc, int index);
    [DllImport("shcore.dll")] public static extern int SetProcessDpiAwareness(int value);

    public static void Capture(string path) {
        SetProcessDpiAwareness(2);
        IntPtr desktopDc = GetDC(IntPtr.Zero);
        int width = GetDeviceCaps(desktopDc, 118);
        int height = GetDeviceCaps(desktopDc, 117);
        if (width == 0 || height == 0) { width = 1920; height = 1080; }

        IntPtr memDc = CreateCompatibleDC(desktopDc);
        IntPtr bmp = CreateCompatibleBitmap(desktopDc, width, height);
        IntPtr oldBmp = SelectObject(memDc, bmp);
        BitBlt(memDc, 0, 0, width, height, desktopDc, 0, 0, 0x00CC0020);

        using (Bitmap b = Image.FromHbitmap(bmp)) {
            b.Save(path, ImageFormat.Png);
        }

        SelectObject(memDc, oldBmp);
        DeleteObject(bmp);
        DeleteDC(memDc);
        ReleaseDC(IntPtr.Zero, desktopDc);
        Console.WriteLine("Captured " + width + "x" + height + " to " + path);
    }
}
"@ -ReferencedAssemblies System.Drawing

[DpiScreenshot]::Capture("D:\open claw\workspace\full-screenshot.png")
