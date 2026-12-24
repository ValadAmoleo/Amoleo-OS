"""The shelf as a Super Game Boy has it, with the console in the border: what changes in screen.asm's code.

sgb_shelf.asm makes these changes to the running menu at power on, in cartridge memory, where the OS keeps flags of
its own. So they take no room from the other consoles, and the routines here are where code that only a
Color runs was. From the top of the screen, by line:

    0 name and time, 16 the shelf, 28 icons, 40 the cartridge (to 127), 133 the title

The text buffer (c145) keeps the order it has everywhere, and only its way to the screen differs (`ROWS`), while
FFFE is 1.

The colours come with the picture, from CARTS/SGB (x7_sgb.py), as six commands ready to be sent. An SGB needs four
frames for each, so they go out while the menu waits for a button, the squares' last: nothing shows until those are
in. All is grey again before anything moves, but for a game that starts: it goes into the console in its shell's
colours. The squares are the screen's own, so the cartridge has to start on a line that is a multiple of 8."""
import re

from asm import assemble

# which row of the text each row of the screen shows. Every row is somewhere: a message can use any
ROWS = (17, 15, 0, 16, *range(1, 13), 13, 14)
CART = 40                               # the first line of the picture, which is rows 1 to 11 of its map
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

# ---- the colours. The first is in part 4, where `art` has put what the file has for them; the others in part 8
FETCH = """
sgb_fetch:                  ; e = 0 with the game's commands from ce01, once
    ld hl,attrs
    ld c,[hl]
    ld de,$ce00
    ld b,97
    call move
    xor a
    ld [attrs],a
    ld a,c
    sub $53
    ld e,a
    ret
sgb_move:                   ; along the shelf: grey first
    ld e,1
    ld c,2
    call far
    jp flush
sgb_part4:
    dw sgb_fetch
"""

SEND = """
sgb_send:                   ; 16 bytes
    xor a
    ldh [$00],a
    ld a,$30
    ldh [$00],a
    ld b,16
sgb_byte:
    ld e,8
    ld a,[hl+]
    ld d,a
sgb_bit:
    ld a,$20
    rr d
    jr nc,sgb_pulse
    ld a,$10
sgb_pulse:
    ldh [$00],a
    nop
    ld a,$30
    ldh [$00],a
    dec e
    jr nz,sgb_bit
    dec b
    jr nz,sgb_byte
    ld a,$20
    ldh [$00],a
    nop
    ld a,$30
    ldh [$00],a
    ret
"""

COLOUR = """
sgb_call:                   ; e = 1 to go grey, 2 when a game is about to start, 0 when the theme has set BGP
    dec e
    jp z,sgb_grey
    dec e
    jp z,sgb_start
    ldh a,[$47]
    cp $23
    ld hl,sgb_dark
    jr z,sgb_theme
    ld hl,sgb_light
sgb_theme:
    ld de,sgb_text
    ld b,4
    call move
    call sgb_own
    call sgb_rest
    ld hl,sgb_packets
sgb_put:                    ; the command at hl, which moves on
    call sgb_send
    ld a,4
    ld [sgb_wait],a
    ret
sgb_own:                    ; the text's greys into the game's first command
    ld hl,sgb_text
    ld de,sgb_packets+3
    ld b,4
    jp move
sgb_rest:                   ; until another may be sent
    ld a,[sgb_wait]
    or a
    ret z
    dec a
    ld [sgb_wait],a
    call $09c1
    jr sgb_rest
sgb_frame:                  ; once a frame while a button is waited for: after the title, which needs the blank
    call mark
    call blank_tick
    ld hl,sgb_wait
    ld a,[hl]
    or a
    jr z,sgb_ready
    dec [hl]
    ret
sgb_ready:
    ld a,[sgb_on]
    or a
    jp nz,sgb_more
    ld a,[$d43c]
    cp $a5                  ; a picture is up
    ret nz
sgb_load:                   ; z when there are colours to send
    ld a,4
    ld c,0
    call far_to
    ld a,e
    or a
    ret nz
    ld hl,$ce01
    ld de,sgb_packets
    ld b,96
    call move
    call sgb_own
    ld hl,sgb_first
    ld de,sgb_on
    ld b,5
    jp move
"""

SENDING = """
sgb_more:                   ; the next of the six
    ld hl,sgb_left
    ld a,[hl]
    or a
    ret z
    dec [hl]
    ld hl,sgb_next
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    call sgb_put
    ld a,l
    ld [sgb_next],a
    ld a,h
    ld [sgb_next+1],a
    ret
sgb_grey:                   ; all in the text's palette, if it isn't
    ld hl,sgb_plain
sgb_cover:                  ; or as the command at hl has it; nz when it was sent
    push hl
    ld hl,sgb_on
    ld a,[hl]
    ld [hl],0
    or a
    jr z,sgb_not
    ld a,[sgb_left]
    cp 4
    jr nc,sgb_was_grey      ; only palettes have gone out
sgb_finish:                 ; the squares' command has to be sent whole
    ld a,[sgb_left]
    or a
    jr z,sgb_covers
    call sgb_rest
    call sgb_more
    jr sgb_finish
sgb_covers:
    call sgb_rest
    pop hl
    call sgb_put
    or a
    ret
sgb_was_grey:
    xor a
sgb_not:
    pop hl
    ret
sgb_stops:                  ; in front of stops_off
    push bc
    push de
    push hl
    call sgb_grey
    pop hl
    pop de
    pop bc
    ldh a,[$de]
    or a
    jp stops_off+3
sgb_sink:                   ; a game starts: all it passes through is in its shell's colours
    ld hl,sgb_shell
    call sgb_cover
    push af
    call title_off+3        ; now, or it would be seen again once the cartridge is in
    call stops_off
    pop af
    ret z
    ld [sgb_on],a
    ret
sgb_rise:
    call stop_greys
    call sgb_load
    ret nz
    call sgb_rest
    call sgb_more
    call sgb_rest
    call sgb_more
    call sgb_rest
    ld hl,sgb_shell
    jp sgb_put
"""

DATA = f"""
    jp sgb_band
sgb_plain:                  ; every square the text's
    db $21,1,3,0,0,0,19,17,0,0,0,0,0,0,0,0
sgb_shell:                  ; the cartridge's columns, from its place down, the shell's
    db $21,1,3,5,5,{CART // 8},14,17,0,0,0,0,0,0,0,0
sgb_dark:                   ; light and dark grey: neighbours are dim beside the game, and so is a highlight
    dw {10 * 0x421},{5 * 0x421}
sgb_light:
    dw {21 * 0x421},{10 * 0x421}
sgb_text:
    dw {10 * 0x421},{5 * 0x421}
sgb_first:                  ; what the next five are when a game's colours are in: on, 6 to send, 8 frames from now
    db 1,6,8
    dw sgb_packets
sgb_on:
    db 0
sgb_left:
    db 0
sgb_wait:
    db 4
sgb_next:
    dw 0
sgb_packets:
    db 1,$ff,$7f,0,0,0,0,0,0
"""

# What the SNES in it is given to run when a game starts, at 00:1800, which its own system leaves alone. An SGB looks
# at a game's name for its colours, and puts its border up, only when it starts itself: so it is started again, once
# the cartridge has the game in place. A jump there is not the console's reset, which starts the sound chip again too,
# and its system would wait for that for ever. It is asked to; if it does not answer, the SGB carries on as it was.
RESTART_AT = 0x1800
RESTART = bytes.fromhex(''.join(line.split(';')[0] for line in """
08 e2 30            ; php, sep #$30         8 bit registers
8b 4b ab            ; phb, phk, plb         in bank 0
a9 fe 8d 40 21      ; lda #$fe, sta $2140   the sound chip: back to waiting for its program
a2 10               ; ldx #16               frames. The cartridge resets the Game Boy in the first, which takes 23 more
2c 12 42 30 fb      ; bit $4212, bmi        until the picture starts
2c 12 42 10 fb      ; bit $4212, bpl        until it ends
ca d0 f3            ; dex, bne
ad 41 21 c9 bb      ; lda $2141, cmp #$bb   what it says while it waits
d0 13               ; bne                   to the last line
9c 00 42 9c 0c 42   ; stz $4200, stz $420c  no interrupts and no HDMA
9c 00 17            ; stz $1700             one of the marks that tell it this is not the first start
a9 8f 8d 00 21      ; lda #$8f, sta $2100   the picture off
38 fb 6c fc ff      ; sec, xce, jmp ($fffc)
ab 28 60            ; plb, plp, rts
""".splitlines()))
RESTART_PACKETS = (len(RESTART) + 10) // 11
START = """
sgb_start:                  ; in place of the OS's last empty screen before it hands over to the game
    call $217a
    call $09cc
    call sgb_rest
    ld hl,sgb_restart
    ld b,""" + str(RESTART_PACKETS) + """
sgb_start_one:
    push bc
    call sgb_put
    call sgb_rest
    pop bc
    dec b
    jr nz,sgb_start_one
    jp sgb_send             ; and it runs: the OS has 16 frames
sgb_restart:                ; DATA_SND, eleven bytes each, and JUMP
""" + ''.join(f"""    db $79,{RESTART_AT + n & 255},{RESTART_AT + n >> 8},0,11,{','.join(map(str, RESTART[n:n + 11].ljust(11, bytes(1))))}
""" for n in range(0, len(RESTART), 11)) + f"""    db $91,{RESTART_AT & 255},{RESTART_AT >> 8},0,0,0,0,0,0,0,0,0,0,0,0,0
"""

LOOK = """
sgb_paper:
    ldh [$47],a
    ld e,0
    ld c,2
    jp far
sgb_folder:                 ; in place of dir_look, for a folder on the way to the art: X7's greys when there is no SGB
    call dir_look
    ret z
    ld a,[on_way]
    cp 3
    ret nz
    ld de,way+24
    ld a,[de]
    cp $58
    jr z,sgb_no_folder
    ld hl,sgb_x7
    ld b,3
    call move
    pop hl
    jp in_way
sgb_no_folder:
    or a
    ret
sgb_x7:
    db "X7 "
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

# (routine, bytes into it, what is there, what goes there); those in ROOM are given the room up to a label
CHANGES = (
    ('store_first', 0, None, FLUSH), ('paint_blank', 0, None, BAND + RISEN + SEND), ('pocket_map', 0, None, SHELF),
    ('band', 0, None, DATA), ('to_vram', 0, None, FETCH), ('console_cell', 0, None, LOOK),
    ('map_row', 0, None, COLOUR), ('turn_colour', 0, None, SENDING), ('put_attrs', 0, None, START),
    ('stops', 0, None, STOPS),
    ('footer', 5, 'call console', 'call sgb_shelf'),
    # stops_on, for a picture: the title's stop puts both the map and the tiles back
    ('stops_on', 'ld [hl],8\n ld l,$ef\n ld [hl],7', None, f'ld [hl],$18\n ld l,$ef\n ld [hl],{ICONS - 1}'),
    ('insert', 'cp 96', None, f'cp {144 - CART - 1}'),       # `band` can only stop on the screen
    ('rise', 'call vblank_line', None, 'call sgb_risen'),
    ('rise', 'ld d,90', None, f'ld d,{(144 - CART) // 6 * 6}'),
    ('split_line', 'cp 104', None, f'cp {CART + 88}'),
    ('title_shown', 'ld [$99b4],a', None, 'ld [$9a14],a'),
    ('scroll_row', 'ld de,$99c0', None, 'ld de,$9a20'),
    ('title_off', 'ld hl,$99c0', None, 'ld hl,$9a20'),
    ('title_cell', 'cp $d5', None, 'cp $35'),
    ('attrs', 0xbbfe - 0xbb88, 'db $ff,$ff', 'dw sgb_part4'),       # part 4 had no list of routines
    ('bank8', 4, 'dw slide_rows', 'dw sgb_call'), ('dot', 0, 'call is_plain', 'jp sgb_frame'),
    ('stops_off', 0, 'ldh a,[$de]\n or a', 'jp sgb_stops'), ('insert', 'call stops_off', None, 'call sgb_sink'),
    ('rise', 'call stop_greys', None, 'call sgb_rise'), ('grey_move', 'call flush', None, 'call sgb_move'),
    ('grey_put', 0, 'ldh [$47],a\n ret', 'jp sgb_paper'),
    ('way', 24, 'db "X7 "', 'db "SGB"'), ('way_here', 'call dir_look', None, 'call sgb_folder'),
    ('plain_centre', 'ld hl,$9825', None, 'ld hl,$9885'),
    ('start_look', 'ldh a,[$47]', None, 'ld a,$23'),         # Standard, whatever sgb.asm has set
)
ROOM = {'store_first': 100, 'pocket_map': 19, 'paint_blank': 'blank_now', 'stops': 'stops_off', 'band': 'blank_below',
        'to_vram': 'plain_centre', 'console_cell': 'console_colours',
        'map_row': 170, 'turn_colour': 'draw_step', 'put_attrs': 'face_bases'}
# and in the OS's own code: (where, what is there, what goes there)
STOCK = ((0x09cc, 'ld bc,$9800', 'jp sgb_flush'), (0x217a, 'ld hl,$c2af', 'jp sgb_clear'),
         (0x1a89, 'call $217a\n call $09cc\n call $09c1', 'ld e,2\n ld c,2\n call far\n nop\n nop'))     # the game is loaded


def changes(patched, symbols, at_of):
    """[(part, address, bytes)] to write. at_of(label) = (the part of the file it is in, where in the file)."""
    blocks = [(label, text) for label, _, _, text in CHANGES if label in ROOM]
    names = [re.findall(r'^(\w+):', text, flags=re.M) for _, text in blocks]
    known = {**dict.fromkeys(sum(names, []), 0), **symbols}
    before = None
    while before != known:                              # where all of the new ones are, before any is used
        before = dict(known)
        for (label, text), own in zip(blocks, names):
            found = assemble(text, symbols[label], {k: v for k, v in known.items() if k not in own})[1]
            known.update({name: found[name] for name in own})
    out = []
    for label, into, old, new in CHANGES:
        part, at = at_of(label)
        if isinstance(into, str):               # it is somewhere in the routine, once
            was = assemble(into, 0, known)[0]
            found = patched.find(was, at, at + 100)
            assert found >= 0, f'{label}: {into} is not there'
            into = found - at
        code = assemble(new, symbols[label] + into, {k: v for k, v in known.items() if f'\n{k}:' not in new})[0]
        if label in ROOM and into == 0 and old is None:
            room = ROOM[label] if isinstance(ROOM[label], int) else symbols[ROOM[label]] - symbols[label]
            assert len(code) <= room, f'{label}: {len(code)} bytes in {room}'
        else:
            was = assemble(old, 0, known)[0] if old else was
            if new.startswith('jp '):               # it can be a shorter jr
                code = code.ljust(len(was), b'\0')
            assert len(code) == len(was) and patched[at + into:at + into + len(was)] == was, f'{label}: {patched[at + into:at + into + len(was)].hex()}, not {was.hex()}; {len(code)} bytes for it'
        out.append((part, symbols[label] + into, code))
    part, at = at_of('places')                  # the ring: the screen's half of each, three rows down
    ring = bytearray(patched[at:at + 32])
    for n in range(0, 32, 4):
        ring[n:n + 2] = (int.from_bytes(ring[n:n + 2], 'little') + 96).to_bytes(2, 'little')
    out.append((part, symbols['places'], bytes(ring)))
    for at, old, new in STOCK:
        was, code = assemble(old, at)[0], assemble(new, at, known)[0]
        assert patched[at:at + len(was)] == was and len(code) == len(was), f'{at:04x} is not as it was'
        out.append((4, at, code))
    return out
