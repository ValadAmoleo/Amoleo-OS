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
    jr nz,failed
    call serve
turn:                           ; ours: what was asked for last was a shelf, a game to start or a menu
    ld a,[shelf_start]
    cp 2
    jr z,texts
    or a
    ld a,$12
    jr z,send
    xor a
    ld [shelf_start],a
    ld a,$13
    call send_now
    ld b,60                     ; for the cartridge to get in. Then what a Game Boy sends when it starts
    call link_frames
    ld hl,header_packet
    call link_send
gone:
    jr gone
send:
    call send_now
    jr turn
texts:                          ; screens of text one after another, B back to the shelf
    xor a
    ld [shelf_start],a
next_text:
    push af
    call link_off
    pop af
    push af
    ld c,a
    ld b,0
    ld hl,TEXT_AT
    add hl,bc
    ld de,$8000
    ld b,1
    call from_sector
    call link_map
    ld a,$91
    ldh [$40],a
let_go:
    call buttons
    jr nz,let_go
pressed:
    call buttons
    jr z,pressed
    pop bc
    bit 1,a
    jr nz,turn
    ld a,b
    inc a
    cp TEXTS
    jr c,next_text
    xor a
    jr next_text
buttons:                        ; a = Start, Select, B, A and the four ways, as the OS has them
    ld b,1
    call link_frames
    call pads
    ld a,c
    cpl
    swap a
    or a
    ret
header_packet:
    db $f1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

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
    jr z,not_game
    and $f0
    cp $60
    jr nz,no_pick
    ld a,c
    ld [shelf_picked],a
    jr the_shelf
no_pick:
    ld a,b
    rla
    jr nc,a_game
    ld a,[shelf_first]          ; the first shelf's games have versions: the second's
    or a
    jr nz,starts
    ld a,GAMES_ONE
    ld [shelf_first],a
    ld a,VERSIONS
    ld [shelf_games],a
    ld a,1
    ld [shelf_versions],a
    dec a
    ld [shelf_picked],a
    jr the_shelf
starts:
    ld a,1
    ld [shelf_start],a
    ld a,c
    ld [shelf_picked],a
    jr the_shelf
not_game:
    ld a,c
    cp $12
    jr c,two_shelves
    cp $14                      ; B: from the versions
    jr z,two_shelves
    cp $16
    jr nz,not_start
    ld a,2
    ld [shelf_start],a
not_start:
    cp $17                      ; Select: every other one is a favourite, and then the others
    jr nz,no_favourites
    ld a,[shelf_star]
    inc a
    ld [shelf_star],a
    jr the_shelf
no_favourites:
    sub $20
    jr c,the_shelf
    ld [shelf_picked],a         ; a letter: any game will do
    jr the_shelf
two_shelves:
    xor a
    ld [shelf_versions],a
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
    call star_of
    ld a,[shelf_versions]
    ld [head+6],a
    ld hl,foot
    ld de,head_words+64
    ld b,12
foot_on:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,foot_on
    ld hl,settings
    ld de,head_words+96
    ld b,7
settings_on:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,settings_on
    ld a,[shelf_first]
    or a
    ld hl,shelf_one
    jr z,words_on
    ld hl,shelf_two
    jr words_on
star_of:
    ld hl,shelf_star
    add [hl]
    and 1
    ld [head+7],a
    ret
a_game:
    ld a,b
    ld [shelf_big],a
    ld a,c
    call star_of
    ld a,[shelf_first]
    add c
    push af
    ld e,a                      ; 20 sectors each, from sector 48
    ld d,0
    ld h,d
    ld l,e
    add hl,hl
    add hl,hl
    add hl,de
    add hl,hl
    add hl,hl
    ld de,48
    ld a,[shelf_versions]
    or a
    jr z,big_one
    ld a,[shelf_big]
    or a
    jr nz,big_one
    ld de,58
big_one:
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
settings:                       ; the letters there are, a bit each, and c135 to c137
    db $1f,$8a,$01,$09,2,0,0
foot:
    db "Player",0,"14:32"
shelf_one:
    db "Game Boy",0
shelf_two:
    db "Game Boy Color",0
