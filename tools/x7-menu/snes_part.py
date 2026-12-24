"""What the menu's browser does differently while the SNES version runs (snes/part.asm), like sgb_screen.py's list."""
from asm import assemble

# (routine, what is there, once, what goes there)
CHANGES = (
    ('normal', 'xor a\n call attr\n ld hl,$1114', 'ld bc,$0200\n jp $a871'),                 # it draws nothing
    ('keyhook', 'push hl\n ld c,15\n call far\n pop hl', 'ld c,19\n call far6\n ret'),       # the wait for a button
    ('waited', 'push de\n ld c,6\n call far9\n pop de', 'ld c,19\n call far6\n ret'),        # and an A of its own
    ('about_game', 'ld b,12', 'ld b,PART_SECTORS'),
    ('way', 'db "X7  "', 'db "SNES"'),
    ('way_here', 'call dir_look', 'call dir_look'),                # sgb_screen.py has it look elsewhere too
    ('on_way', 'db 0,2,0,0,0', 'db 0,2,0,0,0'),                    # so it finds the folder again
)


def changes(patched, symbols, at_of, sectors):
    """(what to write, what puts it back), each [(part, address, bytes)]."""
    there, back = [], []
    for label, old, new in CHANGES:
        part, at = at_of(label)
        was, code = (assemble(text, symbols[label], {**symbols, 'PART_SECTORS': sectors})[0] for text in (old, new))
        found = patched.find(was, at, at + 100)
        assert found >= 0, f'{label}: {old} is not there'
        assert len(code) <= len(was), label
        address = symbols[label] + found - at
        there.append((part, address, code))
        back.append((part, address, patched[found:found + len(code)]))
    return there, back
