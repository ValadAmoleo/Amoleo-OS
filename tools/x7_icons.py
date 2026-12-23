"""Icons for the tags of a game, above its cartridge in the EverDrive GB X7 menu.

usage: x7_icons.py --art <card or folder with SYSTEM/SLOT/CARTS/X7> --roms <folder of games>

Reads the tags described in docs/TAGS.md (source tags in names, region and feature files in
the game's folder) and writes the icons into art files that already exist, in bytes that the
picture leaves unused. convert_labels.py --target x7 does the same as it makes the art, so
this is for adding icons to older art, or after changing tags. It can be run again.

In the art file: sector 0 has the icons' palette at 142 (4 colours) and at 150 how many tiles
they take. The tiles are in the spare end of the colour tiles, and, in greys for an original
Game Boy, in the spare ends of the greys. That console has no use for the symbols in UNUSED, so
its strip is without them; how many tiles it takes, plus 1, is at 151 (0 in older art: the same).
Copyright 2026. GPL-3.0-or-later.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

import gbc_art

PALETTE, COUNT, GREY_COUNT, MOST = 142, 150, 151, 16
COLOUR_TILES = 5 * 512 + 110 * 16
GREY_TILES = [512 + 0x370 + i * 16 for i in range(8)] + [512 + 0x770 + i * 16 for i in range(8)]

SOURCES = (('Wii Disc', 'SET'), ('Wii', 'WII U'), ('3DS', '3DS'), ('Switch', 'NSO'), ('Steam', 'STEAM'),
           ('Evercade', 'EVER'), ('Itch', 'ITCH'), ('No-Intro', ''), ('Sonic Advance +', 'SET'),
           ('Pokemon Box', 'SET'), ('Teenage', 'SET'), ('Charlie', 'SET'))
INNER = ('Collection', 'Remix', 'Anthology')
REGIONS = {'japan': 1, 'japanese': 1, 'usa': 2, 'english': 2, 'europe': 3, 'pal': 3, 'germany': 4, 'german': 4,
           'france': 5, 'french': 5, 'italy': 6, 'italian': 6, 'spain': 7, 'spanish': 7, 'korea': 8, 'china': 9,
           'australia': 10, 'world': 11}
COUNTRIES = ('japan', 'usa', 'europe', 'germany', 'france', 'italy', 'spain', 'korea', 'china', 'australia', 'world')
FEATURES = {'link cable supported': 'link', 'link cable supported - split screen': 'link',
            'link cable supported - single screen': 'link', 'real-time clock': 'clock', 'rumble support': 'rumble',
            'rumble support on pocket': 'rumble', 'motion sensor': 'motion', 'gbc enhanced': 'colour',
            'gbc compatible': 'colour', 'gba enhanced': 'advance', 'game boy player enhanced': 'player'}

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
RED, BLUE, GOLD, GREEN, SEA = (206, 30, 48), (40, 80, 200), (255, 206, 48), (20, 140, 70), (60, 130, 220)
PURPLE, AMBER = (130, 100, 220), (255, 160, 0)
INK = {'.': BLACK, 'w': WHITE, 'k': BLACK, 'r': RED, 'g': GREEN, 'b': BLUE, 'y': GOLD, 'p': PURPLE}
SYMBOLS = {                      # after the other menus' symbols, light on the black shelf
    'link': ('.........', 'ww.....ww', 'ww.....ww', 'wwwwwwwww', 'wwwwwwwww', 'ww.....ww', 'ww.....ww', '.........'),
    'clock': ('..wwwww..', '.w..w..w.', 'w...w...w', 'w...www.w', 'w.......w', 'w.......w', '.w.....w.', '..wwwww..'),
    'rumble': ('.........', '.w.www.w.', 'w..www..w', '.w.www.w.', 'w..www..w', '.w.www.w.', 'w..www..w', '.........'),
    'motion': ('..wwww.w.', '.w....ww.', '.w....www', '.w.......', '.......w.', 'www....w.', '.ww....w.', '.w.wwww..'),
    'colour': ('rrrrrrrrr', 'rrrrrrrrr', 'rrrrrrrrr', 'wwwwwwwww', 'wwwwwwwww', 'bbbbbbbbb', 'bbbbbbbbb', 'bbbbbbbbb'),
    'advance': ('.........', '.ppppppp.', 'ppwwwwwpp', 'p.wwwww.p', 'p.wwwww.p', '.pwwwwwp.', '.ppppppp.', '.........'),
    'player': ('..ppppp..', '.p...pp..', 'ppppp.p..', 'pwwwp.p..', 'pwwwp.p..', 'pwwwp.p..', 'pwwwpp...', 'ppppp....'),
}
UNUSED = 'colour', 'advance', 'player'        # by an original Game Boy
CROSSES = {'rumble': AMBER, 'motion': RED}      # what the X7 has no part for
LETTERS = {'3': 'ww. ..w .w. ..w ww.', 'D': 'ww. w.w w.w w.w ww.', 'S': '.ww w.. .w. ..w ww.', 'W': 'w.w w.w w.w www w.w',
           'I': 'www .w. .w. .w. www', 'U': 'w.w w.w w.w w.w www', 'N': 'ww. w.w w.w w.w w.w', 'O': '.w. w.w w.w w.w .w.',
           'T': 'www .w. .w. .w. .w.', 'E': 'www w.. ww. w.. www', 'A': '.w. w.w www w.w w.w', 'M': 'w.w www www w.w w.w',
           'V': 'w.w w.w w.w w.w .w.', 'R': 'ww. w.w ww. w.w w.w', 'C': '.ww w.. w.. w.. .ww', 'H': 'w.w w.w www w.w w.w'}


def source_of(tag):
    """What one tag says about where a copy came from: letters to show, '' for none, or None."""
    for word, shown in SOURCES:
        if tag.lower().startswith(word.lower()):
            return shown
    return 'SET' if any(word.lower() in tag.lower() for word in INNER) else None


def region_of(tag):
    """The regions a tag names, or () if it names anything else."""
    found = [REGIONS.get(part.strip().lower()) for part in re.split('[,&]', tag)]
    return tuple(found) if all(found) else ()


def plain_name(name, version=False):
    """The name as the menu shows it."""
    hidden = lambda tag: source_of(tag) is not None or version and region_of(tag)
    plain = re.sub(r'\[([^\]]*)\] *', lambda m: '' if hidden(m[1]) else m[0], name)
    return plain.rstrip(' -') or 'Original'


def tags_of(folder: Path, *names):
    """(regions, source, features) of a game: files in its folder, and tags in its names."""
    regions, source, features = (), None, []
    for file in sorted(folder.glob('[[]*].txt')) if folder else ():
        tag = file.name[1:-5].lower()
        if tag in FEATURES:
            if FEATURES[tag] not in features:
                features.append(FEATURES[tag])
        elif not regions and tag.split(',')[0].strip() in COUNTRIES:
            regions = tuple(REGIONS[p.strip()] for p in tag.split(',') if p.strip() in COUNTRIES)[:2]
    for name in names:                      # the last name is the most particular
        found = [source_of(tag) for tag in re.findall(r'\[([^\]]*)\]', name)]
        source = next((f for f in found if f), source)
        named = next((r for r in map(region_of, re.findall(r'\[([^\]]*)\]', name)) if r), ())
        regions = named[:2] or regions
    order = list(SYMBOLS)
    return regions, source, sorted(features, key=order.index)


def _flag(region, x, y):                    # 11 x 8, as in common/slot_star.h
    dx, dy = 2 * x - 10, 2 * y - 7
    far = dx * dx + dy * dy
    if region == 1:
        return RED if far <= 29 else WHITE
    if region == 2:
        return (WHITE if x + y & 1 else BLUE) if x < 5 and y < 4 else WHITE if y & 1 else RED
    if region == 3:
        star = x == 5 and y in (1, 6) or y in (3, 4) and x in (2, 8) or y in (2, 5) and x in (3, 7)
        return GOLD if star else BLUE
    if region == 4:
        return (60, 60, 60) if y < 3 else RED if y < 5 else GOLD
    if region in (5, 6):
        return (BLUE if region == 5 else GREEN) if x < 4 else WHITE if x < 7 else RED
    if region == 7:
        return RED if y < 2 or y > 5 else GOLD
    if region == 8:
        return (RED if dy < 0 else BLUE) if far <= 29 else WHITE
    if region == 9:
        return GOLD if 1 <= x <= 3 and 1 <= y <= 3 else RED
    if region == 10:
        if x < 5 and y < 4:
            return RED if x == 2 or y == 1 else WHITE if x == y or x + y == 3 else BLUE
        return WHITE if (x, y) in ((8, 1), (8, 6), (9, 3), (2, 6)) else BLUE
    globe = ('...sssss...', '..ssllsssss', '..sllllslls', 'ssllsssllls', 'ssslsssllss', '.sssllsslss', '..ssslllsss', '...sssss...')
    return {'s': SEA, 'l': GREEN, '.': BLACK}[globe[y][x]]


def picture(regions, source, features):
    """The strip as 8 rows of colours, at most 128 wide."""
    parts = []
    if regions:
        parts.append([[_flag(regions[-1] if x > 5 else regions[0], x, y) for x in range(11)] for y in range(8)])
    if source:
        rows = [[] for _ in range(8)]
        for i, letter in enumerate(source):
            shape = LETTERS[letter].split() if letter != ' ' else ['.'] * 5
            for y in range(8):
                rows[y] += ([BLACK] if i else []) + [INK[c] for c in (shape[y - 1] if 1 <= y <= 5 else '.' * len(shape[0]))]
        parts.append(rows)
    for name in features:
        shape = [[INK[c] for c in row] for row in SYMBOLS[name]]
        if name in CROSSES:
            for y in range(8):
                for x in {(y * 8 + 3) // 7, 8 - (y * 8 + 3) // 7}:
                    shape[y][x] = CROSSES[name]
        parts.append(shape)
    rows = [[] for _ in range(8)]
    for part in parts:
        if len(rows[0]) + 3 + len(part[0]) > MOST * 8:
            break
        for y in range(8):
            rows[y] += ([BLACK] * 3 if rows[y] else []) + part[y]
    width = -(-len(rows[0]) // 8) * 8
    before = (width - len(rows[0])) // 2
    return [[BLACK] * before + row + [BLACK] * (width - before - len(row)) for row in rows]


def _palette(rows):
    """Black, two colours and white: the pair that costs the strip least."""
    pixels = [c for row in rows for c in row]
    used = sorted(set(pixels) - {BLACK, WHITE})
    # a colour that turned black would leave a hole in its icon
    near = lambda c, p: min(gbc_art._distance(c, o) + (60000 if o == BLACK else 0) for o in p)
    count = {c: pixels.count(c) + (40 if c in CROSSES.values() else 0) for c in used}
    pairs = [(a, b) for a in used or [WHITE] for b in used or [WHITE]]
    a, b = min(pairs, key=lambda p: sum(n * near(c, (BLACK, WHITE, *p)) for c, n in count.items()))
    return [BLACK, a, b, WHITE]


def add(art: bytes, regions=(), source=None, features=()) -> bytes:
    """The art file with these icons in place of any it had."""
    out = bytearray(art)
    assert len(out) == gbc_art.SIZE, 'not an X7 art file'
    out[PALETTE:GREY_COUNT + 1] = bytes(10)
    for at in (*GREY_TILES, *range(COLOUR_TILES, COLOUR_TILES + MOST * 16, 16)):
        out[at:at + 16] = bytes(16)
    rows = picture(regions, source, features)
    if not rows[0]:
        return bytes(out)
    palette = _palette(rows)
    out[PALETTE:COUNT] = b''.join((r | g << 5 | b << 10).to_bytes(2, 'little') for r, g, b in map(gbc_art._five, palette))
    out[COUNT] = len(rows[0]) // 8
    grey = lambda c: min(3, (c[0] * 299 + c[1] * 587 + c[2] * 114) // 1000 * 4 // 255) if c != BLACK else 0
    tile = lambda rows, n: [c for row in rows for c in row[n * 8:n * 8 + 8]]
    for n in range(out[COUNT]):
        colours = [min(range(4), key=lambda i: gbc_art._distance(c, palette[i])) for c in tile(rows, n)]
        out[COLOUR_TILES + n * 16:COLOUR_TILES + n * 16 + 16] = gbc_art._tile_bytes(colours)
    rows = picture(regions, source, [name for name in features if name not in UNUSED])
    out[GREY_COUNT] = len(rows[0]) // 8 + 1
    for n in range(len(rows[0]) // 8):
        out[GREY_TILES[n]:GREY_TILES[n] + 16] = gbc_art._tile_bytes([grey(c) for c in tile(rows, n)])
    return bytes(out)


def own_game(rom: Path):
    """Whether a ROM is its folder's game: <Game [tag]>/<Game>.gb, not <Game>/<Version>/<Game>.gb."""
    named = lambda folder, stem: plain_name(folder.name).casefold() == plain_name(stem).casefold()
    if not named(rom.parent, rom.stem):
        return False
    game = rom.parent.parent                    # <Game>/<Version>/<Version>.gb is a version still
    return not any(named(game, other.stem) for kind in ('*.gb', '*.gbc') for other in game.glob(kind))


def shelves(roots):
    """(art key, tags) for every game, and every version of one, under these folders."""
    for root in roots:
        for rom in sorted(root.rglob('*')):
            if rom.suffix.upper() not in ('.GB', '.GBC') or rom.name.startswith('.') or not rom.is_file():
                continue
            folder = rom.parent
            if own_game(rom):
                tags = tags_of(folder, rom.stem, folder.name)
                yield rom.name, tags
                yield folder.name, tags
            else:                           # <Game>/<Version>/<rom>
                game = folder.parent
                # a version has the game's features; its own name can say another region
                yield f'{game.name}/{folder.name}', tags_of(game, game.name, folder.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--art', type=Path, required=True)
    parser.add_argument('--roms', type=Path, required=True, action='append')
    args = parser.parse_args()
    folder = args.art / 'SYSTEM/SLOT/CARTS/X7'
    if not folder.is_dir():
        parser.error(f'{folder} is not there')
    changed = same = 0
    for name, tags in shelves(args.roms):
        file = gbc_art.file_name(name)
        path = folder / file[0] / file
        if not path.is_file():
            continue
        old = path.read_bytes()
        new = add(old, *tags)
        if new != old:
            path.write_bytes(new)
            changed += 1
        else:
            same += 1
    print(f'{changed} art files updated, {same} left as they were')


if __name__ == '__main__':
    main()
