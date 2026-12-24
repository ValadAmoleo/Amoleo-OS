; A cartridge with the SNES version and a few games' pictures, for emulators: the card's part of it is this ROM's.
    di
    ld sp,$dffe
    ld hl,$d800
    ld bc,$0700
blank_ram:
    xor a
    ld [hl+],a
    dec bc
    ld a,b
    or c
    jr nz,blank_ram
    ld b,20
    call link_frames
    ld a,GAMES_ONE
    ld [shelf_games],a
    ld a,1
    ld [shelf_picked],a
    call link
failed:
    jr failed

from_file:                      ; sectors follow each other from bank 1, 32 a bank
    ld h,0
    ld l,c
from_sector:                    ; hl
    push bc
    push hl
    ld b,5
    ld a,l
    and 31
    add a
    add $40
    ld c,a
bank_of:
    srl h
    rr l
    dec b
    jr nz,bank_of
    ld a,l
    inc a
    ld [$2000],a
    ld h,c
    ld l,0
    ld c,0
copy_two:
    ld a,[hl+]
    ld [de],a
    inc de
    ld a,[hl+]
    ld [de],a
    inc de
    dec c
    jr nz,copy_two
    pop hl
    inc hl
    pop bc
    dec b
    jr nz,from_sector
    ret

supply:
    ld a,b
    cp $70
    jr nz,a_game
    ld a,c
    cp $12
    jr z,the_shelf
    ld a,[shelf_first]          ; there are only two
    or a
    ld a,GAMES_ONE
    ld b,GAMES_TWO
    jr z,to_two
    xor a
    ld b,GAMES_ONE
to_two:
    ld [shelf_first],a
    ld a,b
    ld [shelf_games],a
    xor a
    ld [shelf_picked],a
the_shelf:
    ld hl,$8000
    ld bc,$1400
zeros:
    xor a
    ld [hl+],a
    dec bc
    ld a,b
    or c
    jr nz,zeros
    ld a,[shelf_games]
    ld [head+2],a
    ld a,[shelf_picked]
    ld [head+4],a
    ld a,[shelf_first]
    or a
    ld hl,shelf_one
    jr z,words_on
    ld hl,shelf_two
    jr words_on
a_game:
    ld a,[shelf_first]
    add c
    push af
    ld e,a                      ; 10 sectors each, from sector 38
    ld d,0
    ld h,d
    ld l,e
    add hl,hl
    add hl,hl
    add hl,de
    add hl,hl
    ld de,38
    add hl,de
    ld de,$8000
    ld b,10
    call from_sector
    pop bc
    ld hl,game_names
find_name:
    ld a,b
    or a
    jr z,words_on
skip_name:
    ld a,[hl+]
    or a
    jr nz,skip_name
    dec b
    jr find_name
words_on:
    ld de,head_words
word_on:
    ld a,[hl+]
    ld [de],a
    inc de
    or a
    jr nz,word_on
    ret
shelf_one:
    db "Game Boy",0
shelf_two:
    db "Game Boy Color",0
