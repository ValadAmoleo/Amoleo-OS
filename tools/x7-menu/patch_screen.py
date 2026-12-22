"""Build the patched X7 menu: out/GBCOS.BIN (stock v1.06) -> out/GBCOS-screen.BIN.

Run from a folder outside the repo. screen.asm goes in two places in the file
browser overlay: over the stock row-drawing loop, and in the blank space after it."""
import hashlib
import re
from pathlib import Path

from asm import assemble

STOCK = 'c61824768584b01f7fabe290eccc5dd9e10d78c49cc948a9addba1fb86204635'
CHUNK = 0x8000                          # browser overlay, runs at A000
LOOP, LOOP_END = 0xa6f8, 0xa871         # the stock row loop we replace
SPARE, SPARE_END = 0xb95d, 0xbc00       # blank in the file; variables start at BC00
KEYWAIT = 0xa0a0                        # `call $b81d` that waits for a button
ATTRS = 110
PENDING = 0xbc9a                        # a shelf change in progress
ENTER = 0xabbd                          # where A on a folder enters it
SELECT = 0xa2e2


def off(address):
    return CHUNK + address - 0xa000


def build(stock: bytes):
    assert hashlib.sha256(stock).hexdigest() == STOCK, 'not the stock v1.06 menu'
    source = (Path(__file__).parent / 'screen.asm').read_text(encoding='utf-8')
    parts = re.split(r'^piece\d:$', source, flags=re.M)
    # where each piece goes and where that space ends: the row loop, the blank space, and
    # the two page up/down routines that shelves replace, and blank space after the variables
    places = [(LOOP, LOOP_END), (SPARE, SPARE_END), (0xa1a6, 0xa20b), (0xa212, 0xa297), (0xbcc0, 0xbd00)]
    symbols = {name: LOOP for name in re.findall(r'^(\w+):', source, flags=re.M)}
    # The pieces call into each other, so assemble until the addresses settle.
    for _ in range(4):
        code = []
        for part, (origin, limit) in zip(parts, places):
            blob, labels = assemble(part, origin, symbols)
            symbols.update(labels)
            code.append((origin, blob, limit))

    d = bytearray(stock)
    assert set(d[off(SPARE):off(SPARE_END)]) == {0xff}, 'spare area is not blank'
    assert d[off(0xa1a3):off(0xa1a6)] == bytes.fromhex('ca0ba2')       # around page down
    assert d[off(0xa20f):off(0xa212)] == bytes.fromhex('ca97a2')       # around page up
    for n, (origin, blob, limit) in enumerate(code, 1):
        # attrs is the last thing in the art code: its 110 bytes must stay free after it
        need = len(blob) + (ATTRS if n == 2 else 0)
        print(f'piece {n}: {need} of {limit - origin} bytes at {origin:04x}')
        assert origin + need <= limit
        d[off(origin):off(origin) + len(blob)] = blob
    d[off(PENDING)] = 0
    assert d[off(ENTER):off(ENTER) + 3] == bytes.fromhex('cd5ab7')     # call enter folder
    d[off(ENTER):off(ENTER) + 3] = bytes([0xcd]) + symbols['enter_a'].to_bytes(2, 'little')
    assert d[off(SELECT):off(SELECT) + 3] == bytes.fromhex('211200')    # Select: main menu
    d[off(SELECT):off(SELECT) + 3] = bytes([0xc3]) + symbols['select'].to_bytes(2, 'little')

    assert d[off(KEYWAIT):off(KEYWAIT) + 3] == bytes.fromhex('cd1db8')
    d[off(KEYWAIT):off(KEYWAIT) + 3] = bytes([0xcd]) + symbols['keyhook'].to_bytes(2, 'little')

    # Left/Right step one game, Up/Down jump a page (they swap bit tests)
    for address, old, new in ((0xa0da, 'cb76', 'cb6e'), (0xa13d, 'cb7e', 'cb66'),
                              (0xa1a1, 'cb66', 'cb7e'), (0xa20d, 'cb6e', 'cb76')):
        assert d[off(address):off(address) + 2].hex() == old
        d[off(address):off(address) + 2] = bytes.fromhex(new)

    head = d.find(b'Page: \0', CHUNK)
    assert head == off(0xa894)
    d[head:head + 6] = b'slot. '
    return bytes(d), symbols


if __name__ == '__main__':
    patched, _ = build(Path('out/GBCOS.BIN').read_bytes())
    Path('out/GBCOS-screen.BIN').write_bytes(patched)
