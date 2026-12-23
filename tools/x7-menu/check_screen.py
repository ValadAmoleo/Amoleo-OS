"""Run the patched menu through every feature on a made-up card, on both consoles.

usage: check_screen.py [scenario ...]      (run beside out/GBCOS.BIN; Pillow is needed)
The menu's own code and the OS's run in emulate.py's Console, which also notices writes to
video memory that a real console would lose. Each scenario is a process of its own.
It cannot say how a real card or cartridge behaves."""
import io
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
from emulate import A, B, DISK_WRITE, DOWN, LEFT, MOUNT, RIGHT, SELECT, START, UP, Card, Console    # noqa: E402,F401
from patch_screen import build, spin                                                                  # noqa: E402
import gbc_art                                                                                  # noqa: E402
import make_x7_box                                                                              # noqa: E402
import make_x7_manual                                                                           # noqa: E402
import x7_icons                                                                                 # noqa: E402

SETTINGS = 0xc135
FLASH = 0xc136


def art(n, tags=((), None, ())):
    from PIL import Image
    n += 1
    im = Image.new('RGB', (80, 88), ((n * 67) % 200 + 40, (n * 113) % 200 + 40, (n * 31) % 200 + 40))
    im.paste((250, 250, 240), (12, 30, 68, 78))
    im.paste((20, 20, 60), (20, 40, 60, 60))
    return x7_icons.add(gbc_art.encode(im)[0], *tags)


class Shown(Console):
    """keys may hold functions: each is called with the machine while it waits there."""
    def run(self, pc, stop=0xfff0, limit=90_000_000):
        me = self

        class Seen(list):
            def append(self, item):
                me.waiting()
                list.append(self, item)
        self.screens = Seen(self.screens)
        return super().run(pc, stop, limit)

    def frame(self):                            # what the wait does in every frame
        kept = dict(self.r), self.z, self.n, self.hc, self.cy, self.sp
        self.push(0xfff2)
        pc = SYM['frame']
        while pc != 0xfff2:
            pc = self.step(pc)
        self.r = dict(kept[0])
        self.z, self.n, self.hc, self.cy, self.sp = kept[1:]

    def waiting(self):
        for _ in range(2):
            self.frame()
        while self.keys and callable(self.keys[0]):
            self.keys.pop(0)(self)


def rom():
    global ROM, SYM, SPIN
    ROM, SYM = build(Path('out/GBCOS.BIN').read_bytes())
    SPIN = spin(ROM, SYM)


def tree(shelves, versions=None, tags=None, extra=None, registry=True):
    """shelves: {system: {shelf: [game]}}. A game called "No ..." has no art."""
    x7, n = {}, 0
    out = {'GBCSYS': {'GBCOS.BIN': b'x' * 1024}, 'Games': {}, 'SYSTEM': {'SLOT': {'CARTS': {'X7': x7}}}}
    if registry:
        out['GBCSYS']['REGISTRY.BIN'] = bytes(512)
    for system, all_of in shelves.items():
        out['Games'][system] = {}
        for shelf, games in all_of.items():
            out['Games'][system][shelf] = {}
            for game in games:
                folder = {x7_icons.plain_name(game) + '.gb': bytes(1024)}
                for version in (versions or {}).get(game, ()):
                    folder[version] = {game + '.gb': bytes(1024)}
                out['Games'][system][shelf][game] = folder
                if not game.startswith('No '):
                    file = gbc_art.file_name(game)
                    x7.setdefault(file[0], {})[file] = art(n, (tags or {}).get(game, ((), None, ())))
                    n += 1
    out.update(extra or {})
    return out


def go(card, keys, colour, pad=(), late=0):
    c = Shown(ROM, card if isinstance(card, Card) else Card(card), keys, colour)
    assert c.run(MOUNT) and not c.r['e'], 'the card did not mount'
    c.sp = 0xdfff
    c.pad = list(pad)
    c.run(0xa000)
    assert not c.keys, f'{len(c.keys)} buttons were never asked for'
    assert sum(c.dropped.values()) <= late, f'lost writes at {[(hex(a), part) for a, part in c.dropped]}, {sum(c.dropped.values())} in all'
    assert 0xdfff - c.low < 1300, f'stack {0xdfff - c.low}'
    return c


def see(want, *absent):
    """A check of what the screen says, to put among the buttons."""
    def check(c):
        text = [line for line in c.text() if line]
        for word in [want] if isinstance(want, str) else want:
            assert any(word in line for line in text), f'{word!r} is not in {text}'
        for word in absent:
            assert not any(word in line for line in text), f'{word!r} is in {text}'
    return check


def colours(box, least):
    def check(c):
        found = len(set(c.picture().crop(box).getdata()))
        assert found >= least, f'{found} colours in {box}, not {least}'
    return check


def menu(n):
    return [START] + [DOWN] * n + [A]


SHELF = {'GB': {'Backups': ['Tetris', 'Wario Land', 'Zelda'], 'Extras': ['Homebrew One', 'Homebrew Two']},
         'GBC': {'Backups': ['Shantae', 'No Art Here']}}
CART = (45, 18, 115, 100)


def no_letters(c):
    """Nothing of a name that was in the picture's place shows beside the picture."""
    _same(bytes(c.mem[0xc145 + 8 * 20 + 4:][:1] + c.mem[0xc145 + 8 * 20 + 15:][:1]), b'  ')


def shelf(colour):
    go(tree(SHELF), [see('Tetris'), colours(CART, 3), RIGHT, see('Wario Land'), RIGHT, see('Zelda'), RIGHT, see('Tetris'),
                     LEFT, see('Zelda'), DOWN, see(['Extras', 'Homebrew One']),
                     *([] if colour else menu(11) + [see('Color games: On'), B]), DOWN, see(['GBC', 'No Art Here']),
                     RIGHT, see('Shantae'), colours(CART, 3),
                     no_letters, B, see('No Art')], colour)


def color_games(colour):
    """An original Game Boy leaves GBC out, wherever the menu is asked to go there, until told not to."""
    data = tree(SHELF, registry=True)
    data['GBCSYS'].update({'favourites.bin': bytes(512), 'recentlist.bin': bytes(1024)})    # there already, so that no id moves
    card, found = Card(data), []

    def here(c):                                # the ids of the folders down to this game
        at = 0xc6f3 + c.mem[0xbc84] * 4
        found.append(bytes(c.mem[0xbca0:0xbcac]) + bytes(c.mem[at:at + 4]))
    go(card, [RIGHT, see('Wario Land'), SELECT, *[DOWN] * 4, A, UP, see('GBC'), RIGHT, see('Shantae'), here,
              SELECT, *[DOWN] * 4, A, LEFT, SELECT, *[DOWN] * 4, A, DOWN, RIGHT, RIGHT, see('Zelda'), SELECT, *[DOWN] * 4, A,
              *menu(0), see(['Wario Land', 'Shantae', 'No Art Here', 'Zelda'])], True)
    gone = [] if colour else ['Shantae', 'No Art Here']
    kept = ['Wario Land', 'Zelda'] + (['Shantae', 'No Art Here'] if colour else [])
    go(card, [*menu(0), see(kept, *gone), DOWN, *([DOWN] * 2 if colour else []), A, see('Zelda', 'GBC')], colour)
    if colour:
        return
    go(card, [see(['GB', 'Tetris'], 'GBC'), UP, see(['Extras', 'Homebrew One']), DOWN, see(['Backups', 'Tetris'], 'GBC'),
              DOWN, DOWN, see(['Backups', 'Tetris'], 'GBC'), START, see('Color games: Off', 'Line colours', 'Console')], False)
    # shown, and hidden again while on one of its shelves
    go(card, [*menu(11), see('Color games: On'), UP, see('Color games: On'), DOWN, *[UP] * 11, A, see(['Wario Land', 'Shantae', 'Zelda']),
              B, B, see('Tetris'), DOWN, DOWN, see(['GBC', 'No Art Here']), RIGHT, see('Shantae')], False)
    go(card, [see('Tetris'), UP, see(['GBC', 'No Art Here']), *menu(11), see('Color games: Off'), B, see('No Art Here'),
              DOWN, see(['Backups', 'Tetris'], 'GBC')], False)
    # the last game played, or the pinned shelf, is a Color one
    recent = Card({**data, 'GBCSYS': {**data['GBCSYS'], 'recentlist.bin': (bytes(0xc8) + b'\x5a\xa5' + found[0]).ljust(1024, b'\0')}})
    go(recent, [see(['GBC', 'Shantae'])], True)
    go(recent, [see(['GB', 'Tetris'], 'GBC'), RIGHT, see('Wario Land')], False)
    pin = Card(data)
    go(pin, [UP, see('GBC'), *menu(8), A, see('Start: This one'), B], True)
    go(pin, [see(['GBC', 'No Art Here'])], True)
    go(pin, [see(['GB', 'Tetris'], 'GBC')], False)
    # and with nothing else on the card it stays
    go(tree({'GBC': SHELF['GBC']}), [see(['GBC', 'No Art Here']), RIGHT, see('Shantae')], False)


def lines_switch(colour):
    """Select and Start together change the line colours, and nothing on an original Game Boy, which has none."""
    c = go(tree(SHELF), [SELECT, RIGHT, see('Wario Land')], colour, [4, 4, 4, 12, 12, 12, 0, 0, 0])
    _same(c.mem[0xc138], int(colour))


def favourites(colour):
    card = Card(tree(SHELF))
    go(card, [RIGHT, SELECT, see('Favourite', 'Unfavourite'), *[DOWN] * 4, A, see('Wario Land'),
              START, A, see(['Favourites', 'Wario Land']), A, see('Wario Land')], colour)
    go(card, [see('Tetris'), START, A, see('Wario Land'), A, see('Wario Land'), SELECT, see('Unfavourite'), *[DOWN] * 4, A,
              START, A, see('None yet')], colour)
    go(card, [START, A, see('None yet')], colour)


def many_favourites(colour):
    games = [f'Game {chr(65 + i)}' for i in range(14)]
    shelf_of = tree({'GB': {'Backups': games}})
    shelf_of['GBCSYS']['favourites.bin'] = bytes(512)       # there already, so that no id moves
    c = go(shelf_of, [], colour)                # an entry is the ids of the folders down to a game
    ids = 0xc6f3
    path = bytes(c.mem[0xbca0:0xbcac])
    shelf_of['GBCSYS']['favourites.bin'] = b''.join(path + bytes(c.mem[ids + i * 4:ids + i * 4 + 4]) for i in range(13))
    shelf_of['GBCSYS']['favourites.bin'] += (path + b'\x99\x99\x01\0').ljust(512 - 13 * 16, b'\0')     # one that is gone
    go(shelf_of, [LEFT, SELECT, *[DOWN] * 4, A, START, A, see(['Game A', 'Game L', 'More...'], 'Game M'), *[DOWN] * 12, A,
       see(['Game M', 'Game N'], 'Game A', 'Original'), DOWN, DOWN, A, see('Game N')], colour)


def tags(colour):
    games = ['Adventure Island [3DS eShop]', 'Pinball']
    marks = {games[0]: ((2, 3), '3DS', ()), games[1]: ((2,), None, ('clock', 'rumble'))}

    def icons(n):
        def check(c):
            _same(c.mem[0xff91], n)
            colours((40, 8, 120, 16), 2)(c)
            if colour:                          # in their own palette, not the letters'
                _same(sum(cell == 0x0a for cell in c.vram[1][0x1820:0x1834]), n)
        return check
    # what an original Game Boy has no use for is left out of its strip
    mixed = tree({'GB': {'Backups': ['Both', 'Only Color']}}, None, {'Both': ((2,), None, ('link', 'colour', 'advance')), 'Only Color': ((), None, ('colour', 'player'))})
    alone = tree({'GB': {'Backups': ['Both']}}, None, {'Both': ((2,), None, ('link',))})
    strips = []
    go(mixed, [lambda c: strips.append(c.picture().crop((0, 8, 160, 16))), icons(6 if colour else 3), RIGHT, see('Only Color'),
               lambda c: _same(c.mem[0xff91], 3 if colour else 0)], colour)
    go(alone, [lambda c: strips.append(c.picture().crop((0, 8, 160, 16))), icons(3)], colour)
    _same(strips[0].tobytes() == strips[1].tobytes(), not colour)
    go(tree({'GB': {'Backups': games}}, {games[1]: ['[Japan]', 'Rev A [USA]']}, marks),
       [see('Adventure Island', '3DS'), icons(4), SELECT, *[DOWN] * 4, A, START, A, see('Adventure Island', '['), B, B,
        RIGHT, see('Pinball'), icons(5), A, see(['Pinball', 'Original'], 'Pinball.gb'), RIGHT, see('Rev A', 'USA'), RIGHT, see('Original', 'Japan'),
        B, see('Pinball')], colour)


def _same(got, want):
    assert got == want, f'{got}, not {want}'


def walk(colour):
    """A shelf looks the same however it was reached, with its tiles in other places each time."""
    games = ['Alpha', 'Beta One', 'Gamma', 'Delta Two', 'Omega', 'Sigma Six']
    seen = {}

    def look(c):
        name, now = c.text()[14].strip(), c.picture()
        first = seen.setdefault(name, now)
        assert name, c.text()
        assert first.tobytes() == now.tobytes(), f'{name} looks different, in {ImageChops.difference(first, now).getbbox()}'
    from PIL import ImageChops
    keys = [look]
    for key in [RIGHT] * 9 + [LEFT] * 8 + [RIGHT, RIGHT, LEFT, RIGHT, LEFT, LEFT, LEFT]:
        keys += [key, look]
    go(tree({'GB': {'Backups': games}}), keys, colour)
    _same(len(seen), len(games))


def split(colour):
    """Versions come out from behind the game, and go back; the console stays below."""
    still = []

    def console(c):
        im = c.picture().crop((0, 120, 160, 144)).tobytes()
        still.append(im)
        assert im == still[0] and len(set(c.picture().crop((0, 120, 160, 136)).getdata())) >= 3, 'the console changed'
    go(tree(SHELF, {'Wario Land': ['Japan', 'Rev A']}),
       [RIGHT, see('Wario Land'), console, A, see(['Wario Land', 'Original']), console, RIGHT, see('Japan'), LEFT, see('Original'),
        B, see(['Backups', 'Wario Land']), console, A, RIGHT, RIGHT, see('Rev A'), B, see('Backups'), console,
        LEFT, see('Tetris'), RIGHT, see('Wario Land'), console], colour)


def dot(colour):
    """The mark for line colours off, on Color only."""
    mark = lambda want: lambda c: _same(sum(p[0] > 200 and p[1] < 60 and p[2] > 200 for p in c.picture().crop((150, 0, 160, 8)).getdata()), want)
    if colour:
        go(tree(SHELF), [mark(0), *menu(11), B, mark(16), RIGHT, mark(16), *menu(11), B, mark(0)], colour)


def scrolling(colour):
    """A title too wide for the screen moves along to its end."""
    name = 'The Legend Of A Very Long Name'
    ends = []

    def wait(c):
        for _ in range(60 + 2 * 8 * (len(name) - 20) + 20):
            Shown.frame(c)
        ends.append(bytes(c.vram[0][0x19c0:0x19d4]).decode('latin1'))
    go(tree({'GB': {'Backups': [name, 'Zelda']}}), [see('The Legend Of A Very'), wait, RIGHT, see('Zelda')], colour)
    assert ends[0].endswith('Long Name'), ends


def settings(colour):
    card = Card(tree(SHELF, extra={'USERNAME.TXT': b'Player\r\n'}))
    c = go(card, [see(['Tetris', 'Player', '18:42']), *menu(1), B, *menu(2), see('Thin'), B, *menu(3), B, see('Player', 'Tetris'),
                  *menu(4), B, see('Backups', 'Player', '18:42'), *menu(5), B, *menu(7), B, LEFT, *menu(8), see('Start: 1st shelf'), B], colour)
    before = bytes(c.mem[SETTINGS:SETTINGS + 16])
    assert before[0] == 0xa7 and before[1] & 0x3f, before.hex()
    c = go(card, [see('Backups', 'Player', 'Tetris')], colour)
    _same(bytes(c.mem[SETTINGS:SETTINGS + 16]), before)


def pinned(colour):
    card = Card(tree(SHELF))
    go(card, [DOWN, see('Extras'), *menu(8), A, see('Start: '), B], colour)
    go(card, [see(['Extras', 'Homebrew One'])], colour)


def themes(colour):
    names = ('Light', 'Amber', 'Blue', 'Pink', 'Original', 'Time of day', 'Dark') if colour else ('Light', 'Dark', 'Time of day', 'Standard')
    keys = [START, DOWN]
    for name in names:
        keys += [A, see('Theme: ' + name)]
    go(tree(SHELF), keys + [B, see('Tetris')], colour)


def help_pages(colour):
    go(tree(SHELF), [*menu(9), see('On the shelf'), A, see('Settings'), A, see('slot. advance'), A,
                     see('Theme'), B, see('Tetris'), *menu(10), see('Recently Played'), B, see('Tetris')], colour)


def fresh_card(colour):
    go(tree(SHELF, registry=False), [see('Tetris'), *menu(1), B, see('Tetris'), RIGHT, see('Wario Land')], colour)


def viewers(colour):
    """A game with a box and a manual has seven lines."""
    data = tree(SHELF)
    name = gbc_art.file_name('Tetris')[:8]
    data['SYSTEM']['SLOT']['BOXES'] = {'X7': {name: {f'SCREEN{i:02d}.BIN': bytes(8192) for i in range(3)}}}
    data['SYSTEM']['SLOT']['MANUALS'] = {'X7': {name: {'MANPAGES.BIN': bytes([1, 1]) + bytes(510)}}}
    go(data, [SELECT, lambda c: print('   ', [t for t in c.text() if t]), see(['Read manual', 'Favourite']), B, see('Tetris')], colour)


def drawing(w, h, n):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), (240, 236, 220))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 40):
        for x in range(0, w, 90):
            d.rectangle((x + 4, y + 4, x + 60, y + 30), fill=((x * 3 + n * 70) % 255, y * 5 % 255, n * 110 % 255))
    return im


def view(files, colour, line, presses, name_of):
    """Open a viewer from the launch menu; at each of its waits, what is up must be the file's."""
    data = tree(SHELF)
    data['SYSTEM']['SLOT'].update({kind: {'X7': {gbc_art.file_name('Tetris')[:8]: made}} for kind, made in files.items()})
    seen, step = [], Shown.step

    def watch(self, pc):
        if pc == SYM['wait_press'] and self.mem[0xbd08] == 8:
            name, start = name_of(self)
            if name:
                made = {**files.get('BOXES', {}), **files.get('MANUALS', {})}[name]
                if colour:
                    part = made[start * 16 * 512:][:16 * 512]
                    same = part[512:512 + 6144] == bytes(self.vram[1][:0x1000]) + bytes(self.vram[0][0x800:0x1000])
                else:
                    part = made[start * 12 * 512:][:5760]
                    same = part == bytes(self.vram[0][:0xe80]) + bytes(self.vram[0][0x1000:0x1800])
                assert same, f'{name} at {start} is not what is up'
            seen.append((name, start))
        return step(self, pc)
    Shown.step = watch
    pad = [0]
    for key in presses:
        pad += [0, key]
    try:
        go(data, [SELECT] + [DOWN] * line + [A, see('Tetris'), RIGHT, see('Wario Land')], colour, pad + [0], 60)
    finally:
        Shown.step = step
    assert len(seen) == len(presses), f'{len(seen)} views for {len(presses)} buttons: {seen}'
    return seen


PAD = dict(R=0x10, L=0x20, U=0x40, D=0x80, A=1, B=2, r=0x14, l=0x24)


def manual(colour):
    pages = [drawing(720, 600, 1), drawing(720, 700, 2)]
    made, rows = {}, []
    for n, page in enumerate(pages, 1):
        files, count = make_x7_manual.page_files(page)
        rows.append(count)
        made.update({f'PAGE{n:03d}{mode}.BIN': data for mode, data in files.items()})
    made['MANPAGES.BIN'] = make_x7_manual.index_file(rows)

    def name_of(c):
        page, zoom, col, row = (c.mem[a] for a in (0xd5bc, 0xd431, 0xd432, 0xd433))
        return f'PAGE{page + 1:03d}{"C" if colour else "G"}.BIN', 1 + row * 3 + col if zoom else 0
    seen = view({'MANUALS': made}, colour, 4, [PAD[k] for k in 'RLARDrlBB'], name_of)
    assert ('PAGE002C.BIN' if colour else 'PAGE002G.BIN') in {name for name, _ in seen} and any(at for _, at in seen), seen


def boxes(made, code=None):
    """Tetris's box files, and the file that turns the box smoothly unless this is a `stepped` run."""
    code = (b'' if STEPPED else SPIN) if code is None else code
    return {'X7': {gbc_art.file_name('Tetris')[:8]: made, **({'TURNCODE.BIN': code} if code else {})}}


def stepped(check):
    """The same check without that file."""
    def run(colour):
        global STEPPED
        STEPPED = True
        check(colour)
    run.__name__ = check.__name__ + '_stepped'
    return run


STEPPED = False


def box(colour):
    """The box turns and tilts, is drawn on the cart at every angle, and shows a face's picture only on A."""
    from PIL import Image, ImageChops
    sizes = dict(F=(280, 280), R=(48, 280), B=(280, 280), L=(48, 280), T=(280, 48), U=(280, 48))
    faces = {k: drawing(*size, n) for n, (k, size) in enumerate(sizes.items())}
    make, kind = (make_x7_box.encode, 'SCREEN') if colour else (make_x7_box.encode_grey, 'SHADES')
    want = {'FZ', 'RZ', 'BZ', 'LZ', 'TZ', 'UZ', 'FA', 'FB', 'FG'}
    made = {f'{kind}{name}.BIN': make(im)[0] for name, im in make_x7_box.screens(faces) if name in want}
    made.update({'TURNDATA.BIN': make_x7_box.turn_data(faces)} if colour else {'TURNGREY.BIN': make_x7_box.turn_grey(faces)})

    def tiles(data, palettes=None):             # 96 x 16, as the file has it
        im = Image.new('RGB', (96, 16))
        for y in range(16):
            for x in range(96):
                at = (y // 8 * 12 + x // 8) * 16 + y % 8 * 2
                v = data[at] >> 7 - x % 8 & 1 | (data[at + 1] >> 7 - x % 8 & 1) << 1
                if palettes:
                    c = int.from_bytes(palettes[y // 8 * 8 + v * 2:][:2], 'little')
                    im.putpixel((x, y), tuple((c >> n & 31) * 255 // 31 for n in (0, 5, 10)))
                else:
                    im.putpixel((x, y), (v * 85,) * 3)
        return im
    turn = made['TURNDATA.BIN' if colour else 'TURNGREY.BIN']
    first = 512 * 43 if colour else 0
    ends = [tiles(part, part[384:400] if colour else None) for part in (turn[first:first + 512], turn[first + 512:first + 1024])]
    seen, step, shown = [], Shown.step, {}

    def same(a, b, what):
        assert not ImageChops.difference(a, b).getbbox(), f'{what}, in {ImageChops.difference(a, b).getbbox()}'

    def arrived(c):
        face, angle, tilt, way, up, zoom, col, row = (c.mem[a] for a in (0xd430, 0xd5b0, 0xd5b6, 0xd5b7, 0xd5b8, 0xd431, 0xd432, 0xd433))
        now = c.picture()
        if up:
            letter = 'TU'[way] if tilt else 'FRBL'[face]
            name = f'{kind}{letter}{chr(65 + row * 5 + col) if zoom else "Z"}.BIN'
            part = made[name]
            if colour:
                right = part[512:512 + 6144] == bytes(c.vram[1][:0x1000]) + bytes(c.vram[0][0x800:0x1000])
            else:
                right = part[:5760] == bytes(c.vram[0][:0xe80]) + bytes(c.vram[0][0x1000:0x1800])
            assert right, f'{name} is not what is up'
            seen.append(name)
            return
        seen.append((face, angle, tilt, way))
        same(shown.setdefault(seen[-1], now), now, f'{seen[-1]} looks different this time')
        if tilt == 36:
            end = ends[way].rotate(180) if face == 2 else ends[way]
            same(now.crop((32, 64, 128, 80)), end, f'the {("top", "underside")[way]} from {face}')
            assert len(now.crop((0, 0, 160, 64)).getcolors()) == len(now.crop((0, 80, 160, 144)).getcolors()) == 1, 'something is up beside it'
        else:
            assert len(now.getcolors()) > 1, f'nothing is up at {seen[-1]}'

    class Pad(list):                            # one press each time the viewer waits; small letters are held
        now = held = 0

        def __bool__(self):
            return True

        def __getitem__(self, n):
            return self.now

        def pop(self, n=0):
            if self.held:
                self.held -= 1
            else:
                self.now = 0
    pad, presses, films = Pad(), list('AARDBBuAABdULuRdAB' + 'R' * 15 + 'uABddB'), []

    def watch(self, pc):
        if self.mem[0xbd08] == 8 and pc == SYM['wait_press']:
            self.pad, self.due = pad, 2
        if self.mem[0xbd08] == 8 and pc == SYM['pressed'] and getattr(self, 'due', 0):
            self.due -= 1
            if self.due:                        # a whole frame of it first
                return step(self, pc)
            arrived(self)
            if presses:
                key = presses.pop(0)
                pad.now, pad.held = PAD[key.upper()], 14 if key.islower() else 0
                if key in 'ud' and self.mem[0xd5b8] == 0:
                    self.film = []
                    films.append(self.film)
                else:
                    self.film = None
        return step(self, pc)
    Shown.step = watch
    data = tree(SHELF)
    data['SYSTEM']['SLOT']['BOXES'] = boxes(made)
    try:
        go(data, [SELECT] + [DOWN] * 4 + [A, see('Tetris'), RIGHT, see('Wario Land')], colour, [0], 0)
    finally:
        Shown.step = step
    assert not presses, f'{presses} were never pressed: {seen}'
    ends_seen = {(face, 0, 36, way) for face in (0, 2) for way in (0, 1)}
    missed = {f'{kind}{n}.BIN' for n in ('FZ', 'FA', 'FB', 'FG', 'TZ', 'UZ')} | ends_seen | {(1, 0, 0, 0)}
    missed -= {s if isinstance(s, str) else (*s[:3], s[3] * (s[2] > 0)) for s in seen}
    assert not missed, f'never came to {missed}: {seen}'
    for film in films:
        assert all(len(im.getcolors() or 'many') > 1 for im in film), 'the box blinked as it tilted'


def box_crossing(colour):
    """Up or Down while it is turned, and Left or Right while it is tilted: the face, then one step that way."""
    sizes = dict(F=(280, 280), R=(48, 280), B=(280, 280), L=(48, 280), T=(280, 48), U=(280, 48))
    faces = {k: drawing(*size, n) for n, (k, size) in enumerate(sizes.items())}
    kind, make = ('SCREEN', make_x7_box.encode) if colour else ('SHADES', make_x7_box.encode_grey)
    made = {f'{kind}FZ.BIN': make(drawing(160, 144, 0))[0]}
    made.update({'TURNDATA.BIN': make_x7_box.turn_data(faces)} if colour else {'TURNGREY.BIN': make_x7_box.turn_grey(faces)})
    # the button, then the side, its angle (0-6), the tilt (0-36) and which way it leans
    plan = [('R', 0, 1, 0, 0), ('U', 0, 0, 6, 0), ('L', 3, 6, 0, 0), ('D', 0, 0, 6, 1), ('L', 3, 6, 0, 1),
            *(('L', 3, n, 0, 1) for n in (5, 4, 3, 2, 1, 0)), ('U', 0, 0, 6, 0), ('L', 3, 6, 0, 0),    # from the spine
            *(('L', 3, n, 0, 0) for n in (5, 4, 3, 2, 1, 0)), ('L', 2, 6, 0, 0), ('L', 2, 5, 0, 0),
            ('D', 2, 0, 6, 1), ('L', 1, 6, 0, 1), ('U', 2, 0, 6, 0), ('R', 2, 1, 0, 0)]
    seen, step, presses = [], Shown.step, [p[0] for p in plan] + ['B']

    def watch(self, pc):
        if self.mem[0xbd08] == 8 and pc == SYM['wait_press']:
            self.pad, self.due = [0], True
        if self.mem[0xbd08] == 8 and pc == SYM['pressed'] and getattr(self, 'due', False):
            self.due, self.pad = False, [PAD[presses.pop(0)]] if presses else [0]
            seen.append(tuple(self.mem[a] for a in (0xd430, 0xd5b0, 0xd5b6, 0xd5b7)))
        return step(self, pc)
    Shown.step = watch
    data = tree(SHELF)
    data['SYSTEM']['SLOT']['BOXES'] = boxes(made)
    try:
        go(data, [SELECT] + [DOWN] * 4 + [A, see('Tetris'), RIGHT, see('Wario Land')], colour, [0], 0)
    finally:
        Shown.step = step
    assert seen[1:] == [p[1:] for p in plan], next((n, p, s) for n, (p, s) in enumerate(zip(plan, seen[1:])) if p[1:] != s)


def box_nearest(colour):
    """A at any angle or tilt opens the side that shows the most; there, only B goes back to the box."""
    sizes = dict(F=(280, 280), R=(48, 280), B=(280, 280), L=(48, 280), T=(280, 48), U=(280, 48))
    faces = {k: drawing(*size, n) for n, (k, size) in enumerate(sizes.items())}
    kind, make = ('SCREEN', make_x7_box.encode) if colour else ('SHADES', make_x7_box.encode_grey)
    made = {}
    for n, k in enumerate('FRBLTU'):
        art = drawing(160, 144, n)
        art.paste((0, 0, 0), (n * 24, 0, n * 24 + 24, 144))
        made[f'{kind}{k}Z.BIN'] = make(art)[0]
    files = {**made, **({'TURNDATA.BIN': make_x7_box.turn_data(faces)} if colour else {'TURNGREY.BIN': make_x7_box.turn_grey(faces)})}
    # buttons, then what is up: a picture, or the box by its side, angle and tilt
    plan = [('RRRRRA', 'F'), ('L', 'F'), ('R', 'F'), ('U', 'F'), ('D', 'F'), ('B', (0, 0, 0)), ('RRRRRRA', 'R'), ('U', 'R'), ('B', (1, 0, 0)),
            ('RA', 'R'), ('B', (1, 0, 0)), ('RRA', 'B'), ('B', (2, 0, 0)), ('UUUUUA', 'B'), ('B', (2, 0, 0)),
            ('DDDDDDA', 'U'), ('L', 'U'), ('B', (2, 0, 36)), ('RA', 'B'), ('B', (2, 0, 0)), ('RRRRRRA', 'L'), ('B', (3, 0, 0))]
    seen, step, presses = [], Shown.step, [k for keys, _ in plan for k in keys] + ['B']

    def watch(self, pc):
        if self.mem[0xbd08] == 8 and pc == SYM['wait_press']:
            self.pad, self.due = [0], True
        if self.mem[0xbd08] == 8 and pc == SYM['pressed'] and getattr(self, 'due', False):
            self.due, self.pad = False, [PAD[presses.pop(0)]] if presses else [0]
            now = tuple(self.mem[a] for a in (0xd430, 0xd5b0, 0xd5b6))
            if self.mem[0xd5b8]:
                tiles = (bytes(self.vram[1][:0x1000]) + bytes(self.vram[0][0x800:0x1000]) if colour else
                         bytes(self.vram[0][:0xe80]) + bytes(self.vram[0][0x1000:0x1800]))
                now = ''.join(n[6] for n, d in made.items() if (d[512:512 + 6144] if colour else d[:5760]) == tiles)
            seen.append(now)
        return step(self, pc)
    Shown.step = watch
    data = tree(SHELF)
    data['SYSTEM']['SLOT']['BOXES'] = boxes(files)
    try:
        go(data, [SELECT] + [DOWN] * 4 + [A, see('Tetris'), RIGHT, see('Wario Land')], colour, [0], 0)
    finally:
        Shown.step = step
    at = 0
    for n, (keys, want) in enumerate(plan):
        at += len(keys)
        assert seen[at] == want, f'{n}: after {keys} came {seen[at]}, not {want}'


def box_pictures(colour):
    """Box files with nothing to turn, as older ones are: the arrows go from picture to picture."""
    kind, size = ('SCREEN', 8192) if colour else ('SHADES', 6144)
    make = make_x7_box.encode if colour else make_x7_box.encode_grey
    made = {}
    for n, k in enumerate('FRBLTU'):
        art = drawing(160, 144, n)
        art.paste((0, 0, 0), (n * 24, 0, n * 24 + 24, 144))     # so that no two have the same tiles
        made[f'{kind}{k}Z.BIN'] = make(art)[0]
    seen, step = [], Shown.step

    def watch(self, pc):
        if self.mem[0xbd08] == 8 and pc == SYM['wait_press']:
            self.pad, self.due = [0], True
        if self.mem[0xbd08] == 8 and pc == SYM['pressed'] and getattr(self, 'due', False):
            self.due, self.pad = False, [PAD[presses.pop(0)]] if presses else [0]
            tiles = (bytes(self.vram[1][:0x1000]) + bytes(self.vram[0][0x800:0x1000]) if colour else
                     bytes(self.vram[0][:0xe80]) + bytes(self.vram[0][0x1000:0x1800]))
            seen.extend(n[6] for n, d in made.items() if (d[512:512 + 6144] if colour else d[:5760]) == tiles)
        return step(self, pc)
    Shown.step = watch
    data = tree(SHELF)
    data['SYSTEM']['SLOT']['BOXES'] = boxes(made)
    presses = list('RRRRLUDDRB')
    try:
        go(data, [SELECT] + [DOWN] * 4 + [A, see('Tetris'), RIGHT, see('Wario Land')], colour, [0], 0)
    finally:
        Shown.step = step
    assert ''.join(seen) == 'FRBLFLTLUL', ''.join(seen)


def crowd(colour):
    games = [f'Game {chr(65 + i // 26)}{chr(65 + i % 26)}' for i in range(520)]
    data = tree({'GB': {'Backups': []}})
    data['Games']['GB']['Backups'] = {g: {g + '.gb': bytes(512)} for g in games}
    go(data, [see('Game AA'), RIGHT, see('Game AB'), LEFT, LEFT, see('Game TZ'), SELECT, see('Select And Start'), B, see('Game TZ')], colour)


def sorting(colour):
    """A shelf comes out A to Z, and switching on reads it only once."""
    names = [f'{"ZQmKa"[i % 5]}ame {i * 37 % 60:02d}' for i in range(60)]
    class Counted(Shown):
        loads = 0

        def step(self, pc):
            if pc == SYM['count_sort'] and self.mem[0xbd08] == 4 and self.mem[0xbc86] == 3:
                self.loads += 1
            return super().step(pc)
    keys = []
    for name in sorted(names, key=str.upper)[:4]:
        keys += [see(name), RIGHT]
    c = Counted(ROM, Card(tree({'GB': {'Backups': names}})), [lambda c: _same(c.loads, 1), *keys], colour)
    assert c.run(MOUNT) and not c.r['e'], 'the card did not mount'
    c.sp = 0xdfff
    c.run(0xa000)
    assert not c.keys, f'{len(c.keys)} buttons were never asked for'


def ring(colour):
    """The ring's dots stay whole while it turns, and a wait of over 255 reads does not stop it."""
    dots = b''.join(bytes([b & low, b & high]) for low, high in ((255, 0), (0, 255), (255, 255))
                    for b in bytes.fromhex('00183c7e7e3c1800'))

    class Turning(Shown):
        turns = 0

        def step(self, pc):
            if pc == SYM['ring'] and self.mem[0xbd08] == 9:
                self.turns += 1
                _same(bytes(self.vram[1][0x7d0:0x800] if colour else self.vram[0][0x1b0:0x1e0]), dots)
                assert self.mem[0xd690], 'the ring stopped'
                if self.mem[0xd690] == 2:
                    self.mem[0xd690] = 250          # as if it had been turning for a long time
            return super().step(pc)
    c = Turning(ROM, Card(tree(SHELF)), [DOWN, RIGHT, UP], colour)
    assert c.run(MOUNT) and not c.r['e'], 'the card did not mount'
    c.sp = 0xdfff
    c.run(0xa000)
    assert c.turns > 20, f'only {c.turns} turns'


def holding(colour):
    go(tree(SHELF), [SELECT, see(['Favourites', 'None yet'])], colour, [4] * 80 + [0] * 4)


def starting(colour):
    """A starts the game: the cartridge goes, and the loading screen names it."""
    class Loaded(Exception):
        pass
    step = Shown.step
    seen, films = [], []

    def film(c):
        c.film = []
        films.append((c.picture(), c.film))

    def watch(self, pc):
        if pc == 0x09cc and any('Loading' in line for line in self.text()):
            seen.append([line for line in self.text() if line])
            if len(seen) > 1:
                raise Loaded
        return step(self, pc)
    Shown.step = watch
    try:
        go(tree(SHELF), [RIGHT, film, A], colour)
    except Loaded:
        pass
    finally:
        Shown.step = step
    assert seen and 'Wario Land' in seen[-1], seen
    from PIL import ImageChops
    still, frames = films[0]
    down = 0
    for n, now in enumerate(frames):            # the same cartridge all the way down, into a console that stays put
        if len(now.crop((40, 16, 120, 104)).getcolors()) == 1:
            break
        lower = next((d for d in range(down, 88) if not ImageChops.difference(now.crop((40, 16 + d, 120, 104)), still.crop((40, 16, 120, 104 - d))).getbbox()), None)
        assert lower is not None, f'frame {n}: not the cartridge, {down} lines down or more'
        assert not ImageChops.difference(now.crop((0, 120, 160, 144)), still.crop((0, 120, 160, 144))).getbbox(), f'frame {n}: the console changed'
        down = lower
    assert down > 70, f'only went {down} lines down'


SCENARIOS = [shelf, color_games, lines_switch, walk, split, dot, scrolling, favourites, many_favourites, tags, settings, pinned, themes, help_pages, fresh_card, viewers, manual, box, box_crossing, box_nearest, box_pictures, crowd,
             sorting, ring, holding, starting]


def turning_box(presses, code):
    """Each of `presses` in the box viewer, as what the pad says at each look, on a Color: for each of
    the machine's waits (side, angle, picture, what was filmed on the way there)."""
    sizes = dict(F=(280, 280), R=(48, 280), B=(280, 280), L=(48, 280), T=(280, 48), U=(280, 48))
    faces = {k: drawing(*size, n) for n, (k, size) in enumerate(sizes.items())}
    made = {'TURNDATA.BIN': make_x7_box.turn_data(faces), 'TURNFLAT.BIN': make_x7_box.turn_data(faces, 16),
            'SCREENFZ.BIN': make_x7_box.encode(drawing(160, 144, 0))[0]}      # without a front there is no line for the viewer
    seen, step, presses = [], Shown.step, list(presses) + [[PAD['B']]]

    def watch(self, pc):
        if self.mem[0xbd08] == 8 and pc == SYM['wait_press']:
            self.pad, self.due = [0], 2
        if self.mem[0xbd08] == 8 and pc == SYM['pressed'] and getattr(self, 'due', 0):
            self.due -= 1
            if not self.due:
                film, self.film = self.film, []
                seen.append((self.mem[0xd430], self.mem[0xd5b0], self.picture(), film, self.mem[0xd5b4] == 0x40))
                self.pad = list(presses.pop(0)) if presses else [0]
        return step(self, pc)
    Shown.step = watch
    data = tree(SHELF)
    data['SYSTEM']['SLOT']['BOXES'] = boxes(made, code)
    try:
        go(data, [SELECT] + [DOWN] * 4 + [A, see('Tetris'), RIGHT, see('Wario Land')], True, [0], 0)
    finally:
        Shown.step = step
    assert not presses, f'{len(presses)} were never pressed'
    return seen


def smooth(colour):
    """The box turns through pictures between the angles, at a good rate, each whole; holding goes on."""
    from PIL import ImageChops
    R, L = [PAD['R']], [PAD['L']]
    seen = turning_box([R, R * 4, L, [12], R, L], SPIN)
    _same([(face, angle) for face, angle, *_ in seen], [(0, 0), (0, 1), (0, 5), (0, 4), (0, 4), (0, 5), (0, 4)])
    assert all(run for *_, run in seen), 'it is not the file that turns it'
    for n, steps in ((1, 1), (2, 4), (3, 1), (5, 1), (6, 1)):
        film, kinds = seen[n][3], []
        for im in film:
            if not kinds or ImageChops.difference(im, kinds[-1]).getbbox():
                kinds.append(im)
        _same(len(kinds), 1 + 2 * steps)        # so none was half drawn, or changed while it was up
        same = [not ImageChops.difference(im, kinds[-1]).getbbox() for im in film].index(True)
        assert same <= 2 * steps * 4 + 3, f'{same} frames for {2 * steps} pictures'
    for a, b in ((3, 1), (6, 4)):               # and the same angle looks the same both ways
        if seen[a][:2] == seen[b][:2]:
            assert not ImageChops.difference(seen[a][2], seen[b][2]).getbbox(), f'{seen[a][:2]} is not the same again'


def smooth_faces(colour, start=()):
    """Face on, the smooth turn's box is the stepped one's, but for a pixel's rounding."""
    from PIL import ImageChops, ImageStat
    R = [PAD['R']]
    runs = [turning_box([*start, R * 7, R * 7], SPIN), turning_box([*start, *[R] * 14], b'')]
    ends = [{face: im for face, angle, im, *_ in run[len(start):] if angle == 0} for run in runs]
    _same([sorted(e) for e in ends], [[0, 1, 2]] * 2)
    for face in ends[0]:
        off = sum(ImageStat.Stat(ImageChops.difference(ends[0][face], ends[1][face])).mean) / 3
        assert off < 6, f'side {face} is {off:.1f} off'


def smooth_plain(colour):
    """The same with the line colours switched off (Select + Start)."""
    smooth_faces(colour, [[12]])


def smooth_file(colour):
    """A file from another build is not run: the box turns in steps."""
    checks = [n + 1 for n in range(60) if SPIN[n] == 0xfe]      # the two halves of the sum it looks for
    for spoilt in checks[-2:]:
        code = bytearray(SPIN)
        code[spoilt] ^= 1
        seen = turning_box([[PAD['R']]], bytes(code))
        _same([(face, angle, run) for face, angle, _, _, run in seen], [(0, 0, False), (0, 1, False)])


box_stepped, box_crossing_stepped, box_nearest_stepped = map(stepped, (box, box_crossing, box_nearest))
COLOR_ONLY = [box_stepped, box_crossing_stepped, box_nearest_stepped, smooth, smooth_faces, smooth_plain, smooth_file]
SCENARIOS += COLOR_ONLY         # an original Game Boy never uses the file


def one(job):
    name, colour = job
    began = time.time()
    out, sys.stdout = sys.stdout, io.StringIO()
    try:
        rom()
        globals()[name](colour)
        wrong = None
    except Exception as e:                      # a report, whatever went wrong
        wrong = f'{type(e).__name__}: {e}'
    said, sys.stdout = sys.stdout.getvalue(), out
    return name, colour, wrong, time.time() - began, '\n'.join(line for line in said.splitlines() if line.startswith('    '))


if __name__ == '__main__':
    jobs = [(s.__name__, colour) for s in SCENARIOS if not sys.argv[1:] or s.__name__ in sys.argv[1:] for colour in (True, False)
            if colour or s not in COLOR_ONLY]
    failed = 0
    with ProcessPoolExecutor(min(len(jobs), max(1, (os.cpu_count() or 2) * 3 // 4))) as pool:
        for name, colour, wrong, took, said in pool.map(one, jobs):
            failed += bool(wrong)
            print(f'{"WRONG" if wrong else "OK   "} {name}, {"Color" if colour else "original Game Boy"}, {took:.0f} s{": " + wrong if wrong else ""}')
            if said:
                print(said)
    sys.exit(f'{failed} of {len(jobs)} went wrong' if failed else 0)
