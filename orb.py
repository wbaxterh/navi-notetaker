"""Display RGBA artwork on a Windows desktop, preserving wing opacity."""
import ctypes as c
from ctypes.wintypes import HANDLE, POINT, SIZE
from pathlib import Path

from PIL import Image, ImageDraw


user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
user.GetParent.restype = gdi.CreateCompatibleDC.restype = HANDLE
gdi.CreateDIBSection.restype = gdi.SelectObject.restype = HANDLE


def load(style):
    name = "planet.png" if style == "planet" else "orb.png"
    with Image.open(Path(__file__).with_name(name)) as image:
        return image.convert("RGBA")


def paint(window, image, label, color):
    if label:
        image = image.copy()
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((67, 147, 113, 167), radius=6, fill="#172047")
        draw.text((90, 157), label, anchor="mm", fill=color)

    # Tk owns the inner client HWND. Windows composites the outer frame.
    hwnd = HANDLE(user.GetParent(HANDLE(window.winfo_id())))
    style = user.GetWindowLongW(hwnd, -20)
    if not style & 0x80000:  # WS_EX_LAYERED
        user.SetWindowLongW(hwnd, -20, style | 0x80000)

    dc = HANDLE(gdi.CreateCompatibleDC(None))
    if not dc:
        raise c.WinError(c.get_last_error())
    bitmap = previous = None
    try:
        # BITMAPINFOHEADER, negative height for top-down rows, 32-bit BGRA.
        header = (c.c_int32 * 10)(40, image.width, -image.height, 1 | (32 << 16))
        bits = c.c_void_p()
        bitmap = HANDLE(gdi.CreateDIBSection(dc, c.byref(header), 0, c.byref(bits), None, 0))
        if not bitmap or not bits:
            raise c.WinError(c.get_last_error())
        previous = HANDLE(gdi.SelectObject(dc, bitmap))
        data = image.convert("RGBa").tobytes("raw", "BGRa")
        c.memmove(bits, data, len(data))
        blend = (c.c_ubyte * 4)(0, 0, 255, 1)  # AC_SRC_OVER, per-pixel alpha
        if not user.UpdateLayeredWindow(hwnd, None, None, c.byref(SIZE(*image.size)), dc,
                                        c.byref(POINT()), 0, c.byref(blend), 2):
            raise c.WinError(c.get_last_error())
    finally:
        if previous:
            gdi.SelectObject(dc, previous)
        if bitmap:
            gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)
