; An SGB, and a game about to start: the last part of GBCSYS/AMOLEOOS.BIN. `sgb_loading` reads it into CE00 at
; "Loading...", while the menu still has the card, and `sgb_start` runs it once the game is in place, if the two
; letters say it is there. It puts the SGB's own border back and gives the game the colours the SGB would have.
; What sgb_screen.py adds to it: `sgb_send`, and after the code `packets`, `titles` and `colours`.
    db 0,0,0,0
    db $53,$47
    ld hl,packets
    ld b,PACKETS
border:
    push bc
    call send
    pop bc
    dec b
    jr nz,border
    ld hl,titles
    ld de,colours
    ld b,TITLES
title:
    push bc
    push hl
    push de
    ld de,$c03d             ; the 16 letters at 0134 of the game, where the OS keeps them
    ld b,16
letter:
    ld a,[de]
    inc de
    cp [hl]
    jr nz,another
    inc hl
    dec b
    jr nz,letter
    pop de
    pop hl
    pop bc
    jr found
another:
    pop hl
    ld bc,8
    add hl,bc
    ld d,h
    ld e,l
    pop hl
    ld bc,16
    add hl,bc
    pop bc
    dec b
    jr nz,title
found:                      ; de = its colours; after the last title, those of every other game
    ld hl,palettes+1
    ld b,8
    call copy
    ld a,e                  ; the second palette has the first one's lightest
    sub 6
    ld e,a
    jr nc,same_page
    dec d
same_page:
    ld b,6
    call copy
    ld hl,palettes
    call send
    ld hl,palettes
    ld [hl],$09             ; and palettes 2 and 3
    call send
    ld hl,all_one
send:                       ; the 16 bytes at hl, then the four frames an SGB needs; hl moves on
    call sgb_send
    ld b,4
frames:
    call $09c1
    dec b
    jr nz,frames
    ret
copy:
    ld a,[de]
    inc de
    ld [hl+],a
    dec b
    jr nz,copy
    ret
palettes:
    db $01,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
all_one:                    ; the whole screen in palette 0
    db $21,1,3,0,0,0,19,17,0,0,0,0,0,0,0,0
