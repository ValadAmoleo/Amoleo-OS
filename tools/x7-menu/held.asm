; Held Select's menu, as on the GBA: the game on or off the favourites, and the list of them. It is the fifth
; part of GBCSYS/AMOLEOOS.BIN, in work RAM like menu.asm. Part 6 has put the browser's variables at d5e0.
; It returns with a = 0 to go back to the shelf, 1 to go on to the favourites.
    db 0,0,0,0
    ld a,[$d5e2]            ; the depth: 3 is a shelf, and past that we are in the game's folder
    cp 3
    jr c,no_game
    jr nz,has_game
    ld hl,$d5e8             ; how many the shelf has
    ld a,[hl+]
    or [hl]
    jr z,no_game
    ld hl,$ff81             ; the chosen one's id, where a game's folder has its own
    ld de,$d608
    ld b,4
    call move
has_game:
    ld c,5
    call far6               ; "Favourite" or "Unfavourite" to d668
    ld hl,add_list
    ld a,[$d668]
    cp $46
    jr z,ask
    ld hl,remove_list
ask:
    call pick_line
    or a
    jr z,change
    dec a
    jr z,to_list
    xor a                   ; B
    ret
change:
    ld c,4
    call far6
    xor a
    ret
no_game:
    ld hl,go_list
    call pick_line
    or a
    ld a,0
    ret nz
to_list:
    ld a,1
    ret
pick_line:                  ; a = the line picked of the list at hl, $ff for B
    push hl
    call $217a              ; an empty screen to draw it on
    pop hl
    xor a                   ; the line to start on
    push af
    inc sp
    push hl
    call stock_list
    add sp,3
    ld a,e
    ret
stock_list:                 ; never narrower than 18 letters, as `wide_list` in screen.asm
    add sp,$ed
    ld hl,sp+$12
    ld [hl],18
    jp $67ff
add_list:                   ; the title and the lines, then 6: one line apart, from the left
    dw title,add_words,go_words
    db 6,0
remove_list:
    dw title,remove_words,go_words
    db 6,0
go_list:
    dw title,go_words
    db 6,0
title:
    db "Favourites",0
add_words:
    db "Add to favourites",0
remove_words:
    db "Remove favourite",0
go_words:
    db "Go to Favourites",0
