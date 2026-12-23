"""Build the patched X7 menu: out/GBCOS.BIN (stock v1.06) -> out/GBCOS-screen.BIN.

Run from a folder outside the repo. screen.asm goes in two places in the file
browser overlay: over the stock row-drawing loop, and in the blank space after it."""
import hashlib
import re
from pathlib import Path

from asm import assemble

STOCK = 'c61824768584b01f7fabe290eccc5dd9e10d78c49cc948a9addba1fb86204635'
CHUNK = 0x8000                          # browser overlay, runs at A000
BANK8, BANK8_END = 0xa768, 0xbc00       # blank in part 8 of the file, which also runs at A000
BANK8_AT = 8 * 0x2000 + BANK8 - 0xa000
BANK5, BANK5_END = 0xbb95, 0xbc00       # blank in part 5, where the Start menu runs
BANK5_AT = 5 * 0x2000 + BANK5 - 0xa000
LOOP, LOOP_END = 0xa6f8, 0xa871         # the stock row loop we replace
SPARE, SPARE_END = 0xb95d, 0xbc00       # blank in the file; variables start at BC00
KEYWAIT = 0xa0a0                        # `call $b81d` that waits for a button
ATTRS = 110
PENDING = 0xbc9a                        # a shelf change in progress
ENTER = 0xabbd                          # where A on a folder enters it
SELECT = 0xa2e2
START = 0xa2ca                          # what Start runs
PICK = 0xaed5                           # the launch menu's `call $b81d` to pick a line
BACK = 0xa2b7                           # B: `call $b7ae`, up one folder
ROM, ROM_END = 0x73e1, 0x7d00           # blank in the OS's own ROM, mapped at all times
LAUNCH = 0xabc7                         # A on a file: `ld hl,$bc03`, then the launch menu


def off(address):
    return address if address < 0x8000 else CHUNK + address - 0xa000


def build(stock: bytes):
    assert hashlib.sha256(stock).hexdigest() == STOCK, 'not the stock v1.06 menu'
    source = (Path(__file__).parent / 'screen.asm').read_text(encoding='utf-8')
    parts = re.split(r'^piece\d+:$', source, flags=re.M)
    # where each piece goes and where that space ends: the row loop, the blank space, and
    # the two page up/down routines that shelves replace, and blank space after the variables
    places = [(LOOP, LOOP_END), (SPARE, SPARE_END), (0xa1a6, 0xa20b), (0xa212, 0xa297), (0xbcc0, 0xbd00), (ROM, ROM_END), (0x0150, 0x01f0), (0x0067, 0x0100), (0x0043, 0x0066), (0xa0e2, 0xa13b), (0xa145, 0xa191), (0xa56a, 0xa613), (BANK8, BANK8_END)]
    symbols = {name: LOOP for name in re.findall(r'^(\w+):', source, flags=re.M)}
    # The pieces call into each other, so assemble until the addresses settle.
    for _ in range(4):
        code = []
        for part, (origin, limit) in zip(parts, places):
            blob, labels = assemble(part, origin, symbols)
            symbols.update(labels)
            code.append((origin, blob, limit))

    # part 8 takes part 4's place, so its code can only call ROM and itself
    for target in re.findall(r'^\s+(?:call|jp|jr)\s+(?:n?[zc],)?([a-z_]\w*)', parts[12], flags=re.M):
        assert not 0x8000 <= symbols.get(target, 0) < BANK8, f'part 8 code calls {target}, which is not mapped'
    d = bytearray(stock)
    assert set(d[off(SPARE):off(SPARE_END)]) == {0xff}, 'spare area is not blank'
    assert d[off(0xa1a3):off(0xa1a6)] == bytes.fromhex('ca0ba2')       # around page down
    assert d[off(0xa20f):off(0xa212)] == bytes.fromhex('ca97a2')       # around page up
    for n, (origin, blob, limit) in enumerate(code, 1):
        # attrs is the last thing in the art code: its 110 bytes must stay free after it
        need = len(blob) + (ATTRS if n == 2 else 0)
        print(f'piece {n}: {need} of {limit - origin} bytes at {origin:04x}')
        assert origin + need <= limit
        at = {BANK8: BANK8_AT, BANK5: BANK5_AT}[origin] if origin in (BANK8, BANK5) else off(origin)
        d[at:at + len(blob)] = blob
    for a, b in ((ROM, ROM_END), (0x0067, 0x0100), (0x0150, 0x01f0), (0x0043, 0x0066)):
        assert set(stock[a:b]) == {0xff}, 'the ROM space is not blank'
    assert set(stock[BANK8_AT:BANK8_AT + BANK8_END - BANK8]) == {0xff}, 'part 8 is not blank there'
    # the Start menu: our line after the list is built, and its action
    assert set(stock[BANK5_AT:BANK5_AT + BANK5_END - BANK5]) == {0xff}, 'part 5 is not blank there'
    # the wait for a button gets the colours rewritten in its pause
    assert d[0x1fd8:0x1fdb] == bytes.fromhex('cdc109')
    d[0x1fd8:0x1fdb] = bytes([0xcd]) + symbols['frame'].to_bytes(2, 'little')
    d[off(PENDING)] = 5                     # just switched on
    d[off(PENDING) + 1] = 0                 # no system change under way
    d[0x9cb4] = 0                           # bcb4: no neighbours on screen
    # the spinner: turned by every sector read, and the start screen before the card mounts
    assert d[0x28e1:0x28e5] == bytes.fromhex('e8fc0600')       # add sp,-4; ld b,0
    d[0x28e1:0x28e5] = bytes([0xc3]) + symbols['on_read'].to_bytes(2, 'little') + bytes(1)
    assert d[0x0d85:0x0d88] == bytes.fromhex('cdfa2e')         # call mount
    d[0x0d85:0x0d88] = bytes([0xcd]) + symbols['power_on'].to_bytes(2, 'little')
    assert d[off(LAUNCH):off(LAUNCH) + 3] == bytes.fromhex('2103bc')
    d[off(LAUNCH):off(LAUNCH) + 3] = bytes([0xcd]) + symbols['stash'].to_bytes(2, 'little')
    assert d[off(ENTER):off(ENTER) + 3] == bytes.fromhex('cd5ab7')     # call enter folder
    d[off(ENTER):off(ENTER) + 3] = bytes([0xcd]) + symbols['enter_a'].to_bytes(2, 'little')
    assert d[off(PICK):off(PICK) + 3] == bytes.fromhex('cd1db8')
    d[off(PICK):off(PICK) + 3] = bytes([0xcd]) + symbols['game_menu'].to_bytes(2, 'little')
    assert d[off(BACK):off(BACK) + 3] == bytes.fromhex('cdaeb7')
    d[off(BACK):off(BACK) + 3] = bytes([0xcd]) + symbols['back_out'].to_bytes(2, 'little')
    assert d[off(SELECT):off(SELECT) + 3] == bytes.fromhex('211200')    # Select: main menu
    d[off(SELECT):off(SELECT) + 3] = bytes([0xc3]) + symbols['select'].to_bytes(2, 'little')

    assert d[off(KEYWAIT):off(KEYWAIT) + 3] == bytes.fromhex('cd1db8')
    d[off(KEYWAIT):off(KEYWAIT) + 3] = bytes([0xcd]) + symbols['keys'].to_bytes(2, 'little')

    # Left/Right step one game, Up/Down jump a page (they swap bit tests)
    for address, old, new in ((0xa0da, 'cb76', 'cb6e'), (0xa13d, 'cb7e', 'cb66'),
                              (0xa1a1, 'cb66', 'cb7e'), (0xa20d, 'cb6e', 'cb76')):
        assert d[off(address):off(address) + 2].hex() == old
        d[off(address):off(address) + 2] = bytes.fromhex(new)

    # sort each folder by name once it has been counted
    assert d[off(0xa43d):off(0xa43d) + 3] == bytes.fromhex('cd1db8')
    d[off(0xa43d):off(0xa43d) + 3] = bytes([0xcd]) + symbols['count_sort'].to_bytes(2, 'little')

    # Left/Right go along the whole list, not round one page of it
    for address, name in ((0xa0df, 'step_left'), (0xa142, 'step_right')):
        assert d[off(address)] == 0xf8 and d[off(address) + 1] == 0x05      # ld hl,sp+5
        d[off(address):off(address) + 3] = bytes([0xc3]) + symbols[name].to_bytes(2, 'little')

    # Start opens the main menu, in place of running the last game (still in Recently Played)
    assert d[off(START):off(START) + 2].hex() == '0303'
    d[off(START):off(START) + 6] = bytes.fromhex('211200c3e5a2')

    for old, new in ((b'SELECT-main menu', b'SELECT-versions'), (b'START-run last game', b'START-main menu')):
        at = d.find(old + b'\0')
        assert at >= 0 and d.find(old, at + 1) < 0
        d[at:at + len(old)] = new.ljust(len(old), b'\0')

    head = d.find(b'Page: \0', CHUNK)
    assert head == off(0xa894)
    d[head:head + 9] = b'AmoleoOS\0'       # runs into the "0" and " of " that follow it
    assert d[off(0xa567):off(0xa56a)] == bytes.fromhex('2103bc')
    d[off(0xa567):off(0xa56a)] = bytes([0xc3, 0x13, 0xa6])      # and print no page numbers
    return bytes(d), symbols


if __name__ == '__main__':
    patched, _ = build(Path('out/GBCOS.BIN').read_bytes())
    Path('out/GBCOS-screen.BIN').write_bytes(patched)
