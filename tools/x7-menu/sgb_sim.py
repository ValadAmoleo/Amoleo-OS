"""What a Super Game Boy adds to emulate.py's Console: commands through the button port, colours by
place, and the border, read from the picture. `tv` is what the television shows. Written from Pan Docs;
it can't say how long a real one takes over anything."""


def rgb(c):
    return tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))


class Snes:
    """The few 65816 instructions sgb_screen.RESTART has, to see what they do. `sound`: whether the sound chip goes
    back to its start when asked. One pass of `run` ends in 'reset' or 'back'."""

    def __init__(self, memory, sound=True):
        self.mem, self.sound, self.wrote, self.cycles = dict(memory), sound, [], 0
        self.a, self.x, self.p, self.b, self.pbr, self.emulation = 0x1234, 0x5678, 0x04, 0x7e, 0, False
        self.stack = [0x12, 0x34]                   # where its own system is to go on

    def read(self, at):
        if at == 0x4212:
            return 0x80 if self.cycles % 357368 >= 306900 else 0       # 21.477 MHz, NTSC: lines 225 to 261
        if at == 0x2141:
            return 0xbb if self.sound and (0x2140, 0xfe) in self.wrote else 0
        return self.mem[at]

    def run(self, at, limit=3_000_000):
        flag = lambda n, v: self.__setattr__('p', self.p & ~n | (n if v else 0))

        def sign(v):
            flag(0x80, v & 0x80)
            flag(2, not v)
        for _ in range(limit):
            op, one = self.mem[at], self.mem.get(at + 1)
            two = one | self.mem.get(at + 2, 0) << 8 if one is not None else None
            jump = at + 2 + (one ^ 128) - 128 if one is not None else None
            self.cycles += 24
            narrow = self.p & 0x30 == 0x30
            absolute = op in (0x8d, 0x2c, 0xad, 0x9c)
            assert narrow or op in (0x08, 0xe2, 0x28, 0x60, 0xab), f'{op:02x} with wide registers'
            assert not absolute or self.b == 0, f'{op:02x} in bank {self.b:02x}'
            size = 3 if absolute else 1 if op in (0x08, 0x8b, 0x4b, 0xab, 0xca, 0x38, 0xfb, 0x28, 0x60) else 2
            to = at + size
            if op == 0x08: self.stack.append(self.p)
            elif op == 0x28: self.p = self.stack.pop()
            elif op == 0x8b: self.stack.append(self.b)
            elif op == 0x4b: self.stack.append(self.pbr)
            elif op == 0xab: self.b = self.stack.pop()
            elif op == 0xe2: self.p |= one
            elif op == 0xa9: self.a = one; sign(one)
            elif op == 0xa2: self.x = one; sign(one)
            elif op == 0xca: self.x = self.x - 1 & 255; sign(self.x)
            elif op == 0x8d: self.wrote.append((two, self.a & 255))
            elif op == 0x9c: self.wrote.append((two, 0))
            elif op == 0xad: self.a = self.read(two); sign(self.a)
            elif op == 0x2c: flag(0x80, self.read(two) & 0x80)
            elif op == 0xc9: sign(self.a - one & 255)
            elif op == 0x30: to = jump if self.p & 0x80 else to
            elif op == 0x10: to = to if self.p & 0x80 else jump
            elif op == 0xd0: to = to if self.p & 2 else jump
            elif op == 0x38: self.p |= 1
            elif op == 0xfb: self.emulation = bool(self.p & 1)
            elif op == 0x6c:
                assert two == 0xfffc and self.emulation and self.pbr == 0
                return 'reset'
            elif op == 0x60:
                assert self.stack == [0x12, 0x34] and self.p == 0x04 and self.b == 0x7e, 'its system does not get back what it had'
                return 'back'
            else: raise AssertionError(f'{op:02x} is not known here')
            at = to
        raise AssertionError('it does not end')


class Sgb:                                  # goes before a Console
    READ_AFTER = 5                          # frames from a command to the end of its reading the picture

    def __init__(self, *args, **more):
        super().__init__(*args, **more)
        self.bits, self.packets, self.wanted, self.commands, self.wrong = None, [], 0, [], []
        self.port, self.stamp, self.sending = 0x30, -9, False
        self.greys = [[0x7fff, 0x56b5, 0x294a, 0] for _ in range(4)]
        self.places = [0] * 360
        self.held = self.pending = self.map = None
        self.tiles, self.border = bytearray(8192), bytes(96)
        self.snes, self.jumped = {}, None       # what DATA_SND wrote; (address, frame) of a JUMP

    def write(self, a, v):
        if a == 0xff00:
            v &= 0x30
            if v == 0:
                self.bits, self.sending = [], True
            elif v != 0x30 and self.bits is not None:
                self.bits.append(int(v == 0x10))
                if len(self.bits) == 129:
                    if self.bits.pop():
                        self.wrong.append('a packet does not end in 0')
                    self.packet(bytes(sum(self.bits[i * 8 + n] << n for n in range(8)) for i in range(16)))
                    self.bits = None
            if self.sending:                # not a look at the pad: it has no part of what is scripted
                self.sending = self.bits is not None or v != 0x30
                pad, self.pad = self.pad, []
                super().write(a, v)
                self.pad = pad
                return
        super().write(a, v)

    def packet(self, data):
        if self.frames - self.stamp < 4:
            self.wrong.append(f'packet {data[0]:02x} only {self.frames - self.stamp} frames after the last')
        self.stamp = self.frames
        if not self.wanted:
            self.packets, self.wanted = [], data[0] & 7
        self.packets.append(data)
        self.wanted -= 1
        if self.wanted:
            return
        d = b''.join(self.packets)
        command = d[0] >> 3
        self.commands.append(command)
        if command < 4:
            for p in self.greys:
                p[0] = d[1] | d[2] << 8
            for i in range(6):
                self.greys[((0, 1), (2, 3), (0, 3), (1, 2))[command][i // 3]][1 + i % 3] = d[3 + i * 2] | d[4 + i * 2] << 8
        elif command == 4:
            for n in range(d[1]):
                what, pals, left, top, right, bottom = d[2 + n * 6:8 + n * 6]
                for y in range(18):
                    for x in range(20):
                        inside = left < x < right and top < y < bottom
                        edge = not inside and left <= x <= right and top <= y <= bottom
                        shift = 0 if inside else 2 if edge else 4
                        if what >> shift // 2 & 1:
                            self.places[y * 20 + x] = pals >> shift & 3
                        elif edge and what in (1, 4):
                            self.places[y * 20 + x] = pals >> (0 if what == 1 else 4) & 3
        elif command == 7:
            x, y, count, down = d[1], d[2], d[3] | d[4] << 8, d[5]
            if len(d) < 6 + (count + 3) // 4 or down > 1:
                self.wrong.append(f'{count} squares in {len(d)} bytes')
            for n in range(count):
                self.places[y * 20 + x] = d[6 + n // 4] >> (6 - n % 4 * 2) & 3
                x, y = (x, y + 1) if down else (x + 1, y)
                if down and y == 18:
                    x, y = x + 1, 0
                elif not down and x == 20:
                    x, y = 0, y + 1
        elif command in (0x13, 0x14):
            if self.pending:
                self.wrong.append('a transfer during another')
            self.pending = command, d[1], self.frames
        elif command == 0x0f:
            at, count = d[1] | d[2] << 8 | d[3] << 16, d[4]
            if not 1 <= count <= 11 or not 0x1720 <= at <= at + count <= 0x2000:
                self.wrong.append(f'{count} bytes to {at:06x}')
            self.snes.update({at + n: d[5 + n] for n in range(count)})
        elif command == 0x12:
            self.jumped = d[1] | d[2] << 8 | d[3] << 16, self.frames
        elif command == 0x17:
            self.held = self.live() if d[1] else None
        else:
            self.wrong.append(f'command {command:02x}')

    def step(self, pc):
        lit = self.mem[0xff40]
        pc = super().step(pc)
        if self.pending and lit & 0x80 and not self.mem[0xff40] & 0x80:
            self.wrong.append('the screen went off during a transfer')
        return pc

    def frame_done(self):
        super().frame_done()
        if self.pending and self.frames == self.pending[2] + self.READ_AFTER:
            command, which, _ = self.pending
            self.pending = None
            for line in self.last:
                lcdc, scy, scx, bgp = line[:4]
                if (lcdc & 0x9b, scy, scx, bgp) != (0x91, 0, 0, 0xe4):
                    self.wrong.append(f'a transfer with {lcdc:02x} {scy} {scx} {bgp:02x}')
                    break
            ram = self.vram[0]
            data = b''.join(bytes(ram[ram[0x1800 + n // 20 * 32 + n % 20] * 16:][:16]) for n in range(256))
            if command == 0x13:
                self.tiles[4096 * (which & 1):4096 * (which & 1) + 4096] = data
            else:
                self.map, self.border = data[:0x700], data[0x800:0x860]

    def live(self):
        from PIL import Image
        grey, out = self.picture().load(), Image.new('RGB', (160, 144))
        put = out.load()
        for y in range(144):
            for x in range(160):
                put[x, y] = rgb(self.greys[self.places[y // 8 * 20 + x // 8]][3 - grey[x, y][0] // 85])
        return out

    def tv(self):
        from PIL import Image
        out = Image.new('RGB', (256, 224))
        out.paste(self.held or self.live(), (48, 40))
        put = out.load()
        for y in range(224 if self.map else 0):
            for x in range(256):
                at = (y // 8 * 32 + x // 8) * 2
                cell = self.map[at] | self.map[at + 1] << 8
                row, column = y % 8 ^ (7 if cell & 0x8000 else 0), x % 8 ^ (7 if cell & 0x4000 else 0)
                tile = (cell & 255) * 32 + row * 2
                v = sum((self.tiles[tile + o] >> 7 - column & 1) << n for n, o in enumerate((0, 1, 16, 17)))
                if v:
                    at = ((cell >> 10 & 7) - 4) * 32 + v * 2
                    put[x, y] = rgb(self.border[at] | self.border[at + 1] << 8)
        return out
