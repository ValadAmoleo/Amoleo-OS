"""Run the whole file browser, real OS routines included, against a small fake FAT32 card.

usage: emulate.py [stock|patched]     (run beside out/GBCOS.BIN)
Only the sector read, the button wait and the video hardware are faked."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
from patch_screen import build              # noqa: E402

MOUNT, DISK_READ, KEY_WAIT = 0x2efa, 0x28e1, 0x1fb5
A, B, SELECT, START, RIGHT, LEFT, UP, DOWN = (1 << i for i in range(8))


class Card:
    """Sparse FAT32 volume without a partition table, one sector per cluster."""
    RESERVED, FATSZ, CLUSTERS = 32, 560, 70000

    def __init__(self, tree):
        self.sectors, self.fat, self.next = {}, {0: 0x0ffffff8, 1: 0x0fffffff}, 2
        boot = bytearray(512)
        boot[:11] = b'\xeb\x58\x90MSDOS5.0'
        struct.pack_into('<HBHBHHBHHHII', boot, 11, 512, 1, self.RESERVED, 2, 0, 0, 0xf8, 0, 63, 255, 0,
                         self.RESERVED + 2 * self.FATSZ + self.CLUSTERS)
        struct.pack_into('<IHHIHH', boot, 36, self.FATSZ, 0, 0, 2, 1, 6)
        boot[66] = 0x29
        boot[71:90] = b'TESTCARD   FAT32   '
        boot[510:] = b'\x55\xaa'
        self.sectors[0] = bytes(boot)
        self.directory(tree, 0)
        for n in range(self.FATSZ):
            s = b''.join(struct.pack('<I', self.fat.get(n * 128 + i, 0)) for i in range(128))
            self.sectors[self.RESERVED + n] = self.sectors[self.RESERVED + self.FATSZ + n] = s

    def alloc(self, data):
        chunks = [data[i:i + 512] for i in range(0, len(data), 512)] or [b'']
        first = self.next
        for i, chunk in enumerate(chunks):
            c = self.next
            self.next += 1
            self.fat[c] = c + 1 if i + 1 < len(chunks) else 0x0fffffff
            self.sectors[self.RESERVED + 2 * self.FATSZ + c - 2] = chunk.ljust(512, b'\0')
        return first

    @staticmethod
    def entry(short, attr, cluster, size):
        e = bytearray(32)
        e[:11], e[11] = short, attr
        struct.pack_into('<H', e, 20, cluster >> 16)
        struct.pack_into('<HI', e, 26, cluster & 0xffff, size)
        return bytes(e)

    def names(self, name, n, attr, cluster, size):
        stem, _, ext = name.rpartition('.') if '.' in name else (name, '', '')
        plain = len(stem) <= 8 and len(ext) <= 3 and name == name.upper() and ' ' not in name
        if plain:
            return self.entry(stem.ljust(8).encode() + ext.ljust(3).encode(), attr, cluster, size)
        tail = f'~{n}'
        short = (stem.upper().replace(" ", "")[:8 - len(tail)] + tail).ljust(8).encode() + ext[:3].upper().ljust(3).encode()
        check = 0
        for b in short:
            check = ((check >> 1) + ((check & 1) << 7) + b) & 0xff
        units = list(name.encode('utf-16le')) + [0, 0]
        parts = [units[i:i + 26] for i in range(0, len(units), 26)]
        out = b''
        for i in range(len(parts), 0, -1):
            p = bytes(parts[i - 1]).ljust(26, b'\xff')
            e = bytearray(32)
            e[0] = i | (0x40 if i == len(parts) else 0)
            e[1:11], e[11], e[13], e[14:26], e[28:32] = p[:10], 0x0f, check, p[10:22], p[22:26]
            out += e
        return out + self.entry(short, attr, cluster, size)

    def directory(self, tree, parent):
        size = 64 + sum(32 * (2 + len(n) // 13) for n in tree)
        me = self.alloc(bytes(size))
        data = b''
        if me != 2:
            data += self.entry(b'.          ', 0x10, me, 0)
            data += self.entry(b'..         ', 0x10, parent if parent != 2 else 0, 0)
        for n, (name, value) in enumerate(tree.items(), 1):
            if isinstance(value, dict):
                data += self.names(name, n, 0x10, self.directory(value, me), 0)
            else:
                data += self.names(name, n, 0x20, self.alloc(value) if value else 0, len(value))
        for i in range((size + 511) // 512):
            self.sectors[self.RESERVED + 2 * self.FATSZ + me - 2 + i] = data[i * 512:i * 512 + 512].ljust(512, b'\0')
        return me


class Cpu:
    def __init__(self, rom, card, keys):
        self.mem = bytearray(0x10000)
        self.mem[:0x8000] = rom[:0x8000]
        self.mem[0xa000:0xc000] = rom[0x8000:0xa000]
        self.image, self.banks, self.mem[0xbd08] = rom, {}, 4    # part 4: the browser
        self.mode = 2
        self.sel = 0x10
        self.pad = []                   # buttons held, one byte per look at the pad
        self.vram = [bytearray(0x2000), bytearray(0x2000)]
        self.wbank, self.wrams = 1, {}      # work RAM bank at D000
        self.card, self.keys, self.vbk = card, list(keys), 0
        self.r = dict(a=0, b=0, c=0, d=0, e=0, h=0, l=0)
        self.z = self.n = self.hc = self.cy = 0
        self.sp = self.low = 0xdfff
        self.screens, self.reads, self.ly = [], [], 0

    def read(self, a):
        if a == 0xff4f:
            return 0xfe | self.vbk
        if a in (0xff41, 0xff44):          # each look moves the screen on: modes 2, 3, 0
            self.mode = {2: 3, 3: 0, 0: 2}[self.mode]
            if self.mode == 2:
                self.ly = (self.ly + 1) % 154
            return self.mode if a == 0xff41 else self.ly
        if a == 0xff00:
            held = self.pad[0] if self.pad else 0
            return 0xff ^ (held >> 4 if self.sel == 0x20 else held & 15)
        if a == 0xff0f:
            return 1                        # vertical blank has always just begun
        if 0x8000 <= a < 0xa000:
            return self.vram[self.vbk][a - 0x8000]
        return self.mem[a]

    def write(self, a, v):
        if a == 0xff00:
            if v == 0x30 and self.pad:
                self.pad.pop(0)             # one scripted look is over
            self.sel = v
        v &= 0xff
        if a == 0xff70:
            new = v & 7 or 1
            if new != self.wbank:
                self.wrams[self.wbank] = self.mem[0xd000:0xe000]
                self.mem[0xd000:0xe000] = self.wrams.get(new, bytes(0x1000))
                self.wbank = new
        if a == 0xff4f:
            self.vbk = v & 1
        elif 0x8000 <= a < 0xa000:
            self.vram[self.vbk][a - 0x8000] = v
        elif a >= 0xa000:
            if a == 0xbd08 and v != self.mem[a]:
                self.switch(v)
            self.mem[a] = v

    def switch(self, bank):
        """Map another 8 KB part of the file at A000 (bc00-bcff goes with it)."""
        self.banks[self.mem[0xbd08]] = self.mem[0xa000:0xbd00]
        start = bank * 0x2000
        self.mem[0xa000:0xbd00] = self.banks.get(bank, self.image[start:start + 0x1d00])

    def word(self, a):
        return self.read(a) | self.read(a + 1) << 8

    def pair(self, p):
        if p == 'sp':
            return self.sp
        if p == 'af':
            return self.r['a'] << 8 | self.z << 7 | self.n << 6 | self.hc << 5 | self.cy << 4
        return self.r[p[0]] << 8 | self.r[p[1]]

    def set_pair(self, p, v):
        v &= 0xffff
        if p == 'sp':
            self.sp = v
            self.low = min(self.low, v)
        elif p == 'af':
            self.r['a'] = v >> 8
            self.z, self.n, self.hc, self.cy = v >> 7 & 1, v >> 6 & 1, v >> 5 & 1, v >> 4 & 1
        else:
            self.r[p[0]], self.r[p[1]] = v >> 8, v & 0xff

    def get(self, i):
        n = 'bcdehl?a'[i]
        return self.read(self.pair('hl')) if n == '?' else self.r[n]

    def put(self, i, v):
        n = 'bcdehl?a'[i]
        if n == '?':
            self.write(self.pair('hl'), v)
        else:
            self.r[n] = v & 0xff

    def push(self, v):
        assert self.wbank == 1, 'stack used with another work RAM bank mapped'
        self.set_pair('sp', self.sp - 2)
        self.write(self.sp, v)
        self.write(self.sp + 1, v >> 8)

    def pop(self):
        v = self.word(self.sp)
        self.sp = (self.sp + 2) & 0xffff
        return v

    def text(self):
        raw = self.mem[0xc145:0xc145 + 360]       # highlighted text is the character + 0x80
        show = ''.join(chr(b & 127) if 32 <= b & 127 < 127 else ' ' for b in raw)
        return [show[y * 20:y * 20 + 20].strip() for y in range(18)]

    def run(self, pc, stop=0xfff0, limit=30_000_000):
        self.push(stop)
        for _ in range(limit):
            if pc == stop:
                return True
            # a patched menu jumps from the read to its spinner, which comes back 4 bytes
            # in with the stack already opened by 4; let that code run first
            moved = 4 if self.mem[DISK_READ] == 0xc3 else 0
            if pc == DISK_READ + moved:
                lo, hi, buf, count = (self.word(self.sp + moved + i) for i in (2, 4, 6, 8))
                first = lo | hi << 16
                self.reads.append((first, count, buf))
                for n in range(count):
                    for i, byte in enumerate(self.card.sectors.get(first + n, bytes(512))):
                        self.write(buf + n * 512 + i, byte)
                self.r['e'] = 0
                self.sp += moved
                pc = self.pop()
                continue
            if pc == KEY_WAIT:
                self.screens.append((self.text(), {k: self.word(a) for k, a in
                                                   (('selected', 0xbc84), ('depth', 0xbc86), ('count', 0xbc8c))}))
                if not self.keys:
                    return False
                self.r['e'] = self.keys.pop(0)
                pc = self.pop()
                continue
            pc = self.step(pc)
        raise AssertionError(f'did not finish, at {pc:04x}')

    def cond(self, i):
        return (not self.z, self.z, not self.cy, self.cy)[i]

    def alu(self, op, v):
        a = self.r['a']
        c = self.cy if op in (1, 3) else 0
        if op in (0, 1):
            t = a + v + c
            self.hc, self.cy, self.n = int((a & 15) + (v & 15) + c > 15), int(t > 255), 0
        elif op in (2, 3, 7):
            t = a - v - c
            self.hc, self.cy, self.n = int((a & 15) - (v & 15) - c < 0), int(t < 0), 1
        else:
            t = (a & v, a ^ v, a | v)[op - 4]
            self.hc, self.cy, self.n = int(op == 4), 0, 0
        self.z = int(t & 255 == 0)
        if op != 7:
            self.r['a'] = t & 255

    def rotate(self, kind, v):
        c = self.cy
        if kind == 0:
            self.cy, v = v >> 7, v << 1 | v >> 7
        elif kind == 1:
            self.cy, v = v & 1, v >> 1 | (v & 1) << 7
        elif kind == 2:
            self.cy, v = v >> 7, v << 1 | c
        elif kind == 3:
            self.cy, v = v & 1, v >> 1 | c << 7
        elif kind == 4:
            self.cy, v = v >> 7, v << 1
        elif kind == 5:
            self.cy, v = v & 1, v >> 1 | v & 0x80
        elif kind == 6:
            self.cy, v = 0, v << 4 | v >> 4
        else:
            self.cy, v = v & 1, v >> 1
        return v & 255

    def add_sp(self, n):
        self.hc, self.cy = int((self.sp & 15) + (n & 15) > 15), int((self.sp & 255) + (n & 255) > 255)
        self.z = self.n = 0
        return (self.sp + (n - 256 if n > 127 else n)) & 0xffff

    def step(self, pc):
        op, n, nn = self.read(pc), self.read(pc + 1), self.word(pc + 1)
        x, y, z = op >> 6, op >> 3 & 7, op & 7
        p, q = y >> 1, y & 1
        rel = pc + 2 + (n - 256 if n > 127 else n)
        rp, rp2 = ('bc', 'de', 'hl', 'sp')[p], ('bc', 'de', 'hl', 'af')[p]
        if op == 0xcb:
            x, y, z = n >> 6, n >> 3 & 7, n & 7
            v = self.get(z)
            if x == 0:
                v = self.rotate(y, v)
                self.z, self.n, self.hc = int(v == 0), 0, 0
                self.put(z, v)
            elif x == 1:
                self.z, self.n, self.hc = int(not v >> y & 1), 0, 1
            else:
                self.put(z, v & ~(1 << y) if x == 2 else v | 1 << y)
            return pc + 2
        if x == 1:
            assert op != 0x76, 'halt'
            self.put(y, self.get(z))
            return pc + 1
        if x == 2:
            self.alu(y, self.get(z))
            return pc + 1
        if x == 0:
            if z == 0:
                if y == 0:
                    return pc + 1
                if y == 1:
                    self.write(nn, self.sp)
                    self.write(nn + 1, self.sp >> 8)
                    return pc + 3
                if y == 2:
                    return pc + 2
                return rel if y == 3 or self.cond(y - 4) else pc + 2
            if z == 1:
                if q == 0:
                    self.set_pair(rp, nn)
                    return pc + 3
                h, v = self.pair('hl'), self.pair(rp)
                self.hc, self.cy, self.n = int((h & 0xfff) + (v & 0xfff) > 0xfff), int(h + v > 0xffff), 0
                self.set_pair('hl', h + v)
                return pc + 1
            if z == 2:
                a = self.pair(('bc', 'de', 'hl', 'hl')[p])
                if q == 0:
                    self.write(a, self.r['a'])
                else:
                    self.r['a'] = self.read(a)
                if p >= 2:
                    self.set_pair('hl', a + (1 if p == 2 else -1))
                return pc + 1
            if z == 3:
                self.set_pair(rp, self.pair(rp) + (1 if q == 0 else -1))
                return pc + 1
            if z in (4, 5):
                old = self.get(y)
                v = (old + (1 if z == 4 else -1)) & 255
                self.z, self.n = int(v == 0), int(z == 5)
                self.hc = int(old & 15 == (15 if z == 4 else 0))
                self.put(y, v)
                return pc + 1
            if z == 6:
                self.put(y, n)
                return pc + 2
            if y < 4:
                self.r['a'] = self.rotate(y, self.r['a'])
                self.z = self.n = self.hc = 0
            elif y == 4:
                a, adjust = self.r['a'], 0
                if self.hc or (not self.n and a & 15 > 9):
                    adjust = 6
                if self.cy or (not self.n and a > 0x99):
                    adjust |= 0x60
                    self.cy = 1
                self.r['a'] = (a - adjust if self.n else a + adjust) & 255
                self.z, self.hc = int(self.r['a'] == 0), 0
            elif y == 5:
                self.r['a'] ^= 255
                self.n = self.hc = 1
            else:
                self.cy = 1 if y == 6 else 1 - self.cy
                self.n = self.hc = 0
            return pc + 1
        if z == 0:
            if y < 4:
                return self.pop() if self.cond(y) else pc + 1
            if y == 4:
                self.write(0xff00 + n, self.r['a'])
            elif y == 6:
                self.r['a'] = self.read(0xff00 + n)
            elif y == 5:
                self.sp = self.add_sp(n)
                self.low = min(self.low, self.sp)
            else:
                self.set_pair('hl', self.add_sp(n))
            return pc + 2
        if z == 1:
            if q == 0:
                self.set_pair(rp2, self.pop())
                return pc + 1
            if p < 2:
                return self.pop()
            if p == 2:
                return self.pair('hl')
            self.set_pair('sp', self.pair('hl'))
            return pc + 1
        if z == 2:
            if y < 4:
                return nn if self.cond(y) else pc + 3
            a = 0xff00 + self.r['c'] if y in (4, 6) else nn
            if y in (4, 5):
                self.write(a, self.r['a'])
            else:
                self.r['a'] = self.read(a)
            return pc + (1 if y in (4, 6) else 3)
        if z == 3:
            return nn if y == 0 else pc + 1
        if z == 4 or (z == 5 and q):
            if z == 5 or self.cond(y):
                self.push(pc + 3)
                return nn
            return pc + 3
        if z == 5:
            self.push(self.pair(rp2))
            return pc + 1
        if z == 6:
            self.alu(y, n)
            return pc + 2
        self.push(pc + 1)
        return y * 8


TREE = {
    'GBCSYS': {'GBCOS.BIN': b'x' * 1024, 'ART': {}},
    'Games': {'GB': {'Backups': {'Tetris': {'Tetris.gb': bytes(32768)}}},
              'GBC': {'Backups': {}}},
}


GAME = lambda *names: {n: {n + '.gb': bytes(1024)} for n in names}
SHELVES = {
    'GBCSYS': {'GBCOS.BIN': b'x' * 1024, 'A': {}},
    'Games': {'GB': {'Backups': GAME('Tetris', 'Wario'),
                     'Backups-Demos': GAME('Demo One'),
                     'Extras': GAME('Homebrew')},
              'GBC': {'Backups': GAME('Zelda')}},
}


def boot(rom, keys, tree=TREE):
    cpu = Cpu(rom, Card(tree), keys)
    assert cpu.run(MOUNT), 'mount did not return'
    assert cpu.r['e'] == 0, f'mount error {cpu.r["e"]:02x}'
    cpu.sp = 0xdfff
    cpu.run(0xa000)
    return cpu


if __name__ == '__main__':
    stock = Path('out/GBCOS.BIN').read_bytes()
    rom = stock if sys.argv[1:] == ['stock'] else build(stock)[0]
    step = DOWN if rom is stock else RIGHT                  # the patch steps with Left/Right
    # into Games and down to a shelf, round the shelves with Up/Down, back out
    walk = [step, A, A, A] if rom is stock else []          # the patch starts on the first shelf
    cpu = boot(rom, walk + [DOWN, DOWN, UP, RIGHT, SELECT, B, B, B, B], SHELVES)
    for text, state in cpu.screens:
        print(state, text[0], '|', [line for line in text[1:] if line])
    print(f'deepest stack {0xdfff - cpu.low}')
