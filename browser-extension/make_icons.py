"""Generate simple PNG icons for the browser extension."""
import struct
import zlib
from pathlib import Path

BLUE = (37, 99, 235, 255)
WHITE = (255, 255, 255, 255)


def png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_icon(path: Path, size: int) -> None:
    raw = bytearray()
    cx = cy = size // 2
    radius = int(size * 0.38)
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            dx = x - cx
            dy = y - cy
            inside = dx * dx + dy * dy <= radius * radius
            row.extend(BLUE if inside else WHITE)
        raw.extend(row)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    data = png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + png_chunk(b"IEND", b"")
    signature = b"\x89PNG\r\n\x1a\n"
    path.write_bytes(signature + data)


def main() -> None:
    icons = Path(__file__).parent / "icons"
    icons.mkdir(exist_ok=True)
    for size in (16, 48, 128):
        write_icon(icons / f"icon{size}.png", size)
    print("Icons written to", icons)


if __name__ == "__main__":
    main()