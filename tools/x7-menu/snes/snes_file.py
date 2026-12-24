"""The SNES version's file for the card, and a cartridge of it for emulators.

usage: snes_file.py <test cartridge.gb> <picture.ART>...       two shelves of them, after x7_snes.py's encode"""
import re
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).parent
sys.path += [str(HERE), str(HERE.parent), str(HERE.parent.parent)]
import x7_snes                      # noqa: E402
from asm import assemble            # noqa: E402
from asm816 import assemble as assemble_snes    # noqa: E402

RAM = {'link_now': 0xd800, 'head': 0xd810, 'head_words': 0xd818, 'shelf_games': 0xd8a0, 'shelf_picked': 0xd8a1, 'shelf_first': 0xd8a2, 'shelf_start': 0xd8a3}


def program():
    code, labels = assemble_snes((HERE / 'shelf.asm').read_text(), 0x7eb000)
    assert len(code) <= 4096, f'the SNES program is {len(code)} of 4096 bytes'
    return code.ljust(4096, b'\0'), labels


def letters():
    """The GBA menus' letters, 6 by 12, for ASCII 32 to 127."""
    text = (HERE.parents[2] / 'common/slot_menu_font.inc').read_text()
    glyphs = bytes(int(n, 16) for n in re.findall(r'0x[0-9a-f]{2}', text))[:95 * 12]
    assert not any(b & 0x80 for b in glyphs)
    return x7_snes.balanced((b'AO'.ljust(128, b'\0') + glyphs).ljust(x7_snes.SIZE, b'\0'))


@cache
def file():
    """(the card's file: the program, the letters and the two consoles; the program's labels)"""
    from PIL import Image
    code, labels = program()
    consoles = [x7_snes.pack(Image.open(HERE.parent / 'consoles' / f'{name}-snes.png'), 26, 6)[0] for name in ('sgb', 'sgb2')]
    return code + letters() + b''.join(consoles), labels


def cartridge(shelves):
    """shelves: two lists of (name, picture)."""
    whole, labels = file()
    whole += b''.join(picture for shelf in shelves for _, picture in shelf)
    names = 'game_names:\n' + ''.join(f'    db "{name}",0\n' for shelf in shelves for name, _ in shelf)
    source = '\n'.join(((HERE / 'test_cart.asm').read_text(), (HERE / 'link.asm').read_text(), names))
    code, symbols = assemble(source, 0x150, {**RAM, 'snes_nmi': labels['nmi'] & 0xffff, 'GAMES_ONE': len(shelves[0]), 'GAMES_TWO': len(shelves[1])})
    rom = bytearray(0x4000)
    rom[0x100:0x104] = b'\0\xc3\x50\x01'
    rom[0x134:0x144] = b'SNES SHELF'.ljust(16, b'\0')
    rom[0x146:0x14c] = bytes([3, 0x19, 2, 0, 1, 0x33])      # an SGB's, MBC5, 128 KB
    rom[0x150:0x150 + len(code)] = code
    assert len(whole) <= 7 * 0x4000
    rom += whole.ljust(7 * 0x4000, b'\0')
    return rom, symbols, labels
