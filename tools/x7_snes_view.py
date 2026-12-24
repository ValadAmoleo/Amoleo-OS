"""Full screens for the GB X7 menu's SNES mode: manual pages, a box's sides and About this game's screenshots.

A screen is 512 by 224 in the SNES's high resolution, whose dots are half as wide as usual: 896 cells of 16 by 8 dots, each with
one of eight palettes of 15 colours. A picture is in a folder of its own, SYSTEM/SLOT/<MANUALS or BOXES>/SNES/<hash>/PAGE<n>, as
SCREEN00.BIN, all of it, and then the zoomed screens, row by row. PAGE001 up are a manual's pages, or a box's front, right,
back, left, top and underside, and PAGE201 up the screenshots.

A file is blocks of 5120 bytes as x7_snes.py's are (128 for the Game Boy, 4992 of data). The data, one block after another:
    0 how many pages there are, 1 zoomed screens across, 2 and down, 3 how many blocks; 4 and 6 how many bytes of tiles (words):
    those of the top 14 rows and of the bottom 14, each counted from a clear cell; 64 the palettes, 320 the map, 32 by 28
    words; 2112 the tiles, 64 bytes a cell.
Copyright 2026. GPL-3.0-or-later.
"""
from __future__ import annotations
from pathlib import Path

import numpy as np
from PIL import Image

import x7_snes

WIDTH, HEIGHT = 256, 224                    # in dots of the usual width
ACROSS, DOWN = 32, 28
DATA = x7_snes.SIZE - 128
TILES_AT = 2112
SHOTS = 201
STEP = 224, 192                             # from one zoomed screen to the next, at most
LONG, READING = 480, 384                    # a zoomed side's longer edge, and a zoomed page's width
MOST_ROWS = 3
WEIGHTS = np.array(x7_snes.SEEN, np.float32)


def _palette(pixels):
    """15 colours of five bits for (n, 3) pixels."""
    if len(pixels) > 6000:
        pixels = pixels[::len(pixels) // 6000 + 1]
    few = np.unique(pixels, axis=0)
    if len(few) <= 15:
        return np.concatenate([few, np.repeat(few[:1], 15 - len(few), 0)])
    strip = Image.fromarray(pixels[None].astype(np.uint8))
    found = np.array(strip.quantize(15, Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE).getpalette()[:45], np.uint8).reshape(-1, 3)
    return np.concatenate([found, np.repeat(found[:1], 15 - len(found), 0)])


def _five(colours):
    return np.round(np.round(np.asarray(colours, np.float32) * 31 / 255) * 255 / 31).astype(np.uint8)


def _away(cells, palette):
    """(each dot's nearest colour, how far off it is), for (cells, dots, 3)."""
    gap = cells[:, :, None].astype(np.float32) - palette[None, None].astype(np.float32)
    far = (gap * gap) @ WEIGHTS
    near = far.argmin(2)
    return near, np.take_along_axis(far, near[..., None], 2)[..., 0]


def _tiles(cell):
    """The two tiles of 8 by 8 dots, four bits each, of a cell's colours (128, row by row)."""
    out = bytearray()
    for half in cell.reshape(8, 2, 8).swapaxes(0, 1):
        bits = np.packbits(half[..., None] >> np.arange(4) & 1, axis=1)[:, 0]      # (row, plane)
        out += bits[:, :2].tobytes() + bits[:, 2:].tobytes()
    return bytes(out)


def encode(picture, pages=1, grid=(0, 0)):
    """A picture of 512 by 224: (the file, how it looks)."""
    assert picture.size == (WIDTH * 2, HEIGHT)
    solid = _five(np.asarray(picture.convert('RGB')))
    cells = solid.reshape(DOWN, 8, ACROSS, 16, 3).swapaxes(1, 2).reshape(ACROSS * DOWN, 128, 3)
    drawn = cells.reshape(len(cells), -1).any(1)                    # the others are black: clear
    palettes, which = np.zeros((8, 15, 3), np.uint8), np.zeros(len(cells), int)
    if drawn.any():
        some, means = cells[drawn], cells[drawn].astype(np.float32).mean(1)
        # cells to start each palette from, as unlike as can be
        seeds = [int(np.abs(means - np.median(means, 0)).sum(1).argmin())]
        away = ((means - means[seeds[0]]) ** 2) @ WEIGHTS
        for _ in range(7):
            seeds.append(int(away.argmax()))
            away = np.minimum(away, ((means - means[seeds[-1]]) ** 2) @ WEIGHTS)
        chosen = np.stack([((means - means[seed]) ** 2) @ WEIGHTS for seed in seeds]).argmin(0)
        best = None
        for _ in range(7):
            wrong, found = [], []
            for n in range(8):
                own = some[chosen == n]
                if not len(own):                                    # it gets the cell that is worst off
                    own = some[[int(best[2].argmax())]] if best else some[:1]
                found.append(_five(_palette(own.reshape(-1, 3))))
                wrong.append(_away(some[:, ::3], found[-1])[1].sum(1))
            wrong = np.stack(wrong)
            total = wrong.min(0).sum()
            if best is None or total < best[0]:
                best = total, found, wrong.min(0), wrong.argmin(0)
            if (wrong.argmin(0) == chosen).all():
                break
            chosen = wrong.argmin(0)
        palettes, which[drawn] = np.stack(best[1]), best[3]
    head, places = bytearray(TILES_AT), []
    shown, halves = np.zeros_like(cells), []
    for n, palette in enumerate(palettes):
        for m, colour in enumerate(palette, 1):
            head[64 + n * 32 + m * 2:66 + n * 32 + m * 2] = x7_snes.word(tuple(int(c) for c in colour)).to_bytes(2, 'little')
    for half in range(2):
        known, tiles = {bytes(64): 0}, bytearray(64)
        for at in range(half * 448, half * 448 + 448):
            place = 0
            if drawn[at]:
                near = _away(cells[at:at + 1], palettes[which[at]])[0][0]
                shown[at] = palettes[which[at]][near]
                made = _tiles(near + 1)
                place = known.setdefault(made, len(tiles) // 64)
                if place == len(tiles) // 64:
                    tiles += made
            places.append(place * 2 | int(which[at]) << 10)
        if len(tiles) > 448 * 64:                                   # none is clear: the last takes that one's place
            tiles[:64] = tiles[448 * 64:]
            del tiles[448 * 64:]
            places[-448:] = [at & ~1023 if at & 1023 == 896 else at for at in places[-448:]]
        halves.append(bytes(tiles))
    head[320:320 + 1792] = b''.join(at.to_bytes(2, 'little') for at in places)
    blocks = -(-(TILES_AT + len(halves[0]) + len(halves[1])) // DATA)
    head[:4] = bytes([pages, *grid, blocks])
    head[4:8] = b''.join(len(half).to_bytes(2, 'little') for half in halves)
    data = (bytes(head) + halves[0] + halves[1]).ljust(blocks * DATA, b'\0')
    file = b''.join(x7_snes.balanced(b'AO'.ljust(128, b'\0') + data[at:at + DATA]) for at in range(0, len(data), DATA))
    look = shown.reshape(DOWN, ACROSS, 8, 16, 3).swapaxes(1, 2).reshape(HEIGHT, WIDTH * 2, 3)
    return file, Image.fromarray(look)


def _screen(picture, width, height, smooth=True):
    """The picture at that size, in dots of the usual width, in the middle of a black screen as wide, or wider."""
    how = Image.Resampling.LANCZOS if smooth else Image.Resampling.NEAREST
    small = picture.convert('RGB').resize((width * 2, height), how)
    out = Image.new('RGB', (max(WIDTH, width) * 2, max(HEIGHT, height)))
    out.paste(small, ((out.width - small.width) // 4 * 2, (out.height - small.height) // 2))
    return out


def _steps(size, screen, step):
    count = 1 if size <= screen else 1 + -(-(size - screen) // step)
    return [n * (size - screen) // max(1, count - 1) for n in range(count)]


def screens(picture, page=False):
    """(all of the picture and then the zoomed screens, how many of those across and down)."""
    scale = min(WIDTH / picture.width, HEIGHT / picture.height)
    whole = _screen(picture, max(1, round(picture.width * scale)), max(1, round(picture.height * scale)))
    scale = READING / picture.width if page else LONG / max(picture.size)
    scale = min(scale, (HEIGHT + (MOST_ROWS - 1) * STEP[1]) / picture.height)
    large = _screen(picture, max(1, round(picture.width * scale)), max(1, round(picture.height * scale)))
    across, down = _steps(large.width // 2, WIDTH, STEP[0]), _steps(large.height, HEIGHT, STEP[1])
    zoomed = [large.crop((x * 2, y, (x + WIDTH) * 2, y + HEIGHT)) for y in down for x in across]
    return [whole, *zoomed], (len(across), len(down))


def page_files(page, pages, pictures, grid=(0, 0)):
    """{where in the folder: file} for the screens of one page."""
    return {f'PAGE{page:03d}/SCREEN{n:02d}.BIN': encode(picture, pages, grid)[0] for n, picture in enumerate(pictures)}


def write(folders, files):
    for folder in folders:
        for name, data in files.items():
            place = Path(folder) / name
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(data)


def shot(picture):
    """A console's screen, half as large again."""
    return _screen(picture, 240, 216) if picture.size == (160, 144) else screens(picture)[0][0]


def shot_files(pictures):
    """About this game's screenshots."""
    files = {}
    for page, picture in enumerate(pictures, SHOTS):
        files.update(page_files(page, len(pictures), [shot(picture)]))
    return files
