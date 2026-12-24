"""The SNES's end of the SNES version's link, for check_screen.py's simulator: what shelf.asm asks for, and checks of what
comes. shelf.asm itself only runs in a SNES emulator (see the README)."""
HELLO, SHELF, GOING, LET_GO = 0x5aa5, 0x7012, 0x7013, 0xffff


class Snes:                                 # goes before sgb_sim's Sgb
    pads, pad_at, loaded, script = None, 0, None, None

    def packet(self, data):
        if data[0] >> 3 == 0x10:
            self.loaded = 'asked'
            self.uploaded = self.frames
            assert data[1:4] == bytes([0, 0xb0, 0x7e]), 'the program is not for 7e:b000'
        elif data[0] >> 3 == 0x12 and self.pads is None:        # after that nobody looks at commands
            assert self.frames > self.uploaded + 5, 'the program is started before it is there'
            self.pads, self.last_low = HELLO, 0x30
        elif self.pads is None:
            super().packet(data)

    def read(self, a):
        if a == 0xff00 and self.pads is not None:
            pad = self.pads >> 8 * self.pad_at & 255    # pad 1 has the low byte
            port = self.mem_port
            return 0xf0 | (0xf - self.pad_at if port == 0x30 else pad & 15 if port == 0x20 else pad >> 4)
        return super().read(a)

    mem_port = 0x30

    def write(self, a, v):
        if a == 0xff00 and self.pads is not None:
            if not self.mem_port & 0x20 and v & 0x20:
                self.pad_at ^= 1
            self.mem_port = v & 0x30
            return
        super().write(a, v)

    def frame_done(self):
        super().frame_done()
        if self.loaded == 'asked' and self.frames == self.uploaded + 4:
            self.loaded = self.rows_sent()[:4096]
        if self.pads is not None and self.script:
            try:
                next(self.script)
            except StopIteration:
                raise Finished from None

    def rows_sent(self):
        """The first 17 rows of the picture as it was last drawn, or None if the screen was off."""
        out = bytearray()
        for row in range(17):
            line = self.last[row * 8] if self.last else None
            if line is None or line[:4] not in ((0x91, 0, 0, 0xe4), (0x81, 0, 0, 0xe4)):
                return None
            for x in range(20):
                tile = self.vram[0][0x1800 + row * 32 + x]
                at = tile * 16 if line[0] & 0x10 or tile > 127 else 0x1000 + tile * 16
                out += self.vram[0][at:at + 16]
        return bytes(out)

    def expect(self, wanted, pads=None, frames=600):
        """For `script`, a generator that is taken on once a frame: until the block `wanted` is there."""
        if pads is not None:
            self.pads = pads
        for _ in range(frames):
            yield
            found = self.rows_sent()
            if found and found[:4] == b'AO' + wanted.to_bytes(2, 'little') and not sum(found[::2]) + 256 * sum(found[1::2]) & 0xffff:
                return found            # until it adds up, it is one still being made
        raise AssertionError(f'{wanted:04x} did not come but {(self.rows_sent() or b"")[:4].hex()}, with a sum of {sum(found[::2]) + 256 * sum(found[1::2]) & 0xffff if found else 0:04x}, at {self.at:04x} of part {self.mem[0xbd08]}')

    def ask(self, wanted, frames=600):
        return self.expect(wanted, wanted, frames)

    def turn(self, wanted, then=SHELF):
        """Ask for something the menu does, let go, and wait for what it says then."""
        yield from self.ask(wanted)
        return (yield from self.expect(then, LET_GO))


class Finished(Exception):
    pass


def words(block):
    return block[5120:5184].split(b'\0')[0].decode()
