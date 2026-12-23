"""Run the patched drawing code in a small SM83 interpreter, with the OS faked.

usage: check_screen.py [art.ART "Rom name.gbc"]   (run beside out/GBCOS.BIN)
It checks the calls, the stack, the art path, VRAM contents and the clean-up.
It cannot check the real OS routines or that the spare area stays untouched."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
from patch_screen import build              # noqa: E402
import gbc_art                              # noqa: E402

rom, sym = build(Path('out/GBCOS.BIN').read_bytes())


def art_path(name):
    f = gbc_art.file_name(name)
    return f'/SYSTEM/SLOT/CARTS/X7/{f[0]}/' + f.replace('.', '')


class Machine:
    def __init__(self, name, art, colour=True):
        self.mem = bytearray(0x10000)
        self.mem[0x0200:0x0300] = rom[0x0200:0x0300]
        self.mem[0xa000:0xc000] = rom[0x8000:0xa000]
        self.vram = [bytearray(0x2000), bytearray(0x2000)]
        self.mem[0xbd08], self.banks = 4, {}      # the 8 KB part of the file at A000
        self.colour, self.vbk = colour, 0
        self.palette, self.bcps = bytearray(64), 0
        self.name, self.art = name, art
        self.opened = None
        self.sector = 0
        self.r = dict(a=0, b=0, c=0, d=0, e=0, h=0, l=0)
        self.z = self.cy = 0
        for a, b in ((0x73e1, 0x7d00), (0x0067, 0x0100), (0x0150, 0x01f0), (0x0043, 0x0066)):    # our ROM code
            self.mem[a:b] = rom[a:b]
        self.sp = 0xdfff - 16
        self.low = self.sp
        self.mem[0xc145:0xc145 + 360] = b' ' * 360
        self.cursor = [0, 0]
        self.mem[0xbc84:0xbc86] = (2).to_bytes(2, 'little')
        self.mem[0xbc8c:0xbc8e] = (5).to_bytes(2, 'little')       # entries in the folder
        self.mem[0xbc9a] = 0                    # not just switched on
        self.mem[0xc6f3:0xc6f3 + 20] = bytes(range(20))            # their ids
        self.mem[0xbc94:0xbc96] = (0xbd40).to_bytes(2, 'little')
        for i in range(5):
            self.mem[0xbd40 + i * 4:0xbd44 + i * 4] = (0x11220000 + i).to_bytes(4, 'little')

    # memory ---------------------------------------------------------------
    def read(self, a):
        if a == 0xff4f:
            return 0xfe | self.vbk if self.colour else 0xff
        if a == 0xff41:
            return 0
        if 0x8000 <= a < 0xa000:
            return self.vram[self.vbk][a - 0x8000]
        return self.mem[a]

    def write(self, a, v):
        v &= 0xff
        if a == 0xff4f:
            self.vbk = v & 1 if self.colour else 0
        elif a == 0xff68:
            self.bcps = v
        elif a == 0xff69:
            self.palette[self.bcps & 63] = v
            if self.bcps & 0x80:
                self.bcps = 0x80 | (self.bcps + 1) & 63
        elif 0x8000 <= a < 0xa000:
            self.vram[self.vbk][a - 0x8000] = v
        else:
            assert a >= 0xa000, f'write to ROM {a:04x}'
            own = self.mem[0xbd08] == 8 and a in (sym['many'], sym['static'])    # part 8's variables
            assert own or not 0xa000 <= a < sym['attrs'] and not (0xbc00 <= a < 0xbd00 and not 0xbcb0 <= a < 0xbcb4), f'write to overlay {a:04x}'
            if a == 0xbd08 and v != self.mem[a]:
                self.banks[self.mem[a]] = self.mem[0xa000:0xbd00]
                self.mem[0xa000:0xbd00] = self.banks.get(v, rom[v * 0x2000:v * 0x2000 + 0x1d00])
            self.mem[a] = v

    def word(self, a):
        return self.read(a) | self.read(a + 1) << 8

    def pair(self, p):
        if p == 'sp':
            return self.sp
        if p == 'af':
            return self.r['a'] << 8 | self.z << 7 | self.cy << 4
        return self.r[p[0]] << 8 | self.r[p[1]]

    def set_pair(self, p, v):
        v &= 0xffff
        if p == 'sp':
            self.sp = v
        elif p == 'af':
            self.r['a'], self.z, self.cy = v >> 8, v >> 7 & 1, v >> 4 & 1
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
        self.sp -= 2
        self.low = min(self.low, self.sp)
        self.write(self.sp, v)
        self.write(self.sp + 1, v >> 8)

    def pop(self):
        v = self.word(self.sp)
        self.sp += 2
        return v

    # the faked OS ---------------------------------------------------------
    def text(self, a):
        out = bytearray()
        while self.read(a):
            out.append(self.read(a))
            a += 1
        return bytes(out)

    def show(self, s):
        x, y = self.cursor
        for ch in s[:20 - x]:
            self.mem[0xc145 + y * 20 + x] = ch
            x += 1
        self.cursor = [0, y + 1]            # assumed: print ends the line

    def os_call(self, target):
        a = self.sp + 2
        slot = next(s for s in range(0, 0x80, 2) if self.word(0x200 + s) == target)
        result = 0
        if slot == 0x4e:                    # entry(id, buffer)
            buf = self.word(a + 4)
            data = self.name.encode('ascii') + b'\0'
            self.mem[buf:buf + len(data)] = data
        elif slot == 0x22:
            self.show(self.text(self.word(a)))
        elif slot == 0x2a:
            self.show(self.text(self.word(a)))
        elif slot == 0x38:
            self.cursor = [self.read(a), self.read(a + 1)]
        elif slot == 0x3c:
            pass
        elif slot == 0x00:                  # fill(char, x, y, w, h)
            ch, x, y, w, h = self.read(a), *[self.read(a + i) for i in range(2, 6)]
            for row in range(y, y + h):
                self.mem[0xc145 + row * 20 + x:0xc145 + row * 20 + x + w] = bytes([ch]) * w
        elif slot == 0x36:                  # flush the text buffer to the map
            assert self.vbk == 0
            for row in range(18):
                self.vram[0][0x1800 + row * 32:0x1800 + row * 32 + 20] = \
                    self.mem[0xc145 + row * 20:0xc145 + row * 20 + 20]
        elif slot == 0x48:                  # open(path, fil, mode)
            path = self.text(self.word(a)).decode('ascii')
            fil = self.word(a + 2)
            assert self.word(a + 4) == 0, 'not opened for reading'
            self.write(fil + 228, 0xaa)     # a FIL is 229 bytes
            self.opened = path
            self.sector = 0
            result = 0 if self.art and path == art_path(self.name) else 4
        elif slot == 0x4a:                  # read(buffer, sectors, flag)
            buf, count = self.word(a), self.word(a + 2)
            assert count == 1 and self.read(a + 4) == 1
            data = self.art[self.sector * 512:self.sector * 512 + 512]
            for i, byte in enumerate(data):
                self.write(buf + i, byte)
            self.sector += 1
        else:
            raise AssertionError(f'unexpected OS slot {slot:02x}')
        for k in 'abcdhl':                  # a C callee may trash these
            self.r[k] = 0xaa
        self.r['e'] = result

    # the CPU --------------------------------------------------------------
    def run(self, pc, stop, limit=2_000_000):
        for _ in range(limit):
            if pc == stop:
                return
            if 0x0400 <= pc < 0x8000 and not 0x73e1 <= pc < 0x7d00:    # an OS routine, not our code
                self.os_call(pc)
                pc = self.pop()
                continue
            if pc == 0xa8b6:                # stock: full name on rows 14-17
                name = self.text(self.word(self.sp + 2))
                for i in range(3):
                    self.cursor = [0, 14 + i]
                    self.show(name[i * 20:i * 20 + 20])
                pc = self.pop()
                continue
            pc = self.step(pc)
        raise AssertionError('did not finish')

    def cond(self, i):
        return (not self.z, self.z, not self.cy, self.cy)[i]

    def alu(self, op, v):
        a = self.r['a']
        carry = self.cy if op in (1, 3) else 0
        if op in (0, 1):
            t = a + v + carry
            self.cy = t > 0xff
        elif op in (2, 3, 7):
            t = a - v - carry
            self.cy = t < 0
        else:
            t = (a & v, a ^ v, a | v)[op - 4]
            self.cy = 0
        self.z = int(t & 0xff == 0)
        self.cy = int(self.cy)
        if op != 7:
            self.r['a'] = t & 0xff

    def step(self, pc):
        op = self.read(pc)
        n = self.read(pc + 1)
        nn = self.word(pc + 1)
        x, y, z = op >> 6, op >> 3 & 7, op & 7
        p, q = y >> 1, y & 1
        signed = n - 256 if n > 127 else n
        rp = ('bc', 'de', 'hl', 'sp')[p]
        rp2 = ('bc', 'de', 'hl', 'af')[p]
        if op == 0xcb:
            x, y, z = n >> 6, n >> 3 & 7, n & 7
            v = self.get(z)
            if x == 0:
                if y == 4:                  # sla
                    self.cy, v = v >> 7, v << 1 & 0xff
                elif y == 2:                # rl
                    self.cy, v = v >> 7, (v << 1 | self.cy) & 0xff
                elif y == 6:                # swap
                    self.cy, v = 0, (v << 4 | v >> 4) & 0xff
                else:
                    raise AssertionError(f'cb {n:02x}')
                self.z = int(v == 0)
                self.put(z, v)
            elif x == 1:
                self.z = int(not v >> y & 1)
            else:
                raise AssertionError(f'cb {n:02x}')
            return pc + 2
        if x == 1:
            self.put(y, self.get(z))
            return pc + 1
        if x == 2:
            self.alu(y, self.get(z))
            return pc + 1
        if x == 0:
            if op == 0x18:
                return pc + 2 + signed
            if z == 0 and y >= 4:
                return pc + 2 + (signed if self.cond(y - 4) else 0)
            if z == 1:
                if q == 0:
                    self.set_pair(rp, nn)
                    return pc + 3
                t = self.pair('hl') + self.pair(rp)
                self.cy = int(t > 0xffff)
                self.set_pair('hl', t)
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
                v = (self.get(y) + (1 if z == 4 else -1)) & 0xff
                self.z = int(v == 0)
                self.put(y, v)
                return pc + 1
            if z == 6:
                self.put(y, n)
                return pc + 2
        else:
            if op == 0xe0:
                self.write(0xff00 + n, self.r['a'])
                return pc + 2
            if op == 0xf0:
                self.r['a'] = self.read(0xff00 + n)
                return pc + 2
            if op == 0xe8:
                self.sp = self.sp + signed & 0xffff
                self.low = min(self.low, self.sp)
                return pc + 2
            if op == 0xf8:
                self.set_pair('hl', self.sp + signed)
                return pc + 2
            if op == 0xea:
                self.write(nn, self.r['a'])
                return pc + 3
            if op == 0xfa:
                self.r['a'] = self.read(nn)
                return pc + 3
            if op == 0xc9:
                return self.pop()
            if op == 0xe9:
                return self.pair('hl')
            if op == 0xc3:
                return nn
            if z == 2 and y < 4:
                return nn if self.cond(y) else pc + 3
            if op == 0xcd:
                self.push(pc + 3)
                return nn
            if z == 0 and y < 4:            # ret cc
                return self.pop() if self.cond(y) else pc + 1
            if op == 0xf9:
                self.sp = self.pair('hl')
                self.low = min(self.low, self.sp)
                return pc + 1
            if z == 4 and y < 4:
                if not self.cond(y):
                    return pc + 3
                self.push(pc + 3)
                return nn
            if z == 5 and q == 0:
                self.push(self.pair(rp2))
                return pc + 1
            if z == 1 and q == 0:
                self.set_pair(rp2, self.pop())
                return pc + 1
            if z == 6:
                self.alu(y, n)
                return pc + 2
        raise AssertionError(f'opcode {op:02x} at {pc:04x}')


def draw(machine):
    start = machine.sp
    machine.run(sym['normal'], 0xa871)
    assert machine.sp == start, f'stack off by {machine.sp - start}'
    assert machine.pair('bc') == 0x0200 and machine.vbk == 0
    return [machine.mem[0xc145 + y * 20:0xc145 + y * 20 + 20].decode('latin1') for y in range(18)]


def cells(machine, bank):
    return [machine.vram[bank][0x1800 + y * 32 + x] for y in range(2, 13) for x in range(5, 15)]


NAME = sys.argv[2] if len(sys.argv) > 2 else 'Super Mario Land 2 - 6 Golden Coins (USA, Europe).gb'
if len(sys.argv) > 1:
    ART = Path(sys.argv[1]).read_bytes()
else:
    ART = bytes((i * 7 + i // 512) & 0xff for i in range(gbc_art.SIZE))

# with art
m = Machine(NAME, ART)
screen = draw(m)
assert m.opened == art_path(NAME), m.opened
assert m.mem[0xc6f3:0xc6f3 + 20] == bytes(range(20)), 'the entry list was not put back'
assert m.palette[32:64] == ART[:32], 'palettes'
assert m.palette[:32] == bytes(32), 'the menu palettes were touched'
assert m.vram[1][0x800:0x1000] == ART[2560:4608], 'tiles'
assert cells(m, 1) == list(ART[32:142]), 'attributes'
assert cells(m, 0) == list(range(0x80, 0x80 + 110)), 'tile numbers'
print(f'OK with art: opened {m.opened}, deepest stack {0xdfff - m.low} bytes')

# the button hook takes it down again
m.mem[0xc100:0xc103] = bytes([0x21, 0, 0])
m.set_pair('hl', 0x0100)
m.mem[0x0100] = 0xc9                        # fake wait routine: ret
m.push(0xc000)
m.r['e'] = 0x42
start = m.sp
m.run(sym['keyhook'], 0xc000)
assert m.sp == start + 2 and m.r['e'] == 0x42 and m.vbk == 0, 'hook'
assert set(cells(m, 1)) == {0} and set(cells(m, 0)) == {0x20}, 'picture left behind'
print('OK button hook clears the picture and keeps the button')

# no art file, on either
for colour in (True, False):
    machine = Machine(NAME, None, colour)
    screen = draw(machine)
    assert screen[7][3:17].rstrip() == NAME[:14].rstrip(), screen[7]
    assert set(cells(machine, 1)) == {0}                 # no cell shows bank 1
    print(f'OK no art file, {"Color" if colour else "original Game Boy"}: falls back to the name')

# an original Game Boy takes the file's greys, and leaves the tiles and lettering alone
machine = Machine(NAME, ART, False)
screen = draw(machine)
assert not screen[7].strip(), screen[7]                  # no name where the picture goes
assert not any(machine.vram[1])
assert machine.vram[0][0x1000:0x1800] == ART[512:2560], 'greys'
assert not any(machine.vram[0][0x800:0x1000]), 'the lettering was written over'
assert (machine.mem[0xd43c], machine.mem[0xd500]) == (0x5a, 0x53), 'picture not waiting'
print('OK original Game Boy: greys loaded, picture waiting for the wait routine')
