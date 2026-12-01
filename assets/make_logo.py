"""Generate LocalPilot's small PNG and Windows ICO marks using only Python's stdlib."""
from __future__ import annotations

import struct
import zlib
from pathlib import Path


SIZE = 256
SUPERSAMPLE = 3
ROOT = Path(__file__).resolve().parent


def inside_round_rect(x: float, y: float, size: int, radius: float) -> bool:
    cx = min(max(x, radius), size - radius)
    cy = min(max(y, radius), size - radius)
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def inside_circle(x: float, y: float, cx: float, cy: float, radius: float) -> bool:
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def render() -> bytes:
    scale = SUPERSAMPLE
    bg = (17, 17, 17)
    petal = (255, 255, 255)
    center = (153, 153, 153)
    petals = ((128, 77), (179, 128), (128, 179), (77, 128))
    pixels = bytearray()
    for y in range(SIZE):
        pixels.append(0)
        for x in range(SIZE):
            counts = [0, 0, 0]
            for sy in range(scale):
                for sx in range(scale):
                    px = x + (sx + 0.5) / scale
                    py = y + (sy + 0.5) / scale
                    if inside_round_rect(px, py, SIZE, 48):
                        color = bg
                        if any(inside_circle(px, py, cx, cy, 35) for cx, cy in petals):
                            color = petal
                        if inside_circle(px, py, 128, 128, 14):
                            color = center
                        for i, value in enumerate(color):
                            counts[i] += value
            pixels.extend(round(channel / (scale * scale)) for channel in counts)
            pixels.append(255 if any(counts) else 0)
    signature = b"\x89PNG\r\n\x1a\n"
    return signature + png_chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)) + png_chunk(b"IDAT", zlib.compress(bytes(pixels), 9)) + png_chunk(b"IEND", b"")


def png_chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_svg() -> None:
    circles = "\n".join(f'<circle cx="{x}" cy="{y}" r="35" fill="#ffffff"/>' for x, y in ((128, 77), (179, 128), (128, 179), (77, 128)))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <rect width="256" height="256" rx="48" fill="#111111"/>
  {circles}
  <circle cx="128" cy="128" r="14" fill="#999999"/>
</svg>\n'''
    (ROOT / "localpilot.svg").write_text(svg, encoding="utf-8")


def write_ico(png: bytes) -> None:
    # Windows ICO can contain a PNG-compressed image. Keep the full-resolution
    # asset so Windows can choose the appropriate size at display time.
    directory = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22)
    (ROOT / "localpilot.ico").write_bytes(directory + entry + png)


if __name__ == "__main__":
    png = render()
    (ROOT / "localpilot.png").write_bytes(png)
    write_svg()
    write_ico(png)
