"""The shelf as a Super Game Boy has it, with the console in the border: what changes in screen.asm's code.

sgb.asm makes these changes to the running menu at power on, in cartridge memory, where the OS keeps flags of
its own. So they take no room from the other consoles, and the two routines here are where code that only a
Color runs was. From the top of the screen, by line:

    0 name and time, 16 the shelf, 28 icons, 41 the cartridge (to 128), 133 the title

The text buffer (c145) keeps the order it has everywhere, and only its way to the screen differs (`ROWS`), while
FFFE is 1."""
import re

from asm import assemble

# which row of the text each row of the screen shows. Every row is somewhere: a message can use any
ROWS = (17, 15, 0, 16, *range(1, 13), 13, 14)
CART = 41                               # the first line of the picture, which is rows 1 to 11 of its map
ICONS = 28
TITLE = 133

FLUSH = """
sgb_flush:                  ; in place of the OS's: the text buffer to the screen
    ld a,[$c135]
    or a                    ; 0 in the menu over a game, whose memory it is
    jr z,flush_plain
    ldh a,[$fe]
    dec a
    jr z,flush_rows
flush_plain:
    ld bc,$9800             ; the instruction the jump replaced
    jp $09cf
flush_rows:
    ld hl,$9800
    ld bc,sgb_rows
flush_row:
    ld a,[bc]
    ld e,a
    inc bc
    ld a,[bc]
    ld d,a
    inc bc
    push bc
    ld b,20
flush_cell:
    ldh a,[$41]
    and 2
    jr nz,flush_cell
    ld a,[de]
    ld [hl+],a
    inc de
    dec b
    jr nz,flush_cell
    pop bc
    ld a,l
    add 12
    ld l,a
    jr nc,flush_page
    inc h
flush_page:
    cp $40                  ; 9a40 is past row 17
    jr nz,flush_row
    bit 1,h
    jr z,flush_row
    ret
sgb_rows:
    dw """ + ','.join(f'$c145+{row * 20}' for row in ROWS) + '\n'

RISEN = """
sgb_risen:                  ; the settled shelf at once, or there would be a frame with no picture
    call vblank_line
    jp stops_on
"""

SHELF = """
sgb_shelf:                  ; in place of drawing a console on the screen
    ld a,1
    ldh [$fe],a
    ret
sgb_clear:                  ; in front of the OS's empty screen: what goes on it is in the usual order
    xor a
    ldh [$fe],a
    ld hl,$c2af             ; the instruction the jump replaced
    jp $217d
"""

BAND = f"""
sgb_band:                   ; one frame with the picture d lines down, going behind the border; keeps d
    call blank_now
    ldh a,[$ee]
    ldh [$47],a
    ld e,{CART - 1}
    call line_e
    ldh a,[$40]
    xor $18                 ; the picture's own map and tiles
    ldh [$40],a
    ld a,$1b
    ldh [$47],a
    ld a,[$d3dc]
    ldh [$43],a
    ld a,{104 - CART}              ; the map's rows below the picture are blank
    ldh [$42],a
    ld a,{CART - 1}
    add d
    ld e,a
    call line_e
    ld a,{256 + 8 - CART}
    sub d
    ldh [$42],a
    call vblank_line
    xor a
    ldh [$42],a
    ldh [$43],a
    ldh a,[$40]
    xor $18
    ldh [$40],a
    ldh a,[$ee]
    ldh [$47],a
    ret
"""

# SCX, SCY, what to flip in LCDC, BGP, the next line and the next of these: the icons, the picture, the title,
# the blank row 16 below it, one not used and the top. Row 18 of the map is not blank: the OS's files use it
STOPS = f"""
    db 0,{96 - ICONS},$08,$1b,{CART - 1},$c6
    db 0,{256 + 8 - CART},$10,$1b,{CART + 87},$cc
    db 0,{136 - TITLE},0,0,{TITLE + 7},$d2
    db 0,{256 + 128 - TITLE - 8},0,0,144,$eb
    db 0,0,0,0,0,0
    db 0,0,0,0,{CART + 87},$cc
"""

# (routine, bytes into it, what is there, what goes there); the first four are given the room up to a label
CHANGES = (
    ('store_first', 0, None, FLUSH), ('slide_rows', 0, None, BAND + RISEN), ('pocket_map', 0, None, SHELF),
    ('stops', 0, None, STOPS),
    ('band', 0, 'call grey_system', 'jp sgb_band'),
    ('footer', 5, 'call console', 'call sgb_shelf'),
    # stops_on, for a picture: the title's stop puts both the map and the tiles back
    ('stops_on', 'ld [hl],8\n ld l,$ef\n ld [hl],7', None, f'ld [hl],$18\n ld l,$ef\n ld [hl],{ICONS - 1}'),
    ('insert', 'cp 96', None, f'cp {144 - CART + 5}'),
    ('rise', 'call vblank_line', None, 'call sgb_risen'),
    ('rise', 'ld d,90', None, f'ld d,{144 - CART - 1}'),
    ('split_line', 'cp 104', None, f'cp {CART + 88}'),
    ('title_shown', 'ld [$99b4],a', None, 'ld [$9a14],a'),
    ('scroll_row', 'ld de,$99c0', None, 'ld de,$9a20'),
    ('title_off', 'ld hl,$99c0', None, 'ld hl,$9a20'),
    ('title_cell', 'cp $d5', None, 'cp $35'),
    ('plain_centre', 'ld hl,$9825', None, 'ld hl,$9885'),
)
ROOM = {'store_first': 100, 'pocket_map': 19, 'slide_rows': 'blank_now', 'stops': 'stops_off'}
# and in the OS's own code: (where, what is there, what goes there)
STOCK = (0x09cc, 'ld bc,$9800', 'jp sgb_flush'), (0x217a, 'ld hl,$c2af', 'jp sgb_clear')


def changes(patched, symbols, at_of):
    """[(part, address, bytes)] to write. at_of(label) = (the part of the file it is in, where in the file)."""
    known = dict(symbols)
    for name, text in (('store_first', FLUSH), ('slide_rows', BAND + RISEN), ('pocket_map', SHELF)):
        found = assemble(text, symbols[name], {'sgb_rows': 0, **known})[1]
        known.update({own: found[own] for own in re.findall(r'^(\w+):', text, flags=re.M)})
    out = []
    for label, into, old, new in CHANGES:
        part, at = at_of(label)
        if isinstance(into, str):               # it is somewhere in the routine, once
            was = assemble(into, 0, known)[0]
            found = patched.find(was, at, at + 100)
            assert found >= 0, f'{label}: {into} is not there'
            into = found - at
        code = assemble(new, symbols[label] + into, known)[0]
        if label in ROOM and into == 0 and old is None:
            room = ROOM[label] if isinstance(ROOM[label], int) else symbols[ROOM[label]] - symbols[label]
            assert len(code) <= room, f'{label}: {len(code)} bytes in {room}'
        else:
            was = assemble(old, 0, known)[0] if old else was
            assert len(code) == len(was) and patched[at + into:at + into + len(was)] == was, f'{label}: not what was expected'
        out.append((part, symbols[label] + into, code))
    part, at = at_of('places')                  # the ring: the screen's half of each, three rows down
    ring = bytearray(patched[at:at + 32])
    for n in range(0, 32, 4):
        ring[n:n + 2] = (int.from_bytes(ring[n:n + 2], 'little') + 96).to_bytes(2, 'little')
    out.append((part, symbols['places'], bytes(ring)))
    for at, old, new in STOCK:
        assert patched[at:at + 3] == assemble(old, at)[0], f'{at:04x} is not as it was'
        out.append((4, at, assemble(new, at, known)[0]))
    return out
