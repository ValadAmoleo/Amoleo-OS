"""Turn a cartridge picture into the Game Boy Color file the X7 menu patch loads.

Layout (2560 bytes): sector 0 holds 4 palettes (32 bytes) then one attribute byte
per tile (110); sectors 1-4 hold the 110 tiles, loaded at VRAM bank 1 8800.
Copyright 2026. GPL-3.0-or-later.
"""
from __future__ import annotations
from PIL import Image

COLUMNS, ROWS = 10, 11          # 80 x 88 pixels
WIDTH, HEIGHT = COLUMNS * 8, ROWS * 8
FIRST_PALETTE = 4               # the menu's own text uses the low palettes
SIZE = 5 * 512


def file_name(rom_name: str) -> str:
    """8.3 name the cart code computes from the ROM's file name (djb2, 32-bit)."""
    value = 5381
    for byte in rom_name.encode('cp936', 'replace'):
        value = (value * 33 + byte) & 0xffffffff
    return f'{value:08X}.ART'


def _five(colour):
    return tuple((c * 31 + 127) // 255 for c in colour)


def _distance(a, b):
    return 2 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _four_colours(pixels):
    strip = Image.new('RGB', (len(pixels), 1))
    strip.putdata(pixels)
    reduced = strip.quantize(4, method=Image.Quantize.MEDIANCUT, kmeans=4).convert('RGB')
    colours = sorted(set(reduced.getdata()), key=sum)
    return (colours + [colours[-1]] * 4)[:4]


def _cost(tile, palette):
    return sum(min(_distance(p, c) for c in palette) for p in tile)


def encode(picture: Image.Image, background=(0, 0, 0)) -> tuple[bytes, Image.Image]:
    """Return the file bytes and a preview of what the cart will show."""
    fitted = picture.convert('RGBA')
    fitted.thumbnail((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (WIDTH, HEIGHT), background + (255,))
    canvas.alpha_composite(fitted, ((WIDTH - fitted.width) // 2, (HEIGHT - fitted.height) // 2))
    canvas = canvas.convert('RGB')
    tiles = [list(canvas.crop((x * 8, y * 8, x * 8 + 8, y * 8 + 8)).getdata())
             for y in range(ROWS) for x in range(COLUMNS)]
    # Start the four palettes from tiles of different brightness, then refine.
    order = sorted(range(len(tiles)), key=lambda i: sum(map(sum, tiles[i])))
    groups = [order[i * len(order) // 4:(i + 1) * len(order) // 4] for i in range(4)]
    for _ in range(6):
        palettes = [_four_colours([p for i in g for p in tiles[i]]) if g else [background] * 4
                    for g in groups]
        choice = [min(range(4), key=lambda n: _cost(t, palettes[n])) for t in tiles]
        groups = [[i for i, c in enumerate(choice) if c == n] for n in range(4)]

    head = bytearray()
    for palette in palettes:
        for colour in palette:
            r, g, b = _five(colour)
            head += (r | g << 5 | b << 10).to_bytes(2, 'little')
    head += bytes(0x08 | (FIRST_PALETTE + n) for n in choice)        # bit 3: VRAM bank 1

    data = bytearray()
    preview = Image.new('RGB', (WIDTH, HEIGHT))
    for index, (tile, number) in enumerate(zip(tiles, choice)):
        palette = palettes[number]
        shades = [min(range(4), key=lambda s: _distance(p, palette[s])) for p in tile]
        for row in range(8):
            line = shades[row * 8:row * 8 + 8]
            for bit in (0, 1):
                data.append(sum(((s >> bit) & 1) << (7 - x) for x, s in enumerate(line)))
        for i, shade in enumerate(shades):
            colour = tuple(c * 255 // 31 for c in _five(palette[shade]))
            preview.putpixel((index % COLUMNS * 8 + i % 8, index // COLUMNS * 8 + i // 8), colour)
    out = bytes(head).ljust(512, b'\0') + bytes(data).ljust(SIZE - 512, b'\0')
    return out, preview
