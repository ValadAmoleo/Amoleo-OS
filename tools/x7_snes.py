"""Cartridge pictures for the SNES version of the GB X7 menu, on a Super Game Boy.

Each is 5120 bytes, as the menu sends it to the SNES (see x7-menu/snes/shelf.asm): 48 bytes of which the first
16 and the 64 words after are the menu's to fill in, 32 bytes of colours from 16, and 156 tiles of 16 colours from
128, 12 across and 13 down. Word 4 makes the words of the file add up to 0."""
from PIL import Image

WIDTH, HEIGHT = 96, 104
SIZE = 5120


def word(colour):
    r, g, b = (round(c * 31 / 255) for c in colour)
    return r | g << 5 | b << 10


def tile(px):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            for plane, at in enumerate((y * 2, y * 2 + 1, 16 + y * 2, 17 + y * 2)):
                out[at] |= (px[y * 8 + x] >> plane & 1) << 7 - x
    return bytes(out)


def balanced(block):
    """With its word 4 set, so that all of them add up to 0."""
    block = bytearray(block)
    block[4:6] = bytes(2)
    block[4:6] = (-sum(int.from_bytes(block[i:i + 2], 'little') for i in range(0, len(block), 2)) & 0xffff).to_bytes(2, 'little')
    return bytes(block)


def pack(picture, across, down, colours=15):
    """RGBA, `across` tiles by `down`, 156 in all: (block, preview)."""
    assert picture.size == (across * 8, down * 8) and across * down == 156
    picture = picture.convert('RGBA')
    mask = picture.getchannel('A').point(lambda a: 255 if a > 127 else 0)
    solid = Image.new('RGBA', picture.size, (0, 0, 0, 255))
    solid.alpha_composite(picture)
    solid = solid.convert('RGB')
    palette = sorted({colour for colour, on in zip(solid.getdata(), mask.getdata()) if on})
    if len(palette) <= colours:                         # as it is
        px = [(palette.index(colour) + 1 if on else 0) for colour, on in zip(solid.getdata(), mask.getdata())]
    else:
        few = solid.quantize(colours, Image.Quantize.MEDIANCUT, kmeans=4, dither=Image.Dither.NONE)
        palette = few.getpalette()[:colours * 3]
        palette = [tuple(palette[i:i + 3]) for i in range(0, len(palette), 3)]
        px = [(v + 1 if on else 0) for v, on in zip(few.getdata(), mask.getdata())]
    out = bytearray(b'AO'.ljust(128, b'\0'))
    for n, colour in enumerate(palette, 1):
        out[16 + n * 2:18 + n * 2] = word(colour).to_bytes(2, 'little')
    for y in range(down):
        for x in range(across):
            out += tile([px[(y * 8 + v) * across * 8 + x * 8 + u] for v in range(8) for u in range(8)])
    preview = Image.new('RGB', picture.size)
    preview.putdata([tuple((c * 31 + 127) // 255 * 255 // 31 for c in palette[v - 1]) if v else (0, 0, 0) for v in px])
    return balanced(out.ljust(SIZE, b'\0')), preview


def encode(picture):
    """A cartridge, already WIDTH across or near it."""
    canvas = Image.new('RGBA', (WIDTH, HEIGHT))
    if picture.width > WIDTH or picture.height > HEIGHT:
        picture = picture.copy()
        picture.thumbnail((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    canvas.alpha_composite(picture.convert('RGBA'), ((WIDTH - picture.width) // 2, HEIGHT - picture.height))
    return pack(canvas, WIDTH // 8, HEIGHT // 8)
