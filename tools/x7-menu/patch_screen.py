"""Build the patched X7 menu: out/GBCOS.BIN (stock v1.06) -> out/GBCOS-screen.BIN.

Run from a folder outside the repo. screen.asm goes in two places in the file
browser overlay: over the stock row-drawing loop, and in the blank space after it."""
import hashlib
from pathlib import Path

from asm import assemble

STOCK = 'c61824768584b01f7fabe290eccc5dd9e10d78c49cc948a9addba1fb86204635'
CHUNK = 0x8000                          # browser overlay, runs at A000
LOOP, LOOP_END = 0xa6f8, 0xa871         # the stock row loop we replace
SPARE, SPARE_END = 0xb95d, 0xbc00       # blank in the file; variables start at BC00
KEYWAIT = 0xa0a0                        # `call $b81d` that waits for a button
ATTRS = 110


def off(address):
    return CHUNK + address - 0xa000


def build(stock: bytes):
    assert hashlib.sha256(stock).hexdigest() == STOCK, 'not the stock v1.06 menu'
    source = (Path(__file__).parent / 'screen.asm').read_text(encoding='utf-8')
    first, second = source.split('piece2:')
    # Each piece calls into the other, so assemble until the addresses settle.
    symbols = {name: LOOP for name in ('screen', 'attr', 'os_entry', 'os_fill', 'os_print',
                                       'os_cursor', 'os_attr', 'os_go', 'done',
                                       'guard', 'unguard')}
    symbols['art'] = SPARE
    for _ in range(3):
        one, labels = assemble(first, LOOP, {'art': symbols['art'], 'attrs': symbols.get('attrs', SPARE)})
        two, more = assemble(second, SPARE, {k: labels[k] for k in ('os_go', 'guard', 'unguard')})
        symbols.update(labels)
        symbols.update(more)

    room1, room2 = LOOP_END - LOOP, SPARE_END - SPARE
    print(f'screen: {len(one)} of {room1} bytes; art: {len(two)} + {ATTRS} scratch of {room2}')
    assert len(one) <= room1 and len(two) + ATTRS <= room2

    d = bytearray(stock)
    assert set(d[off(SPARE):off(SPARE_END)]) == {0xff}, 'spare area is not blank'
    d[off(LOOP):off(LOOP) + len(one)] = one
    d[off(SPARE):off(SPARE) + len(two)] = two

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
