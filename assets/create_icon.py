"""Generate the Android launcher icon with Python's standard library only."""
from pathlib import Path
import struct
import zlib

SIZE = 512

def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(
        ">I", zlib.crc32(kind + data) & 0xffffffff
    )

def pixel(x, y):
    color = (16, 33, 49)
    # Soft background panel.
    if 40 <= x < 472 and 40 <= y < 472:
        color = (30, 59, 74)
    # House roof and trim.
    if 103 <= y <= 271 and abs(x - 256) <= (y - 103) * 1.09:
        color = (79, 210, 190)
    if 151 <= x <= 361 and 261 <= y <= 410:
        color = (246, 235, 211)
    if 145 <= x <= 367 and 257 <= y <= 272:
        color = (32, 116, 108)
    # Front door and windows.
    if 231 <= x <= 282 and 326 <= y <= 410:
        color = (43, 94, 104)
    if 177 <= x <= 217 and 299 <= y <= 348:
        color = (99, 170, 198)
    if 298 <= x <= 338 and 299 <= y <= 348:
        color = (99, 170, 198)
    if 40 <= x < 472 and 422 <= y <= 435:
        color = (79, 210, 190)
    return color

def main():
    data = bytearray()
    for y in range(SIZE):
        data.append(0)
        for x in range(SIZE):
            data.extend(pixel(x, y))
    hdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr) + chunk(
        b"IDAT", zlib.compress(bytes(data), 9)
    ) + chunk(b"IEND", b"")
    target = Path(__file__).resolve().parent / "icon.png"
    target.write_bytes(png)
    print(f"Generated {target} ({len(png)} bytes)")

if __name__ == "__main__":
    main()
