; EverDrive GB X7 menu patch: one game at a time, with its cartridge art.
; Assembled in pieces into the file browser overlay (see patch_screen.py).
;
; OS jump table words: os_* are the addresses of the table slots at 0200.

; ---------------------------------------------------------------- piece 1: A6F8
screen:
    jp pre                  ; anything waiting, or a game folder's versions
normal:
    ld a,[$bc86]            ; depth: below Games/<system>, name the shelf on top
    cp 2
    call nc,header
    ld hl,sp+4              ; name buffer in the stock routine's frame
    ld d,h
    ld e,l
    call selected
    ld a,e
    or a
    jp nz,$a88f             ; stock error exit

    xor a
    call attr
    ld hl,$0d14             ; clear rows 1-13: height 13, width 20
    push hl
    ld hl,$0100             ; x 0, y 1
    push hl
    ld hl,$0020
    push hl
    call os_fill
    add sp,6

    ld a,$80                ; full name along the bottom, as the stock menu does
    call attr
    call long_name
    add sp,2
    xor a
    call attr

    ld hl,sp+4
    ld d,h
    ld e,l
    call draw_art           ; a = 0 when the picture is up
    or a
    jr z,done
    ld hl,sp+18             ; no picture: cut the name to 14 characters
    ld [hl],0
    ld hl,$0703             ; x 3, y 7
    push hl
    call os_cursor
    add sp,2
    ld hl,sp+4
    push hl
    call os_print
    add sp,2
done:
    ld bc,$0200             ; the stock exit expects the table in bc
    jp $a871

; Finding a file by name makes the OS load each folder on the path into the same
; entry list (c6f3) and folder state (c2df-c2f2) the browser is using. Park them:
; the list in VRAM bank 1 (8800-97FF, free until the tiles are loaded), the state
; in the attribute scratch.
guard:
    ld hl,$c2df
    ld de,attrs
    ld b,20
    call move
    ld hl,$c6f3
    ld de,$9000
    jr list
unguard:                    ; keeps e, the result of open
    push de
    ld hl,attrs
    ld de,$c2df
    ld b,20
    call move
    ld hl,$9000
    ld de,$c6f3
    call list
    pop de
    ret
list:                       ; 4 bytes for each of the folder's entries, hl to de
    ld a,1
    ldh [$4f],a
    ld a,[$bc8c]
    ld c,a
    ld a,[$bc8d]
    ld b,a
    sla c
    rl b
    sla c
    rl b
copylist:
    ld a,b
    or c
    jr z,listed
wait_list:
    ldh a,[$41]
    and 2
    jr nz,wait_list
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    jr copylist
listed:
    xor a
    ldh [$4f],a
    ret
move:                       ; b bytes from hl to de
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,move
    ret

attr:
    push af
    inc sp
    call os_attr
    inc sp
    ret

os_entry:
    ld hl,$024e
    jr os_go
os_fill:
    ld hl,$0200
    jr os_go
os_print:
    ld hl,$0222
    jr os_go
os_put:
    ld hl,$022a
    jr os_go
os_cursor:
    ld hl,$0238
    jr os_go
os_attr:
    ld hl,$023c
os_go:
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    jp hl

; ---------------------------------------------------------------- A plays the game
; bc9a: 0 nothing, 1/$ff shelf change, 2 find the ROM in this game folder,
; 3 ROM found, press A for the player, 4 back from the launch menu,
; 5 just switched on, 6 walking back to the last game, 7 walking to the first shelf.
waiting:
    cp 2
    jp z,find
    cp 3
    jp z,normal             ; draw it; the button hook presses A
    cp 4
    jp nz,starting
    xor a                   ; launch menu closed: back to the shelf
    ld [$bc9a],a
    call $b7ae
    jp $a30d

enter_a:                    ; A on a folder; on a shelf that is a game folder
    ld a,[$bc86]
    sub 3                   ; on a shelf, or a version in a game folder
    cp 2
    jp nc,enter
    ld a,2
    ld [$bc9a],a
    jp enter

; ---------------------------------------------------------------- shared helpers (in piece 1)
selected:                   ; de = buffer: read the selected entry into it
    call selected_ptr
get:                        ; hl -> entry id, de = buffer; e = 0 when read
    push de
    ld e,[hl]
    inc hl
    ld d,[hl]
    inc hl
    ld c,[hl]
    inc hl
    ld b,[hl]
    push bc
    push de
    call os_entry
    add sp,6
    ret

enter:                      ; stock enter-folder, remembering which entry it was
    ld a,[$bc86]
    cp 8
    jr nc,go
    add a
    add a
    ld c,a
    ld b,0
    ld hl,$bca0
    add hl,bc
    ld d,h
    ld e,l
    call selected_ptr
    ld b,4
    call move
go:
    jp $b75a

part:                       ; a = level, b = most characters, c = column, de = buffer
    push bc
    push de
    add a
    add a
    ld c,a
    ld b,0
    ld hl,$bca0
    add hl,bc
    call get
    pop de
    pop bc
    ld l,b
    ld h,0
    add hl,de
    ld [hl],0
    push de
    ld l,c
    ld h,0
    push hl
    call os_cursor
    add sp,2
    call os_put             ; print where the cursor is, without moving down first
    add sp,2
    ret

; ---------------------------------------------------------------- piece 2: B95D
; stack frame: sector buffer 0-511, FIL 512-740, path 741-771
draw_art:
    ld a,[$bc9a]
    sub 6
    cp 2
    jr c,walking            ; still walking to the first shelf: keep the start screen
    call shelf_art
    push af
    call end_spin
    pop af
    ret
walking:
    jp start_screen         ; returns 0: nothing more to draw
piece2:
art:                        ; de = the game's file name
    ld hl,$fcf4             ; make room for 772 bytes
    add hl,sp
    ld sp,hl

    call hash_name          ; /GBCSYS/A/<digit>/<djb2 of the name>ART
    ld hl,741
    add hl,sp
    call make_path

    ; open(path, fil, read)
    call guard
    ld hl,0
    push hl
    ld hl,514               ; 512 + one push
    add hl,sp
    push hl
    ld hl,745               ; 741 + two pushes
    add hl,sp
    push hl
    ld hl,$0248
    call os_go
    add sp,6
    call unguard
    ld a,e
    or a
    jp nz,fail

    call sector             ; sector 0: palettes and attributes
    jp nz,fail
    ld a,$a0                ; palettes 4-7, auto-increment
    ldh [$68],a
    ld hl,0
    add hl,sp
    ld b,32
palette:
    call vwait
    ld a,[hl+]
    ldh [$69],a
    dec b
    jr nz,palette
    ; keep the 110 attributes: move them to the end of the FIL-free path area
    ld de,attrs
    ld b,110
keep:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,keep

    ld de,$9000             ; the cartridge in greys, kept out of sight in bank 0
    ld c,4
greys_in:
    push de
    push bc
    ld hl,4
    add hl,sp
    call sector_at
    pop bc
    pop de
    jp nz,fail
    ld hl,0
    add hl,sp
    push bc
    ld bc,512
    call to_vram0
    pop bc
    dec c
    jr nz,greys_in
    ldh a,[$4f]             ; reads $ff on an original Game Boy, which stops at the greys
    inc a
    jr z,no_tiles
    ld de,$8800             ; four sectors of tiles into VRAM bank 1
    ld c,4
tiles:
    push de
    push bc
    ld hl,4
    add hl,sp               ; the sector buffer
    call sector_at
    pop bc
    pop de
    jp nz,fail
    ld a,1
    ldh [$4f],a
    ld hl,0
    add hl,sp
copytile:
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    ld a,e
    or a
    jr nz,copytile
    bit 0,d
    jr nz,copytile
    xor a
    ldh [$4f],a
    dec c
    jr nz,tiles

no_tiles:
    ld c,1
    call far                ; the colours line by line, before anything else touches the file
    ld a,[$d692]
    or a
    call z,art_show         ; a slide places the picture itself
    ld c,0
    jr leave
fail:
    call unmark
    ld c,1
leave:
    ld hl,780
    add hl,sp
    ld sp,hl
    ld a,c
    ret

art_show:                   ; the loaded picture onto the screen
    ; tile numbers into the menu's text buffer, then let it draw them
    ld hl,$c145+45          ; row 2, column 5
    ld de,10
    ld a,$80
    ld b,11
number_row:
    ld c,10
number:
    ld [hl+],a
    inc a
    dec c
    jr nz,number
    add hl,de
    dec b
    jr nz,number_row
    ld de,$9840             ; straight to the screen, each cell's two halves together
    ld b,5
    jp place

sector:                     ; read the next sector into the buffer at frame 0
    ld hl,2                 ; + our return address
    add hl,sp
sector_at:                  ; hl = buffer
    ld d,h
    ld e,l
    ld a,1
    push af
    inc sp
    ld hl,1
    push hl
    push de
    ld hl,$024a
    call os_go
    add sp,5
    ld a,e
    or a
    ret

flush:
    ld hl,$0236
    jp os_go

hexdigit:                   ; low nibble of a -> [de+]
    and $0f
    cp 10
    jr c,digit
    add 7
digit:
    add $30
    ld [de],a
    inc de
    ret

; wraps the button wait: take the picture down before anything else is drawn
keyhook:
    ld a,[$bc9a]
    cp 3
    jr z,press_a
again:
    push hl
    call $b81d              ; hl = the stock wait routine
    ld c,4
    call far                ; Select held with Start switches the line colours
    pop hl
    ld a,e
    or a
    jr z,again              ; that was the switch: wait for another button
    jr waited
press_a:
    ld a,4
    ld [$bc9a],a
    ld e,1                  ; A
waited:
    push de
    ldh a,[$4f]
    inc a
    jr z,grey_key
    call sliding
    jr nz,unhooked          ; the old picture stays for the slide
    call clear_sides
    call unmark             ; no more line colours
    ld a,[$bcbf]            ; not for the A the menu presses after Select: its launch
    dec a                   ; menu would be written round the ring (1 = that A)
    jr z,no_ring
    ld a,1
no_ring:
    ld [$d690],a            ; spinner: on until the next list is drawn
    call plain_centre
unhooked:
    pop de
    ret
grey_key:                   ; an original Game Boy's picture goes at any button
    call unmark
    jr unhooked

selected_ptr:               ; hl = &ids[selected]; keeps de
    ld a,[$bc84]
    ld l,a
    ld a,[$bc85]
    ld h,a
    add hl,hl
    add hl,hl
    ld a,[$bc94]
    ld c,a
    ld a,[$bc95]
    ld b,a
    add hl,bc
    ret

prefix:
    db "/SYSTEM/SLOT/CARTS/X7/",0
to_vram:                    ; bc bytes from hl to de in bank 1
    ld a,1
    jr to_bank
to_vram0:
    xor a
to_bank:
    ldh [$4f],a
to_vram_byte:
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,to_vram_byte
    xor a
    ldh [$4f],a
    ret

slide:                      ; de = the new game's name; returns a = 0 when done
    push de
    call old_grey
    pop de
    call art                ; loads the new picture without placing it
    or a
    jr nz,slide_failed
    call other_map
    ld a,[$d692]
    ld b,16
    cp 1
    jr z,incoming_at
    ld b,26                 ; 11 columns to the left of 5, round the map
incoming_at:
    call incoming
    ldh a,[$40]
    or $08                  ; show the copy while the real screen is rebuilt
    ldh [$40],a
    call art_show
    ld a,[$d692]
    ld [$bcb4],a
    call show_sides
    ld c,2
    call far
    ld hl,$d692
    ld a,2
    sub [hl]                ; the old picture is one neighbour already: load the other
    ld [hl],0
    call one_only
    jp show_sides           ; which leaves a = 0
slide_failed:
    ld c,a
    xor a
    ld [$d692],a
    ld [$bcb4],a
    push bc
    call plain_centre
    pop bc
    ld a,c
    ret
long_name:                  ; pushes what to show and jumps to the stock printer
    ld a,[$bc86]
    cp 4
    jr nz,its_name
    ld hl,234               ; past our return: the entry's "is a folder" byte
    add hl,sp
    ld a,[hl]
    or a
    jr nz,its_name
    pop de
    ld hl,original
    jr say
its_name:
    pop de
    ld hl,sp+4
say:
    push hl
    push de
    jp $a8b6
plain_centre:               ; spaces, and the menu's own attributes
    ld hl,$c145+45
    ld d,10
    ld a,$20
    call box
    ld hl,$9845             ; each cell's two halves together, so nothing flashes
    ld b,11
plain_row:
    ld c,10
plain_cell:
    call vwait
    ld [hl],$20             ; the tile first: never its number as text
    ld a,1
    ldh [$4f],a
    ld [hl],0
    xor a
    ldh [$4f],a
    inc hl
    dec c
    jr nz,plain_cell
    ld a,l
    add 22
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,plain_row
    ret
attrs:                      ; 110 bytes of scratch, in the overlay itself

; ---------------------------------------------------------------- shelves
; Up/Down leave the folder, move to the one before or after it and go in. The
; parent's list is only loaded by the next draw, so the move finishes there.
; Variables: bc9a = waiting move (1 or $ff), bca0 = entry id entered at each of 8 levels.
; piece3: the old page-down body at A1A6
piece3:
next_shelf:
    ld a,1
shelf_key:
    ld c,a
    ld a,[$bc86]
    or a
    jp z,$a079              ; no shelves at the top of the card
    ld a,c
    ld [$bc9a],a
    call $b7ae              ; stock: up one folder
    jp $a079

select:                     ; Select on a shelf: the game's options, versions or not
    ld a,[$bc86]
    sub 3
    cp 2
    jp nc,$a079             ; nothing elsewhere
    ld a,1
    ld [$bcbf],a            ; until the next button (bcbf is otherwise only used at power on)
    jp $a29d                ; then as A
; piece4: the old page-up body at A212
greys:                      ; levels 0, 5, 10, 15
    db 0,0,$a5,$14,$4a,$29,$ef,$3d
same_name:                  ; hl = a name, de = a word in small letters; z when equal
    ld a,[de]
    or a
    jr z,word_done
    ld c,a
    ld a,[hl+]
    or $20
    cp c
    ret nz
    inc de
    jr same_name
word_done:
    ld a,[hl]               ; the end, or the padding of a name in capitals
    and $df
    ret
gbcsys:
    db "gbcsys",0
system:
    db "system",0

picked:                     ; where the launch menu's picker returns when it has our line
    ld a,e
    cp 4
    jp c,$aed8
    ld c,6
    call far
    ld e,$ff                ; then as B: back to the shelf
    jp $aed8

piece4:
previous_shelf:
    ld a,$ff
    jp shelf_key

sibling:                    ; runs in the drawing routine's frame (name buffer at 4)
    call step_index
    jp z,cross              ; past the end of this system's shelves
    ld hl,sp+4
    ld d,h
    ld e,l
    call selected
    ld hl,232               ; the entry's "is a folder" byte, at 4 + 228
    add hl,sp
    ld a,[hl]
    or a
    jr z,sibling            ; a file: keep going (the folder we left is in this list)
    call settle
    ld hl,sp+4
    push hl
    call enter
    add sp,2
    jp $a30d                ; start the drawing routine again, which loads the new list

is_rom:                     ; hl = a name; z if it ends .gb or .gbc
    ld de,0
dots:
    ld a,[hl+]
    or a
    jr z,ended
    cp $2e
    jr nz,dots
    ld d,h
    ld e,l
    jr dots
ended:
    ld a,d
    or e
    jr z,not_rom
    ld a,[de]
    or $20
    cp $67
    ret nz
    inc de
    ld a,[de]
    or $20
    cp $62
    ret nz
    inc de
    ld a,[de]
    or a
    ret z
    or $20
    cp $63
    ret
not_rom:
    or 1
    ret

; piece5: the blank space after the variables, at BCC0
list_base:                  ; bc = the list
    ld a,[$bc94]
    ld c,a
    ld a,[$bc95]
    ld b,a
    ret
index:                      ; de = attrs 3-4
    ld a,[$bc9e]
    ld e,a
    ld a,[$bc9f]
    ld d,a
    ret
set_index:
    ld a,e
    ld [$bc9e],a
    ld a,d
    ld [$bc9f],a
    ret

record:                     ; hl = list + de * R (de = index)
    ld a,[$bcbd]
    ld b,8
    ld hl,0
times:
    add hl,hl
    add a
    jr nc,no_add
    add hl,de
no_add:
    dec b
    jr nz,times
    call list_base
    add hl,bc
    ret
piece5:
find:                       ; select the folder's ROM (runs in the drawing frame)
    xor a
    ld [$bc84],a
    ld [$bc85],a
look:
    ld hl,sp+4
    ld d,h
    ld e,l
    call selected
    ld hl,232
    add hl,sp
    ld a,[hl]
    or a
    jr nz,look_on
    ld hl,sp+4
    call is_rom
    jr nz,look_on
    jp rom_found
look_on:
    ld hl,$bc84
    inc [hl]
    ld a,[$bc8c]
    cp [hl]
    jr nz,look
    xor a                   ; no ROM here: stay in the folder
    ld [$bc84],a
found:
    ld [$bc9a],a
    jp $a30d

; ---------------------------------------------------------------- start on the last shelf
; piece6: blank space in the OS's own ROM, at 73E1.
; The recent list holds the launched game's directory entry, 229 bytes, newest first.
; Behind its name, from byte $c8, go a mark and the ids of the four entries that led
; to it (Games, system, tier, game). Switching on reads them back and walks there.
cell:
    call vwait
    ld a,d
    ld [hl+],a
    add e
    ld d,a
    ret
piece6:
starting:                   ; a = bc9a, not one of piece 1's states
    cp 5
    jr z,boot
    cp 6
    jp z,walk
    cp 7
    jp z,first
    jp sibling

stash:                      ; just before the launch menu for a file
    ld hl,$0114             ; the stock frame's pointer to the entry
    add hl,sp
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld d,h
    ld e,l
    ld b,$c8                ; only if the name ends before the mark
name_end:
    ld a,[de]
    or a
    jr z,fits
    inc de
    dec b
    jr nz,name_end
    jr stashed
fits:
    ld de,$00c8
    add hl,de
    ld a,[$bc86]
    cp 4                    ; only from a game folder
    jr c,no_mark
    ld a,$5a
    ld [hl+],a
    ld a,$a5
    ld [hl+],a
    ld d,h
    ld e,l
    ld hl,$bca0
    ld b,16
    call move
    jr stashed
no_mark:
    ld [hl],0
stashed:
    ld hl,$bc03             ; what this call replaced
    ret

boot:                       ; in the drawing frame, at the top of the card
    xor a
    ld [$bc9a],a
    ld a,[$bc86]
    or a
    jp nz,normal
    ld a,7                  ; unless a last game is found below
    ld [$bc9a],a
    ld hl,$fcfc             ; 772 bytes: a sector and a FIL
    add hl,sp
    ld sp,hl
    call guard
    ld hl,0
    push hl
    ld hl,514
    add hl,sp
    push hl
    ld hl,recent
    push hl
    ld hl,$0248
    call os_go
    add sp,6
    call unguard
    ld a,e
    or a
    jr nz,no_list
    call sector
    jr nz,no_list
    ld hl,$c8
    add hl,sp
    ld a,[hl+]
    cp $5a
    jr nz,no_list
    ld a,[hl+]
    cp $a5
    jr nz,no_list
    ld de,$bcb0             ; levels 4-7 are unused this close to the top
    ld b,16
    call move
    ld a,6
    ld [$bc9a],a
no_list:
    ld hl,772
    add hl,sp
    ld sp,hl
    jp $a30d

walk:                       ; one level for each draw, which loads that folder's list
    ld a,[$bc86]
    add a
    add a
    ld c,a
    ld b,0
    ld hl,$bcb0
    add hl,bc
    ld d,h
    ld e,l                  ; de = the id wanted here
    ld a,[$bc94]
    ld l,a
    ld a,[$bc95]
    ld h,a
    ld bc,0
seek:
    ld a,[$bc8c]
    cp c
    jr nz,compare
    ld a,[$bc8d]
    cp b
    jr z,arrived            ; gone: stay where we are
compare:
    push hl
    push de
    ld a,[de]
    cp [hl]
    jr nz,differ
    inc de
    inc hl
    ld a,[de]
    cp [hl]
    jr nz,differ
    inc de
    inc hl
    ld a,[de]
    cp [hl]
    jr nz,differ
    inc de
    inc hl
    ld a,[de]
    cp [hl]
differ:
    pop de
    pop hl
    jr z,match
    inc hl
    inc hl
    inc hl
    inc hl
    inc bc
    jr seek
match:
    ld a,c
    ld [$bc84],a
    ld a,b
    ld [$bc85],a
    ld a,[$bc86]
    cp 3                    ; on the shelf, with the game selected
    jr nc,arrived
    ld hl,sp+4
    ld d,h
    ld e,l
    call selected
    ld hl,sp+4
    push hl
    call enter
    add sp,2
    jp $a30d
arrived:
    xor a
    ld [$bcb4],a            ; the walk used the side pictures' flags
    ld [$bc9a],a
    jp $a30d

; Nothing recorded: Games, then the first system, then its first shelf.
first:                      ; one level for each draw
    ld a,[$bc86]
    cp 3
    jp nc,arrived
    ld hl,0
    ld a,l
    ld [$bc84],a
    ld a,h
    ld [$bc85],a
try:
    ld a,[$bc8c]
    ld c,a
    ld a,[$bc84]
    cp c
    jr nz,try_this
    ld a,[$bc8d]
    ld c,a
    ld a,[$bc85]
    cp c
    jr z,no_shelf
try_this:
    ld hl,sp+4
    ld d,h
    ld e,l
    call selected
    ld hl,232
    add hl,sp
    ld a,[hl]
    or a
    jr z,try_next           ; a file
    ld a,[$bc86]
    or a
    jr nz,go_in
    ld hl,sp+4              ; at the top only the games folder counts
    ld de,games
letter:
    ld a,[de]
    or a
    jr z,whole
    ld c,a
    ld a,[hl+]
    or $20
    cp c
    jr nz,try_next
    inc de
    jr letter
whole:
    ld a,[hl]
    or a
    jr nz,try_next
go_in:
    ld hl,sp+4
    push hl
    call enter
    add sp,2
    jp $a30d
try_next:
    ld hl,$bc84
    inc [hl]
    jr nz,try
    inc hl
    inc [hl]
    jr try
no_shelf:
    ld hl,0
    ld a,l
    ld [$bc84],a
    ld [$bc85],a
    jp arrived

back_out:                   ; B: a shelf is as far back as you can go; there it jumps on
    ld a,[$bc86]
    cp 3
    jp nz,$b7ae

next_letter:                ; select the next game starting with something else
    ld a,[$bc8c]
    ld hl,$bc8d
    or [hl]
    ret z
    ld hl,$ff18             ; 232 bytes: an entry 0-228, where we began 229, its letter 231
    add hl,sp
    ld sp,hl
    ld hl,229
    add hl,sp
    ld a,[$bc84]
    ld [hl+],a
    ld a,[$bc85]
    ld [hl],a
    call initial
    ld hl,231
    add hl,sp
    ld [hl],a
onward:
    ld hl,$bc84
    inc [hl]
    jr nz,carried
    inc hl
    inc [hl]
carried:
    ld a,[$bc8c]
    ld c,a
    ld a,[$bc84]
    cp c
    jr nz,inside
    ld a,[$bc8d]
    ld c,a
    ld a,[$bc85]
    cp c
    jr nz,inside
    xor a
    ld [$bc84],a
    ld [$bc85],a
inside:
    ld hl,229
    add hl,sp
    ld a,[$bc84]
    cp [hl]
    jr nz,unseen
    inc hl
    ld a,[$bc85]
    cp [hl]
    jr z,jumped             ; all the same letter: back where we began
unseen:
    call initial
    ld hl,231
    add hl,sp
    cp [hl]
    jr z,onward
jumped:
    ld hl,232
    add hl,sp
    ld sp,hl
    ret

initial:                    ; a = the selected entry's first letter; digits count as one
    ld hl,sp+2
    ld d,h
    ld e,l
    call selected
    ld hl,sp+2
    ld a,[hl]
    cp $30
    ret c
    cp $3a
    jr c,number
    or $20
    ret
number:
    ld a,$30
    ret

games:
    db "games",0
recent:
    db "/GBCSYS/recentlist.bin",0

; ---------------------------------------------------------------- across systems
; Up/Down past the last or first shelf of a system go on into the next system.
; bc9b holds the direction (1 or $ff) until a shelf in that system is entered:
; up to Games, move to the next system there, then take its first or last shelf.
step_index:                 ; move bc84 one folder entry on; z when a system is used up
    ld a,[$bc9b]
    or a
    jr z,from_here
    ld a,[$bc86]
    cp 2
    jr nz,from_here
    ld a,[$bc9b]            ; just arrived: start before the first, or after the last
    ld [$bc9a],a
    ld hl,$ffff
    dec a
    ld a,0
    ld [$bc9b],a
    jr z,have_index
    call count
    jr have_index
from_here:
    ld a,[$bc84]
    ld l,a
    ld a,[$bc85]
    ld h,a
have_index:
    ld a,[$bc9a]
    inc a
    jr z,back
    inc hl
    ld a,[$bc8c]
    cp l
    jr nz,stepped
    ld a,[$bc8d]
    cp h
    jr nz,stepped
    ld hl,0
    jr wrapped
back:
    ld a,h
    or l
    jr z,round
    dec hl
    jr stepped
round:
    call count
    dec hl
wrapped:
    ld a,[$bc86]
    cp 2                    ; among a system's shelves
    ret z
stepped:
    ld a,l
    ld [$bc84],a
    ld a,h
    ld [$bc85],a
    or 1
    ret

count:                      ; hl = entries in the folder
    ld a,[$bc8c]
    ld l,a
    ld a,[$bc8d]
    ld h,a
    ret

cross:
    ld a,[$bc9a]
    ld [$bc9b],a
    call $b7ae              ; up to Games; the same direction moves to the next system
    jp $a30d

settle:                     ; before entering: finished, unless a shelf is still to be chosen
    ld a,[$bc9b]
    ld [$bc9a],a
    ret

; ---------------------------------------------------------------- the versions shelf
; A game folder is a shelf of its versions: versions_only trims its list to them, the
; plain ROM first as "Original", and the ordinary cartridge shelf draws it.
pre:
    ld a,[$bc9a]            ; something is waiting for this folder's list
    or a
    jp nz,waiting
    jp normal

keys:                       ; the button wait; in a game folder Up is B and Down is A
    ld a,[$bc9a]
    cp 3
    jp z,keyhook            ; a pretended A: keep the Select mark
    call keyhook
    xor a
    ld [$bcbf],a
    ld a,[$bc86]
    cp 4
    ret nz
    ld a,[$bc9a]
    or a
    ret nz
    ld a,e
    and $40
    jr z,not_up
    ld e,2
    ret
not_up:
    ld a,e
    and $80
    ret z
    ld e,1
    ret

original:
    db "Original",0
slash:
    db "/",0

versions_only:              ; de = entries in a game folder -> de = how many are versions
    ld a,d                  ; bc9c i, bc9d kept, bc9e ROMs at the front, bc9f count
    or a
    ret nz
    or e
    ret z
    ld hl,$ff18             ; 232 bytes for an entry
    add hl,sp
    ld sp,hl
    ld hl,$bc9c
    xor a
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    ld [hl],e
    ld hl,sp+0
    ld d,h
    ld e,l
    ld hl,$bcac             ; the game folder's own id: art names start "<game>/"
    call get
    ld hl,sp+0
    ld d,h
    ld e,l
    call from_start
    ld de,slash
    call hash_more
    ld hl,$bcb0
    ld de,$d68c
    ld b,4
    call move
version:
    ld a,[$bc9c]
    ld hl,$bc9f
    cp [hl]
    jp z,all_versions
    ld hl,sp+0
    ld d,h
    ld e,l
    call nth
    call get
    ld hl,228
    add hl,sp
    ld a,[hl]
    or a
    jr nz,a_folder
    ld hl,sp+0
    call is_rom
    jp nz,skip_it           ; a tag or save file
    ld a,[$bc9c]
    call nth
    ld a,[hl+]              ; its id, before the others move up over it
    ld c,a
    ld a,[hl+]
    ld b,a
    ld a,[hl+]
    ld e,a
    ld d,[hl]
    push de
    push bc
    ld a,[$bc9d]
    ld hl,$bc9e
    sub [hl]                ; folders to move up one place
    add a
    add a
    ld c,a
    ld a,[$bc9d]
    call nth
    dec hl
    ld d,h
    ld e,l
    inc de
    inc de
    inc de
    inc de
    inc c
shift_up:
    dec c
    jr z,shifted
    ld a,[hl-]
    ld [de],a
    dec de
    jr shift_up
shifted:
    ld a,[$bc9e]
    call nth
    pop bc
    pop de
    ld a,c
    ld [hl+],a
    ld a,b
    ld [hl+],a
    ld a,e
    ld [hl+],a
    ld [hl],d
    ld hl,$bc9e
    inc [hl]
    jr kept_it
a_folder:
    ld a,[$bc9c]
    call nth
    ld d,h
    ld e,l
    push de
    ld a,[$bc9d]
    call nth
    ld d,h
    ld e,l
    pop hl
    ld b,4
    call move
kept_it:
    ld hl,$bc9d
    inc [hl]
skip_it:
    ld hl,$bc9c
    inc [hl]
    jp version
all_versions:
    ld hl,232
    add hl,sp
    ld sp,hl
    ld a,[$bc9d]
    ld e,a
    ld d,0
    ret

; The menu's "Hide GBCSYS" leaves that folder out of the top list; SYSTEM, which holds
; our art, goes with it.
top_folder:                 ; de = entries at the top -> de = how many to show
    ld a,d                  ; bc9c i, bc9d GBCSYS listed, bc9e SYSTEM's place + 1
    or a
    ret nz
    or e
    ret z
    ld hl,$ff18
    add hl,sp
    ld sp,hl
    ld hl,$bc9c
    xor a
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    ld [hl],e               ; bc9f count
top_one:
    ld a,[$bc9c]
    ld hl,$bc9f
    cp [hl]
    jp z,top_done
    ld hl,sp+0
    ld d,h
    ld e,l
    call nth
    call get
    ld de,gbcsys
    ld hl,sp+0
    call same_name
    jr nz,not_menu
    ld a,1
    ld [$bc9d],a
not_menu:
    ld de,system
    ld hl,sp+0
    call same_name
    jr nz,not_system
    ld a,[$bc9c]
    inc a
    ld [$bc9e],a
not_system:
    ld hl,$bc9c
    inc [hl]
    jp top_one
top_done:
    ld a,[$bc9d]
    or a
    jr nz,top_keep          ; GBCSYS is showing: so is SYSTEM
    ld a,[$bc9e]
    or a
    jr z,top_keep
    ld a,[$bc9f]
    ld hl,$bc9e
    sub [hl]                ; entries after it move down one
    add a
    add a
    ld b,a
    ld hl,$bc9f
    dec [hl]
    or a
    jr z,top_keep
    ld a,[$bc9e]
    dec a
    call nth
    ld d,h
    ld e,l
    inc hl
    inc hl
    inc hl
    inc hl
    call move
top_keep:
    ld hl,232
    add hl,sp
    ld sp,hl
    ld a,[$bc9f]
    ld e,a
    ld d,0
    ret


rom_found:                  ; A on a shelf: play it, unless there are versions to choose from
    ld a,[$bc86]
    cp 4
    jr nz,play              ; already in a version's folder
    ld a,[$bcbf]
    or a
    jr nz,play              ; Select: the game's own options
    ld a,[$bc8c]
    cp 2
    jr c,play
    xor a                   ; show the versions shelf, on the first
    ld [$bc84],a
    ld [$bc9a],a
    jp $a30d
play:
    ld a,3
    ld [$bc9a],a
    jp $a30d

; A starts a game at once; Select (bcbf) shows its launch menu.
game_menu:                  ; in place of the menu's line picker: hl = picker, e = line picked
    ld a,[$bcbf]
    or a
    jr nz,ask
    ld a,[$bc86]
    cp 3
    jr c,ask                ; not among the games
    ld e,0                  ; "Select And Start"
    ret
ask:
    ld c,5                  ; spinner off, and add the box viewer if there is a box
    call far
    jp $b81d

; ---------------------------------------------------------------- the neighbours
; On a shelf, the games either side show 4 tiles of their cartridge, in greys (BG
; palette 3, tiles 0-87 of VRAM bank 1). bcb0-bcb3 name hash, bcb4 which sides are
; up (1 left, 2 right), bcb5-bcbc the palette they borrow.
shelf_art:                  ; de = the game's name; a = 0 when its picture is up
    ldh a,[$4f]
    inc a
    jp z,art                ; original Game Boy
    ld a,[$bc86]
    sub 3
    cp 2
    jp nc,art
    ld a,[$bc8c]
    cp 2
    jr nc,has_others
    ld a,[$bc8d]
    or a
    jp z,art                ; the only game here
has_others:
    ld a,[$d692]
    or a
    jp nz,slide
    push de
    call load_sides         ; first: loading a file borrows the centre tiles' memory
    pop de
    call art
    or a
    jr nz,no_show
    call show_sides
    xor a
    ret
no_show:
    push af
    xor a
    ld [$bcb4],a
    pop af
    ret

load_sides:
    xor a
    ld [$bcb4],a
    call one_only
    ld a,1
one_only:                   ; a = 0 the game before, 1 the game after
    ld hl,$fcf4             ; 772 bytes: sector 0-511, FIL 512-740, path 741-771
    add hl,sp
    ld sp,hl
    call one_side
    ld hl,780
    add hl,sp
    ld sp,hl
    ret

one_side:                   ; a = 0 the game before, 1 the game after
    push af                 ; the frame is now at sp+4
    ld a,[$bc84]
    ld l,a
    ld a,[$bc85]
    ld h,a
    pop af
    push af
    or a
    jr nz,after_it
    ld a,h
    or l
    jr nz,one_back
    ld a,[$bc8c]
    ld l,a
    ld a,[$bc8d]
    ld h,a
one_back:
    dec hl
    jr which
after_it:
    inc hl
    ld a,[$bc8c]
    cp l
    jr nz,which
    ld a,[$bc8d]
    cp h
    jr nz,which
    ld hl,0
which:
    add hl,hl
    add hl,hl
    ld a,[$bc94]
    ld c,a
    ld a,[$bc95]
    ld b,a
    add hl,bc
    push hl
    ld hl,sp+6
    ld d,h
    ld e,l
    pop hl
    call get
    ld a,e
    or a
    jp nz,side_done
    ld hl,sp+4
    ld d,h
    ld e,l
    call hash_name
    ld hl,745
    add hl,sp
    call make_path
    call guard
    ld hl,0
    push hl
    ld hl,518
    add hl,sp
    push hl
    ld hl,749
    add hl,sp
    push hl
    ld hl,$0248
    call os_go
    add sp,6
    call unguard
    ld a,e
    or a
    jr nz,side_done
    pop af
    push af
    add a
    inc a                   ; past the palettes, and the other side's piece
    ld b,a
pass:
    push bc
    ld hl,sp+6
    call sector_at
    pop bc
    jr nz,side_done
    dec b
    jr nz,pass
    ld hl,sp+4
    call sector_at
    jr nz,side_done
    ld de,$8000
    pop af
    push af
    or a
    jr z,first_half
    ld de,$82c0
first_half:
    ld hl,sp+4
    ld bc,512
    call to_vram
    push de
    ld hl,sp+6
    call sector_at
    pop de
    jr nz,side_done
    ld hl,sp+4
    ld bc,192
    call to_vram
    pop af
    push af
    inc a
    ld hl,$bcb4
    or [hl]
    ld [hl],a
side_done:
    pop af
    ret

hash_name:                  ; de = name; bcb0-bcb3 = 5381, then hash * 33 + byte
    ld a,[$bc86]
    cp 4
    jr nz,from_start
    ld hl,228               ; a version's folder goes on from "<game>/"
    add hl,de
    ld a,[hl]
    or a
    jr z,from_start
    push de
    ld hl,$d68c
    ld de,$bcb0
    ld b,4
    call move
    pop de
    jr hash_more
from_start:
    ld hl,$bcb0
    ld a,$05
    ld [hl+],a
    ld a,$15
    ld [hl+],a
    xor a
    ld [hl+],a
    ld [hl],a
hash_more:
    ld a,[de]
    or a
    ret z
    inc de
    push de
    push af
    ld hl,$bcb0
    ld a,[hl+]
    ld c,a
    ld a,[hl+]
    ld b,a
    ld a,[hl+]
    ld e,a
    ld d,[hl]
    ld a,5
double:
    sla c
    rl b
    rl e
    rl d
    dec a
    jr nz,double
    ld hl,$bcb0
    ld a,c
    add [hl]
    ld c,a
    inc hl
    ld a,b
    adc [hl]
    ld b,a
    inc hl
    ld a,e
    adc [hl]
    ld e,a
    inc hl
    ld a,d
    adc [hl]
    ld d,a
    pop af
    add c
    ld c,a
    ld a,b
    adc 0
    ld b,a
    ld a,e
    adc 0
    ld e,a
    ld a,d
    adc 0
    ld d,a
    ld hl,$bcb0
    ld a,c
    ld [hl+],a
    ld a,b
    ld [hl+],a
    ld a,e
    ld [hl+],a
    ld [hl],d
    pop de
    jr hash_more

make_path:                  ; hl = where: /GBCSYS/A/<digit>/<hash>ART
    ld d,h
    ld e,l
    ld hl,prefix
path_copy:
    ld a,[hl+]
    or a
    jr z,path_digits
    ld [de],a
    inc de
    jr path_copy
path_digits:
    ld a,[$bcb3]
    swap a
    call hexdigit
    ld a,$2f
    ld [de],a
    inc de
    ld hl,$bcb3
    ld b,4
path_byte:
    ld a,[hl-]
    ld c,a
    swap a
    call hexdigit
    ld a,c
    call hexdigit
    dec b
    jr nz,path_byte
    ld hl,art_end
path_end:
    ld a,[hl+]
    ld [de],a
    inc de
    or a
    jr nz,path_end
    ret
art_end:
    db "ART",0

block:                      ; 4 x 11 from hl: d = value, e = step, c = rest of the row
    ld b,11
block_row:
    call cell
    call cell
    call cell
    call cell
    ld a,l
    add c
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,block_row
    ret

show_sides:
    ld a,[$bcb4]
    or a
    ret z
    and 1
    jr z,no_left_text
    ld hl,$c145+40
    ld de,$0001
    ld c,16
    call block
no_left_text:
    ld a,[$bcb4]
    and 2
    jr z,no_right_text
    ld hl,$c145+56
    ld de,$2c01
    ld c,16
    call block
no_right_text:
    ld a,[$d691]
    or a
    jr nz,borrowed
    inc a
    ld [$d691],a
    ld hl,$bcb5             ; borrow palette 3
    ld c,$18
save_colour:
    ld a,c
    ldh [$68],a
    call vwait
    ldh a,[$69]
    ld [hl+],a
    inc c
    ld a,c
    cp $20
    jr nz,save_colour
borrowed:                   ; black until both the tiles and their attributes are in
    ldh a,[$40]
    and 8                   ; not while a slide shows the other map in these greys
    call z,black
    ld a,1
    ldh [$4f],a
    ld a,[$bcb4]
    and 1
    jr z,no_left_attr
    ld hl,$9840
    ld de,$0b00             ; bank 1, palette 3
    ld c,28
    call block
no_left_attr:
    ld a,[$bcb4]
    and 2
    jr z,no_right_attr
    ld hl,$9850
    ld de,$0b00
    ld c,28
    call block
no_right_attr:
    xor a
    ldh [$4f],a
    call flush
    ld hl,greys
    call set_colours
    xor a
    ret

black:
    ld hl,$7d00             ; blank ROM: all four colours black
    jp set_colours

clear_sides:                ; the caller flushes the text buffer afterwards
    ld a,[$bcb4]
    or a
    ret z
    call black              ; so neither half of the change can be seen
    ld hl,$c145+40
    ld de,$2000
    ld c,16
    call block
    ld hl,$c145+56          ; a side that isn't up is blank already
    call block
    call flush
    ld a,1
    ldh [$4f],a
    ld hl,$9840             ; blank cells use palette 0 again
    ld de,0
    ld c,28
    call block
    ld hl,$9850
    call block
    xor a
    ldh [$4f],a
    ld [$bcb4],a
    ld hl,$bcb5
    jp set_colours

; ---------------------------------------------------------------- Left and Right
; The stock handlers move within a page of twelve; these go along the whole list.
step_right:
    ld a,[$bc8c]
    ld hl,$bc8d
    or [hl]
    jp z,$a079
    ld hl,$bc84
    inc [hl]
    jr nz,no_high
    inc hl
    inc [hl]
no_high:
    ld a,[$bc8c]
    ld hl,$bc84
    cp [hl]
    jp nz,$a079
    ld a,[$bc8d]
    inc hl
    cp [hl]
    jp nz,$a079
    xor a
    ld [hl-],a
    ld [hl],a
    jp $a079
step_left:
    ld a,[$bc8c]
    ld l,a
    ld a,[$bc8d]
    ld h,a
    or l
    jp z,$a079
    ld a,[$bc84]
    ld c,a
    ld a,[$bc85]
    ld b,a
    or c
    jr nz,has_before
    ld b,h
    ld c,l
has_before:
    dec bc
    ld a,c
    ld [$bc84],a
    ld a,b
    ld [$bc85],a
    jp $a079

; ---------------------------------------------------------------- A to Z
; The stock menu lists a folder in the order the card holds it. After it has counted
; the entries, sort their ids by name. The sort works inside the list's own memory
; (1000 ids, 4000 bytes): each id grows into a record of the id and the start of the
; name, R bytes (12-44), then shrinks back. bc9c-bc9d n, bcbd R, bc9e-bc9f i. A folder too big for 12-byte records stays in card order.
count_sort:                 ; in place of the call that counts the folder
    call $b81d
    push de
    call sort_list
    pop de
    ld a,[$bc86]
    cp 4
    jp z,versions_only
    or a
    jp z,top_folder
    ret

sort_list:                  ; de = how many
    ld a,d
    or a
    jr nz,enough
    ld a,e
    cp 2
    ret c
enough:
    ld hl,$bc9c             ; n; the OS's card reads leave this page alone
    ld a,e
    ld [hl+],a
    ld [hl],d
    ld hl,3984              ; room for the records; our flags sit above
    ld b,0
size:
    ld a,l
    sub e
    ld l,a
    ld a,h
    sbc d
    ld h,a
    jr c,sized
    inc b
    ld a,b
    cp 44
    jr c,size
sized:
    ld a,b
    cp 12
    ret c
    ld [$bcbd],a
    ld hl,$ff1a             ; 230 bytes for one entry
    add hl,sp
    ld sp,hl
    call records
    call order
    call ids_back
    ld hl,230
    add hl,sp
    ld sp,hl
    ret

records:                    ; last first, so no id is overwritten before it is read
    ld a,[$bc9c]
    ld e,a
    ld a,[$bc9d]
    ld d,a
record_next:
    dec de
    call set_index
    ld hl,sp+2
    push hl
    ld h,d
    ld l,e
    add hl,hl
    add hl,hl
    call list_base
    add hl,bc
    pop de
    push hl
    call get                ; reads the id at hl into de
    call index
    call record
    ld b,h
    ld c,l                  ; bc = record
    pop hl                  ; hl = id
    ld d,4
keep_id:
    ld a,[hl+]
    ld [bc],a
    inc bc
    dec d
    jr nz,keep_id
    ld a,[$bcbd]
    sub 4
    ld d,a
    ld hl,sp+2
keep_name:
    ld a,[hl]
    or a
    jr z,fill
    inc hl
    cp $61
    jr c,fill
    cp $7b
    jr nc,fill
    sub 32
fill:
    ld [bc],a
    inc bc
    dec d
    jr nz,keep_name
    call index
    ld a,d
    or e
    jr nz,record_next
    ret

order:                      ; Shell sort, gaps n/2, n/4 ... 1: few moves however mixed
    ld a,[$bc9d]
    or a
    ld a,255
    jr nz,first_gap
    ld a,[$bc9c]
    srl a
first_gap:
    ld [$bcbe],a
gap_pass:
    ld a,[$bcbe]
    ld e,a
    ld d,0
next_one:
    call set_index
sink:
    ld hl,$bcbe
    ld a,e
    sub [hl]
    ld a,d
    sbc 0
    jr c,sunk
    call record
    push hl                 ; this one
    ld hl,$bcbe
    ld a,e
    sub [hl]
    ld e,a
    ld a,d
    sbc 0
    ld d,a
    call record             ; hl = the one a gap before
    pop bc
    push de
    push hl
    push bc
    ld d,b
    ld e,c
    ld bc,4
    add hl,bc
    inc de
    inc de
    inc de
    inc de
    ld a,[$bcbd]
    sub 4
    ld b,a
same_char:                    ; hl = name before, de = this name
    ld a,[de]
    cp [hl]
    jr c,swap
    jr nz,stays
    or a
    jr z,stays
    inc hl
    inc de
    dec b
    jr nz,same_char
stays:
    pop bc
    pop hl
    pop de
    jr sunk
swap:
    pop de                  ; this one
    pop hl                  ; the one before
    ld a,[$bcbd]
    ld b,a
swap_byte:
    ld a,[de]
    ld c,a
    ld a,[hl]
    ld [de],a
    ld a,c
    ld [hl+],a
    inc de
    dec b
    jr nz,swap_byte
    pop de                  ; its index now
    jr sink
sunk:
    call index
    inc de
    ld a,[$bc9c]
    cp e
    jr nz,next_one
    ld a,[$bc9d]
    cp d
    jr nz,next_one
    ld hl,$bcbe
    srl [hl]
    jr nz,gap_pass
    ret

ids_back:                   ; first first: an id lands at or before its record
    ld de,0
back_one:
    call record
    push hl
    ld h,d
    ld l,e
    add hl,hl
    add hl,hl
    call list_base
    add hl,bc
    ld b,h
    ld c,l
    pop hl
    push de
    ld d,4
back_byte:
    ld a,[hl+]
    ld [bc],a
    inc bc
    dec d
    jr nz,back_byte
    pop de
    inc de
    ld a,[$bc9c]
    cp e
    jr nz,back_one
    ld a,[$bc9d]
    cp d
    jr nz,back_one
    ret

vwait:                      ; until video memory is writable
    ldh a,[$41]
    and 2
    jr nz,vwait
    ret
header:                     ; "<parent>  <folder>" over the stock page number
    cp 5
    ret nc                  ; inside a version
    ld hl,$c145             ; blank row 0, highlighted: the stock fill leaves it, and
    ld a,$a0                ; the letters under it showed between the two names
    ld b,20
blank_top:
    ld [hl+],a
    dec b
    jr nz,blank_top
    ld hl,sp+6              ; the name buffer, past our return address
    ld d,h
    ld e,l
    push de
    ld a,[$bc86]
    cp 4
    jr z,game_line
    sub 2
    ld b,5
    ld c,0
    call part
    pop de
    ld a,[$bc86]
    dec a
    ld b,14
    ld c,6
    jp part
game_line:
    pop de
    ld a,3
    ld b,20
    ld c,0
    jp part

; The wait for a button pauses once a frame; while it does, the colours are rewritten.
unmark:                     ; forget the line colours
    ld c,3
    jr far
frame:                      ; in place of the wait routine's wait for vertical blank
    ld c,8
far:                        ; c = which: run the code in part 8 of the menu file
    ld a,[$bc8d]           ; bc00 up is swapped out with the rest: pass the count in b
    ld b,a
    ld a,[$bd08]
    push af
    ld a,8
    ld [$bd08],a
    call bank8
    pop af
    ld [$bd08],a
    ret

piece7:
; ---------------------------------------------------------------- the spinner
; A ring of dots, turned once per card read, so any wait shows movement. d690 = 0 off,
; else the step. Dots are tiles $7d-$7f of VRAM bank 1 (white, light, dim), palette 2.
on_read:                    ; in front of the OS's sector read
    push af
    push bc
    push de
    push hl
    ld a,[$d690]
    or a
    call nz,turn
    pop hl
    pop de
    pop bc
    pop af
    add sp,$fc              ; the two instructions the jump replaced
    ld b,0
    jp $28e5
turn:
    ldh a,[$4f]
    ld c,a
    inc a
    ret z                   ; original Game Boy
    push bc
    ld hl,$d690
    inc [hl]
    ld a,$90                ; palette 2, stepping
    ld hl,dim
    call set_palette
    ld a,1
    ldh [$4f],a
    ld hl,$87d0             ; the three dot tiles
    ld bc,$00ff             ; plane bits: tile $7d low, $7e high, $7f both
    call dot_tile
    ld bc,$ff00
    call dot_tile
    ld bc,$ffff
    call dot_tile
    jp ring
dot_tile:                   ; b and c: whether the high and low planes carry the dot
    ld de,shape
    ld a,8
dot_row:
    push af
    ld a,[de]
    and c
    call put
    ld a,[de]
    and b
    call put
    inc de
    pop af
    dec a
    jr nz,dot_row
    ret
put:
    push af
    call vwait
    pop af
    ld [hl+],a
    ret
start_screen:                     ; a black screen, the name, and the ring turning
    ld hl,$c145
    ld bc,360
wipe:
    ld a,$20
    ld [hl+],a
    dec bc
    ld a,b
    or c
    jr nz,wipe
    ld c,7
    call far                ; the name and credit, written from part 8
    xor a
    ld [$d691],a
    ld [$d692],a
    inc a
    ld [$d690],a
    call unmark
    jp white_name
power_on:                   ; in place of mounting the card: show the start screen first
    call start_screen
    ld hl,$0236
    call os_flush
    jp $2efa
os_flush:
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    jp hl
piece8:
ring:                       ; ages 0 white, 1-2 light, the rest dim
    ld hl,places
    ld b,0
ring_dot:
    ld a,[$d690]
    sub b
    and 7
    ld c,$7d
    jr z,aged
    inc c
    cp 3
    jr c,aged
    inc c
aged:
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld d,a                  ; de = place in the map
    push hl
    ld a,1
    ldh [$4f],a
    call vwait
    ld a,$0a                ; bank 1 tile, palette 2
    ld [de],a
    xor a
    ldh [$4f],a
    call vwait
    ld a,c
    ld [de],a
    pop hl
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld d,a                  ; the same place in the text buffer
    ld a,c
    ld [de],a
    inc b
    ld a,b
    cp 8
    jr nz,ring_dot
    pop bc
    ld a,c
    ldh [$4f],a
    ret
places:                     ; map address, text buffer address
    db $c9,$98,$c6,$c1
    db $ca,$98,$c7,$c1
    db $eb,$98,$dc,$c1
    db $0b,$99,$f0,$c1
    db $2a,$99,$03,$c2
    db $29,$99,$02,$c2
    db $08,$99,$ed,$c1
    db $e8,$98,$d9,$c1


set_colours:                ; 8 bytes at hl into palette 3
    ld a,$98
set_palette:
    ldh [$68],a
    ld b,8
set_colour:
    call vwait
    ld a,[hl+]
    ldh [$69],a
    dec b
    jr nz,set_colour
    ret
end_spin:                   ; a = 0: a picture covers the ring; else blank its place
    ld c,a
    ld a,[$d690]
    or a
    ret z
    xor a
    ld [$d690],a
    or c
    ret z
    jp plain_centre
white_end:                  ; the name's nine places take palette 7
    ld b,9
white_place:
    ld [hl+],a
    dec b
    jr nz,white_place
    xor a
    ldh [$4f],a
    ret
shape:
    db $00,$18,$3c,$7e,$7e,$3c,$18,$00
dim:
    db 0,0,$ff,$7f,$94,$52,$08,$21
piece10:
white_name:                 ; "Amoleo OS" in white, not the menu's green: palette 7, which
    ldh a,[$4f]             ; every picture loads for itself; returns a = 0
    inc a
    ret z                   ; original Game Boy
    ld a,$ba                ; colours 1-3, stepping
    ldh [$68],a
    ld b,6
white_byte:
    call vwait
    ld a,$ff
    ldh [$69],a
    dec b
    jr nz,white_byte
    ld a,1
    ldh [$4f],a
    ld hl,$9885
    call vwait
    ld a,7
    jp white_end
piece11:
four:
    ld [hl+],a
    inc a
    ld [hl+],a
    inc a
    ld [hl+],a
    inc a
    ld [hl+],a
    inc a
    ret
sliding:                    ; e = the button; nz when it starts a slide
    ld a,[$bcb4]
    cp 3
    jr nz,no_slide
    ld a,e
    and $30
    ret z
    and $10
    ld a,1
    jr nz,this_way
    ld a,2
this_way:
    ld [$d692],a            ; 1 to the next game, $ff to the one before
    or a
    ret
no_slide:
    xor a
    ret

incoming:                   ; b = first column: the new picture into the other map
    ld de,$9c40             ; row 2
place:
    ld a,$80
    ld [$d693],a
    ld hl,attrs
in_row:
    ld c,0
in_col:
    push de
    ld a,b
    add c
    and 31
    or e
    ld e,a
    call in_cell
    pop de
    inc c
    ld a,c
    cp 10
    jr nz,in_col
    ld a,e
    add 32
    ld e,a
    ld a,d
    adc 0
    ld d,a
    ld a,[$d693]
    cp $ee                  ; all 110 cells placed
    jr nz,in_row
    ret
piece12:
in_cell:
    ld a,1
    ldh [$4f],a
    call vwait
    ld a,[hl+]
    ld [de],a
    xor a
    ldh [$4f],a
    call vwait
    ld a,[$d693]
    ld [de],a
    inc a
    ld [$d693],a
    ret

other_map:                  ; 9C00 = the screen as it is, both banks, rows 0-17
    ld a,1
    call copy_map
    xor a
copy_map:
    ldh [$4f],a
    ld hl,$9800
    ld de,$9c00
map_byte:
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    ld a,h
    cp $9a
    jr nz,map_byte
    ld a,l
    cp $40
    jr nz,map_byte
    ret
nth:                        ; hl = the a'th id in the folder's list
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld a,[$bc94]
    add l
    ld l,a
    ld a,[$bc95]
    adc h
    ld h,a
    ret
piece14:
old_grey:                   ; the showing picture turns grey, the neighbours go
    call clear_sides
    ld hl,greys             ; palette 3 again: the old picture uses it
    call set_colours
    ld hl,$9000             ; columns 6-9, 4, 0-3, 5 -> tiles 00, 58, 2c, 63
    ld de,$8000
    ld bc,704
    call across
    ld hl,$92c0
    ld de,$8580
    ld bc,176
    call across
    ld hl,$9400
    ld de,$82c0
    ld bc,704
    call across
    ld hl,$96c0
    ld de,$8630
    ld bc,176
    call across
    call grey_cells
    ld a,1
    ldh [$4f],a
    ld hl,$9845
    ld d,22
    ld a,$0b
    call box
    xor a
    ldh [$4f],a
    jp flush

grey_cells:                 ; the picture's cells -> the grey tiles
    ld hl,$c145+45
    ld de,$2c00             ; d: columns 0-3, e: columns 6-9
    ld bc,$5863             ; b: column 4, c: column 5
cells_row:
    ld a,d
    call four
    ld d,a
    ld a,b
    ld [hl+],a
    inc b
    ld a,c
    ld [hl+],a
    inc c
    ld a,e
    call four
    ld e,a
    ld a,l
    add 10
    ld l,a
    ld a,h
    adc 0
    ld h,a
    ld a,c
    cp $6e
    jr nz,cells_row
    ret
across:                     ; bc bytes from bank 0 at hl to bank 1 at de
    xor a
    ldh [$4f],a
    call vwait
    ld a,[hl+]
    push af
    ld a,1
    ldh [$4f],a
    call vwait
    pop af
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,across
    ret
box:                        ; a over the picture's 10 x 11 cells from hl
    ld e,a
    ld b,11
box_row:
    ld c,10
box_cell:
    call vwait
    ld a,e
    ld [hl+],a
    dec c
    jr nz,box_cell
    ld a,l
    add d
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,box_row
    ret

; ---------------------------------------------------------------- part 8 of the file
; Blank space at A768 of another 8 KB part, reached through `far`. Nothing here may touch
; bc00-bcff, which belongs to whichever part is mapped. Line colours are at D200: 32 bytes
; of the top state, 88 palettes (one a line, palettes 4-7 in turn), 4 averages, a mark.
; The list of games (c6f3, 4 bytes each) shares that memory, so none of this is used, and
; D500 is never written, in a folder of 512 or more.
piece15:
bank8:
    ld a,b
    ld [many],a
    ld a,c
    or a
    jp z,paint
    dec a
    jp z,load_lines
    dec a
    jp z,slide_rows
    dec a
    jr nz,more
    call roomy
    ret nc
    xor a
    ld [$d500],a
    ldh a,[$4f]
    inc a
    jp z,grey_gone
    ret
more:
    dec a
    jp z,combo              ; 4
    dec a
    jp z,offer              ; 5
    dec a
    jp z,view_run           ; 6
    dec a
    jr z,credits
    dec a
    ret nz
; A magenta pixel in the top right corner while the line colours are switched off: sprite
; 39, showing tile $7f of bank 0, which no picture uses. Color only.
dot:                        ; 8: once a frame while a button is waited for
    ld a,[static]
    or a
    jr z,dot_paint
    ldh a,[$4f]
    inc a
    jr z,dot_paint          ; an original Game Boy has no line colours
    call $09c1              ; the vertical blank: everything here may be written
    jr mark
dot_paint:
    call mark
    ld a,[$d500]           ; the mark that ends a file's line colours
    cp $53
    jp z,paint
    jp $09c1
marked_frame:               ; a viewer's frame, which ends in the vertical blank
    call view_frame
mark:                       ; show or hide the dot
    ldh a,[$4f]
    ld b,a
    inc a
    ret z
    ld a,[static]
    or a
    jr nz,mark_on
    ldh a,[$40]
    and $fd
    ldh [$40],a
    ret
mark_on:
    xor a
    ldh [$4f],a
    ld a,$80
    ld [$87f0],a            ; the tile's top left pixel, colour 3
    ld [$87f1],a
    ld a,b
    ldh [$4f],a
    ld a,$be                ; sprite palette 7, colour 3, stepping
    ldh [$6a],a
    ld a,$1f
    ldh [$6b],a
    ld a,$7c
    ldh [$6b],a
    ld hl,$fe9c
    ld a,16                 ; the screen's top line
    ld [hl+],a
    ld a,167                ; its right-hand column
    ld [hl+],a
    ld a,$7f
    ld [hl+],a
    ld [hl],7
    ldh a,[$40]
    or 2                    ; sprites on
    ldh [$40],a
    ret
credits:                    ; 7: the start screen's words
    ld hl,name_word
    ld de,$c145+85          ; row 4
    ld b,9
    call copy_b
    ld de,$c145+244         ; row 12
    ld b,11
    call copy_b
    ld de,$c145+263         ; row 13
    ld b,13
    jp copy_b
name_word:
    db "Amoleo OS"
    db "Inspired by"
    db "slot. advance"
combo:                      ; e = the buttons; a lone Select waits to see what follows
    ld a,e
    cp 4
    ret nz
held:
    push de
    call paint              ; one frame, with the colours kept up
    pop de
    call pad
    bit 3,a
    jr nz,switch
    bit 2,a
    jr nz,held
    ret                     ; Select let go on its own: e is still Select
switch:
    ld a,[static]
    xor 1
    ld [static],a
    call roomy
    jr nc,let_go
    ld a,[$d500]
    cp $53
    jr nz,let_go
    call vblank_line
    ld hl,$d4e0             ; the whole-picture palettes (painting puts the lines back)
    call four_palettes
let_go:
    call vblank_line
    call pad
    or a
    jr nz,let_go
    ld e,0
    ret
pad:                        ; a = A, B, Select, Start held (bits 0-3)
    ld a,$10
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    cpl
    and $0f
    ld b,a
    ld a,$30
    ldh [$00],a
    ld a,b
    ret
static:
    db 0                    ; 1 = the line colours are switched off
roomy:                      ; carry when the list leaves D200-D5FF alone
    ld a,[many]
    cp 2
    ret
many:
    db 0                    ; the folder's count / 256, as part 4 has it
lines_on:                   ; z when there are line colours to show
    call roomy
    jr nc,lines_off
    ld a,[static]
    or a
    ret nz
    ld a,[$d500]
    cp $53
    ret
lines_off:
    or 1
    ret

load_lines:                 ; the next two sectors of the open art file -> D200
    ldh a,[$4f]
    inc a
    jp z,grey_ready         ; an original Game Boy has its picture by now
    call roomy
    ret nc
    xor a
    ld [$d500],a
    ld de,$d200
    call read_one
    ret nz
    ld de,$d400
    call read_one
    ret nz
    ret
read_one:                   ; de = buffer; z when read
    ld a,1
    push af
    inc sp
    ld hl,1
    push hl
    push de
    ld hl,$024a
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    call go_hl
    add sp,5
    ld a,e
    or a
    ret
go_hl:
    jp hl

paint:                      ; one frame's colours, ending a little below the picture
    ldh a,[$4f]
    inc a
    jp z,grey_paint
    call lines_on
    jp nz,$09c1
    xor a
    ldh [$0f],a
paint_blank:
    ldh a,[$0f]
    and 1
    jr z,paint_blank
    call top_colours
    ld hl,$d220
    ld b,92
    ld e,$a0
paint_wait:
    ldh a,[$44]
    cp 15
    jr nz,paint_wait
    jp stream

; The cartridge on an original Game Boy, in the four greys: the middle one only. Its tiles
; are the file's greys where they were loaded, from 9000, which the screen can only number
; while the menu's lettering is not wanted: so the numbering changes for the picture's rows
; in every frame, with the palette. d43c is $5a when a picture waits to be put up and $a5
; once it is; d500 has the mark that gets the wait routine to come here.
grey_ready:
    ld a,1
    ld [$d692],a            ; art_show is for the coloured tiles: not wanted
    call roomy
    ret nc
    ld a,$5a
    ld [$d43c],a
    ld a,$53
    ld [$d500],a
    ret
grey_paint:
    call roomy
    jp nc,$09c1
    ld a,[$d43c]
    cp $5a
    call z,grey_place
    cp $a5
    jp nz,$09c1
    ldh a,[$47]
    ld e,a
picture_top:
    ldh a,[$44]
    cp 14                   ; a line early is as good: the row above is spaces
    jr nz,picture_top
    call hblank_next
    ldh a,[$40]
    and $ef
    ldh [$40],a
    ld a,$1b                ; the file's 0 is black and 3 the lightest
    ldh [$47],a
picture_foot:
    ldh a,[$44]
    cp 103
    jr nz,picture_foot
    call hblank_next
    ldh a,[$40]
    or $10
    ldh [$40],a
    ld a,e
    ldh [$47],a
    jp $09c1
grey_place:                 ; returns a = $a5
    ld hl,$9200             ; tile $20 is the space: the picture's own moves to $7f
    ld de,$97f0
    ld b,16
blank_tile_row:
    call vwait
    ld a,[hl]
    ld c,a
    call vwait
    ld a,c
    ld [de],a
    inc de
    call vwait
    ld a,$ff                ; and the space is white
    ld [hl+],a
    dec b
    jr nz,blank_tile_row
    ld hl,$c145+45          ; row 2, column 5, in the text and on the screen
    ld de,$9845
    ld b,0
grey_line:
    ld c,0
grey_one:                   ; columns 0-3 from $40, 4 from $2c, 5 from $6c, 6-9 from 0
    ld a,c
    cp 4
    jr c,left_four
    jr z,fifth
    cp 5
    jr z,sixth
    ld a,b
    add a
    add a
    add c
    sub 6
    jr numbered_one
left_four:
    ld a,b
    add a
    add a
    add c
    add $40
    jr numbered_one
fifth:
    ld a,b
    add $2c
    jr numbered_one
sixth:
    ld a,b
    add $6c
numbered_one:
    cp $20
    jr nz,its_own
    ld a,$7f
its_own:
    ld [hl+],a
    push af
    call vwait
    pop af
    ld [de],a
    inc de
    inc c
    ld a,c
    cp 10
    jr nz,grey_one
    call next_line
    inc b
    ld a,b
    cp 11
    jr nz,grey_line
    ld a,$a5
    ld [$d43c],a
    ret
next_line:                  ; from a row's end to the next row's start, in both
    ld a,l
    add 10
    ld l,a
    ld a,h
    adc 0
    ld h,a
    ld a,e
    add 22
    ld e,a
    ld a,d
    adc 0
    ld d,a
    ret
grey_gone:                  ; spaces where the picture was
    ld a,[$d43c]
    cp $a5
    ld a,0
    ld [$d43c],a
    ret nz
    ld hl,$c145+45
    ld de,$9845
    ld b,11
gone_line:
    ld c,10
gone_one:
    ld a,$20
    ld [hl+],a
    call vwait
    ld a,$20
    ld [de],a
    inc de
    dec c
    jr nz,gone_one
    call next_line
    dec b
    jr nz,gone_line
    ret
top_colours:                ; all four palettes, during vertical blank
    ld hl,$d200
four_palettes:              ; hl = 32 bytes
    ld a,$a0
    ldh [$68],a
    ld b,32
top_byte:
    ld a,[hl+]
    ldh [$69],a
    dec b
    jr nz,top_byte
    ret

stream:                     ; hl = palettes, e = first one's index, b = lines
    ld a,e
    ldh [$68],a
drawing:
    ldh a,[$41]
    and 3
    cp 3
    jr nz,drawing
blanking:
    ldh a,[$41]
    and 3
    jr nz,blanking
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,e
    add 8
    cp $c0
    jr nz,same_round
    ld a,$a0
same_round:
    ld e,a
    dec b
    jr nz,stream
    ret

slide_rows:                 ; rows 2-12 slide 88 pixels, the text above and below stays
    ld a,[$d692]
    cp 1
    ld c,8
    jr z,scrolling
    ld c,$f8
scrolling:
    ld d,0
    ld b,11
scroll_frame:
    ld a,d
    add c
    ld d,a
    push bc
    push de
    call vblank_line
    call lines_on
    call z,top_colours
    pop de
top_line:
    ldh a,[$44]
    cp 15
    jr nz,top_line
top_blank:
    ldh a,[$41]
    and 3
    jr nz,top_blank
    ld a,d
    ldh [$43],a
    call lines_on
    jr nz,unpainted
    push de
    ld hl,$d228             ; line 16 is in the top state already
    ld b,87
    ld e,$a8
    call stream
    pop de
unpainted:
    ldh a,[$44]
    cp 104
    jr nz,unpainted
    xor a
    ldh [$43],a
    pop bc
    dec b
    jr nz,scroll_frame
    call vblank_line
    ldh a,[$40]
    and $f7                 ; back to the real screen, which now matches
    ldh [$40],a
    call lines_on
    ret nz
    ld hl,$d4e0             ; the whole-picture palettes, while the neighbours load
    jp four_palettes
vblank_line:
    ldh a,[$44]
    cp 144
    jr nz,vblank_line
    ret

; ---------------------------------------------------------------- the box viewer
; "View box art" in a game's Select menu. Each view is a ready-made screen from the card
; (see make_x7_box.py): whole faces, moved between with the d-pad, and for the front and
; back a 5 by 5 grid of zoomed screens. It is drawn in the other map, so the menu's own
; screen waits underneath. On the cart, part 8 cannot see bc00-bcff (the browser's
; variables are swapped out with part 4), so this works from a copy at d5e0, and the OS's
; file calls run with part 4 mapped, as they do for the cartridge art. Both are done by
; a few bytes that run from work memory, where no part switch can reach them.
; Working memory, all inside the D200 block that `roomy` guards:
; d200 sector, d400 path, d430 face, d431 zoom, d432 column, d433 row, d434 screen being
; built, d440 the OS's file, d530 guard's copy, d550 the view's palettes, d590 the menu's.
offer:                      ; c = 5, from the launch menu: hl = its window, kept
    xor a
    ld [$d690],a
    call roomy
    ret nc
    push hl
    call hash_game
    jr nz,no_offer
    call open_box
    ld a,0
    jr z,box_known
    inc a
box_known:
    ld [$d438],a            ; 1: line 4, if there is one, is the manual's
    call man_rows           ; nz when the game has no manual
    ld a,0
    jr nz,manual_known
    inc a
manual_known:
    ld [$d439],a
    ld b,a
    ld a,[$d438]
    or a
    jr z,some_line
    ld a,b
    or a
    jr z,no_offer
some_line:
    ld hl,sp+10             ; past hl, far's two words and game_menu's two returns
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld de,$d620             ; the stock title and four lines,
    ld b,10
    call copy_b
    ld a,[$d438]            ; ours, and the end
    or a
    jr nz,no_box_line
    ld a,$30
    ld [de],a
    inc de
    ld a,$d6
    ld [de],a
    inc de
no_box_line:
    ld a,[$d439]
    or a
    jr z,no_manual_line
    ld a,$12
    ld [de],a
    inc de
    ld a,$d6
    ld [de],a
    inc de
no_manual_line:
    xor a
    ld [de],a
    inc de
    ld [de],a
    ld hl,box_line
    ld de,$d630
    ld b,13
    call copy_b
    ld hl,man_line
    ld de,$d612
    ld b,12
    call copy_b
    ld hl,sp+10
    ld a,$20
    ld [hl+],a
    ld [hl],$d6
    ld de,picked
    ld hl,sp+8
    ld [hl],e
    inc hl
    ld [hl],d
no_offer:
    pop hl
    ret

view_run:                   ; c = 6: a line past the stock four was picked, e = which
    ld a,e
    sub 4
    cp 2
    ret nc
    ld hl,$d438
    add [hl]                ; 0 the box, 1 the manual
    ld [$d439],a
    call hash_game
    ret nz
    ld a,4                  ; the zoom grid's last column and row; a manual's are its own
    ld [$d5ba],a
    ld [$d5bb],a
    xor a
    ld [$d5bc],a            ; the first page
    ld [$d432],a
    ld [$d433],a
    ld a,[$d439]
    or a
    jr z,box_grid
    call man_rows
    ret nz
    ld a,2
    ld [$d5ba],a
box_grid:
    xor a
    ld [$d436],a
    ld [$d437],a
    ld [$d500],a
    ld [$d430],a
    ld [$d431],a
    ld [$d5b0],a
    ld [$d5b1],a
    ld [$d5b2],a
    ldh a,[$4f]
    inc a
    jr z,grey_view          ; original Game Boy
    call vblank_line
    ld hl,$d590
    ld c,0
save_pal:
    ld a,c
    ldh [$68],a
    ldh a,[$69]
    ld [hl+],a
    inc c
    ld a,c
    cp 32
    jr nz,save_pal
    ld hl,$8800             ; the menu's lettering 80-ff, kept at 9000 where only the
    ld de,$9000             ; cartridge greys live, and those are loaded at every draw
    call font_copy
    jr first_view
grey_view:
    ldh a,[$47]
    ld [$d43b],a
    ld a,2
    ld [$d5b2],a            ; flat faces only: left and right go from face to face
first_view:
    call show_view
    jp nz,view_exit
view_loop:
    call wait_press         ; a = A, B, Select, Start, Right, Left, Up, Down
    ld c,a
    bit 2,c
    jr z,not_switch
    bit 3,c
    jr nz,flip_lines
    ld a,c                  ; what was already held counts too
    jr held_now
select_held:                ; Select+Start switches the line colours here too
    call view_frame
    call buttons
held_now:
    bit 3,a
    jr nz,flip_lines
    ld c,a
    and $30
    jr z,no_page
    ld a,[$d439]
    or a
    jp nz,man_turn
no_page:
    ld a,c
    bit 2,a
    jr nz,select_held
    jp view_loop
flip_lines:
    ldh a,[$4f]
    inc a
    jp z,view_loop          ; an original Game Boy has none
    ld a,[static]
    xor 1
    ld [static],a
    xor a
    ld [$d5b0],a            ; back to the flat face,
    ld [$d5b2],a            ; and the other turning data next time
    jp redraw
not_switch:
    ld a,[$d431]
    or a
    jp nz,zoomed
    bit 1,c
    jp nz,view_exit
    ld a,[$d439]
    or a
    jr z,box_whole
    bit 0,c
    jp nz,zoom_in
    jp man_turn
box_whole:
    bit 0,c
    jr z,turning
    ld a,[$d5b0]
    or a
    jp nz,view_loop         ; nothing to zoom at an angle
    ld a,[$d430]
    or a
    jr z,zoom_in
    cp 2
    jp nz,view_loop
zoom_in:
    ld a,1
    ld [$d431],a
    xor a
    ld [$d432],a
    ld [$d433],a
    jp redraw
turning:                    ; faces: 0 front, 1 right, 2 back, 3 left, 4 top, 5 underside
    bit 4,c
    jp nz,right_turn
    bit 5,c
    jp nz,left_turn
    ld a,[$d430]
    ld b,a
    bit 6,c
    jr z,not_upward
    ld a,b
    cp 5
    ld a,4
    jr nz,turned
    xor a
    jr turned
not_upward:
    bit 7,c
    jp z,view_loop
    ld a,b
    cp 4
    ld a,5
    jr nz,turned
    xor a
turned:
    ld [$d430],a
    xor a
    ld [$d5b0],a
    jp redraw
zoomed:
    ld a,c
    and 3
    jr z,panning
    xor a
    ld [$d431],a
    jp redraw
panning:
    ld hl,$d432
    bit 4,c
    jr z,pan_left
    ld a,[$d5ba]
    cp [hl]
    jp z,view_loop
    inc [hl]
    jp redraw
pan_left:
    bit 5,c
    jr z,pan_up
    ld a,[hl]
    or a
    jp z,view_loop
    dec [hl]
    jp redraw
pan_up:
    inc hl
    bit 6,c
    jr z,pan_down
    ld a,[hl]
    or a
    jp z,view_loop
    dec [hl]
    jp redraw
pan_down:
    bit 7,c
    jp z,view_loop
    ld a,[$d5bb]
    cp [hl]
    jp z,view_loop
    inc [hl]
redraw:
    call show_view
    jp view_loop

view_exit:                  ; the launch menu closes next, and the shelf is drawn again
    ldh a,[$4f]
    inc a
    jp z,grey_exit
    call black_all
    xor a
    ldh [$43],a
    call vblank_line
    ldh a,[$40]
    and $f7
    ldh [$40],a
    ld hl,$9000             ; the lettering back
    ld de,$8800
    call font_copy
    call vblank_line
    ld hl,$d590
    ld a,$80
    ld b,32
    call put_pal
shelf_again:
    ld a,[$d610]
    or a
    ret z
    ld a,1                  ; not 3: no slide, and the neighbours get cleared
    ld [$d610],a
    jp mirror_out

grey_white:                 ; nothing to see while tiles change under the screen
    ldh a,[$4f]
    inc a
    ret nz
    xor a
    ldh [$47],a
    ret
grey_exit:                  ; put back what the screens were loaded over: blank tiles and
    call grey_white         ; the lettering, made from the ROM as the menu makes it
    ldh a,[$40]
    or $10
    and $f7
    ldh [$40],a
    ld hl,$8000
    call blank_tiles
    ld c,0
    call letters_in         ; 8200
    call blank_tiles
    ld c,$ff
    call letters_in         ; 8a00
    ld b,4                  ; 9000-97ff
grey_blanks:
    call blank_tiles
    dec b
    jr nz,grey_blanks
    ld a,[$d43b]
    ldh [$47],a
    jr shelf_again
blank_tiles:                ; 512 bytes from hl
    push bc
    ld bc,512
blank_byte:
    call vwait
    xor a
    ld [hl+],a
    dec bc
    ld a,b
    or c
    jr nz,blank_byte
    pop bc
    ret
letters_in:                 ; 96 characters from 7d00 to hl, c their other plane
    ld de,$7d00
letter_row:
    call vwait
    ld a,[de]
    ld [hl+],a
    call vwait
    ld a,c
    ld [hl+],a
    inc de
    ld a,d
    cp $80
    jr nz,letter_row
    ret

; An original Game Boy's screen is 360 tiles, more than one way of numbering them reaches:
; the top 9 rows count from 8000 and the rest, from line 72, from 9000.
grey_box:                   ; the file is the 360 tiles as they go to 8000-8e7f, 9000-97ff
    ld de,$8000
    ld c,12
grey_sector:
    push bc
    push de
    ld de,$d200
    call read_one
    pop de
    pop bc
    ret nz
    ld hl,$d200
    push bc
    ld bc,512
grey_byte:
    ld a,d
    cp $98
    jr z,grey_filled        ; the rest of the last sector is padding
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    ld a,d
    cp $8e
    jr nz,grey_next
    ld a,e
    cp $80
    jr nz,grey_next
    ld de,$9000
grey_next:
    dec bc
    ld a,b
    or c
    jr nz,grey_byte
grey_filled:
    pop bc
    dec c
    jr nz,grey_sector
    ld hl,$9c00             ; numbers 0-231, then 0-127
    ld e,0
    ld b,18
grey_row:
    ld c,20
grey_cell:
    call vwait
    ld a,e
    ld [hl+],a
    inc e
    ld a,e
    cp 232
    jr nz,grey_numbered
    ld e,0
grey_numbered:
    dec c
    jr nz,grey_cell
    ld a,l
    add 12
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,grey_row
    xor a
    ldh [$42],a
    ldh [$43],a
    call vblank_line
    ldh a,[$40]
    or $08
    ldh [$40],a
    ld a,$e4
    ldh [$47],a
    ld a,3
    ld [$d437],a
    xor a
    ret
grey_frame:                 ; one frame, changing the numbering at line 72
    ldh a,[$44]
    cp 71
    jr nz,grey_frame
    call hblank_next
    ldh a,[$40]
    and $ef
    ldh [$40],a
    call vblank_line
    ldh a,[$40]
    or $10
    ldh [$40],a
    ret
font_copy:                  ; 2 KB of bank 0 video memory from hl to de
    xor a
    ldh [$4f],a
    ld bc,2048
font_byte:
    call vwait
    ld a,[hl+]
    push af
    call vwait
    pop af
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,font_byte
    ret
put_pal:                    ; a = first index, b = bytes, from hl
    ldh [$68],a
put_byte:
    ld a,[hl+]
    ldh [$69],a
    dec b
    jr nz,put_byte
    ret
black_all:
    call vblank_line
    ld a,$80
    ldh [$68],a
    ld b,64
black_byte:
    xor a
    ldh [$69],a
    dec b
    jr nz,black_byte
    ret

wait_press:                 ; all buttons up, then one down; a = what is held
    call marked_frame
    call buttons
    or a
    jr nz,wait_press
pressed:
    call marked_frame
    call buttons
    or a
    jr z,pressed
    ret
view_frame:                 ; one frame; a flat face has a palette rewritten on each line
    ld a,[$d437]
    or a
    jp z,vblank_line
    cp 3
    jp z,grey_frame
    cp 2
    jr nz,flat_frame
turned_frame:
    call turn_poll
    ldh a,[$44]
    cp 144
    jr nz,turned_frame
    ret
flat_frame:
    call vblank_line
    ld hl,$d550             ; the colours at the top
    ld a,$80
    ld b,64
    call put_pal
    ld a,$88                ; line 1 rewrites palette 1, and round the eight from there
    ldh [$68],a
line_top:
    ldh a,[$44]
    or a
    jr nz,line_top
    ld c,3                  ; 48 lines to each of work RAM banks 3 to 5, above the turning
line_bank:                  ; columns: no stack while one of those is mapped
    ld a,c
    ldh [$70],a
    ld hl,$de00
    ld b,48
    cp 5
    jr nz,line_draw
    dec b                   ; line 143 is the last
line_draw:
    ldh a,[$41]
    and 3
    cp 3
    jr nz,line_draw
line_blank:
    ldh a,[$41]
    and 3
    jr nz,line_blank
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    dec b
    jr nz,line_draw
    inc c
    ld a,c
    cp 6
    jr nz,line_bank
    ld a,1
    ldh [$70],a
    ret
buttons:
    ld a,$20
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    cpl
    and $0f
    swap a
    ld c,a
    ld a,$10
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    ldh a,[$00]
    cpl
    and $0f
    or c
    ld c,a
    ld a,$30
    ldh [$00],a
    ld a,c
    ret

hash_game:                  ; z when in a game's folder, its name's hash at d60c-d60f
    call mirror_in
    ld a,[$d5e2]            ; depth 4 is the game's folder, 5 a version's
    sub 4
    cp 2
    jr c,in_a_game
    or 1
    ret
in_a_game:
    ld hl,$d608             ; the game folder's own id (bcac)
    ld de,$d200
    push de
    ld e,[hl]
    inc hl
    ld d,[hl]
    inc hl
    ld c,[hl]
    inc hl
    ld b,[hl]
    push bc
    push de
    ld hl,$024e
    call os4
    add sp,6
    ld a,e
    or a
    ret nz
    ld hl,from_start        ; it writes the hash among the browser's variables
    call aim
    ld de,$d200
    call $d5c0
    call mirror_in
    xor a
    ld [$d430],a
    ld [$d431],a
    ret

os4:                        ; call the OS table's entry at hl with part 4 mapped; args as usual
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld a,l
    ld [$d64f],a
    ld a,h
    ld [$d650],a
    jp $d640
on4_os:                     ; run from d640; keeps the OS's result in e
    db $d1                  ; pop de: where to return to
    db $7b,$ea,$60,$d6
    db $7a,$ea,$61,$d6
    db $3e,4,$ea,$08,$bd
    db $cd,0,0
    db $3e,8,$ea,$08,$bd
    db $21,$60,$d6,$2a,$66,$6f,$e9

mirror_in:                  ; bc84-bcb4 as part 4 has them, to d5e0
    ld hl,on4_os
    ld de,$d640
    ld b,29
    call copy_b
    ld hl,on4
    ld de,$d5c0
    ld b,14
    call copy_b
    ld hl,move
    call aim
    ld hl,$bc84
    ld de,$d5e0
    ld b,$31
    jp $d5c0
mirror_out:                 ; the selection and the side flags back again
    ld hl,move
    call aim
    ld hl,$d5e0
    ld de,$bc84
    ld b,2
    call $d5c0
    ld hl,$d610
    ld de,$bcb4
    ld b,1
    jp $d5c0
aim:                        ; hl = what the copy at d5c0 calls
    ld a,l
    ld [$d5c6],a
    ld a,h
    ld [$d5c7],a
    ret
on4:                        ; run from d5c0: call that with part 4 mapped, then part 8 again
    db $3e,4                ; ld a,4
    db $ea,$08,$bd          ; ld [$bd08],a
    db $cd,0,0              ; call
    db $3e,8                ; ld a,8
    db $ea,$08,$bd          ; ld [$bd08],a
    db $c9                  ; ret

show_view:                  ; the screen for d430-d433; nz when there is no such file
    xor a
    ld [$d437],a
    ld a,[$d439]
    or a
    jp nz,man_show
    call grey_white
    call open_box
    ret nz
    xor a
    ld [$d5b1],a            ; the turning screen's tiles are about to go
    ld a,1
    ld [$d436],a
    jp read_box
open_box:                   ; z when the file for d430-d433 is open
    call box_path
    ld hl,box_file
    ldh a,[$4f]
    inc a
    jr nz,colour_file
    ld hl,grey_file
colour_file:
    ld a,[static]
    or a
    jr z,named_file
    ldh a,[$4f]
    inc a
    jr z,named_file
    ld hl,steady_file
named_file:
    ld b,7
    call copy_b
    ld a,[$d430]
    ld c,a
    ld b,0
    ld hl,face_letters
    add hl,bc
    ld a,[hl]
    ld [de],a
    inc de
    ld a,[$d431]
    or a
    ld a,$5a                ; Z, the whole face (A to Y are the zoom grid)
    jr z,have_letter
    ld a,[$d433]
    ld c,a
    add a
    add a
    add c
    ld c,a
    ld a,[$d432]
    add c
    add $41
have_letter:
    ld [de],a
    inc de
    ld hl,box_end
    ld b,4
    call copy_b

open_file:                  ; open the file named at d400; z when open
    ld hl,$c2df             ; opening a file uses the list and the folder's state
    ld de,$d530
    ld b,20
    call copy_b
    ld hl,$c6f3
    ld de,$9000
    call park
    ld hl,0
    push hl
    ld hl,$d440
    push hl
    ld hl,$d400
    push hl
    ld hl,$0248
    call os4
    add sp,6
    ld a,e
    push af
    ld hl,$d530
    ld de,$c2df
    ld b,20
    call copy_b
    ld hl,$9000
    ld de,$c6f3
    call park
    pop af
    or a
    ret

read_box:
    ldh a,[$4f]
    inc a
    jp z,grey_box
    call black_all
    ld de,$d200
    call read_one
    ret nz
    ld hl,$d200
    ld de,$d550
    ld b,64
    call copy_b
    ld hl,$d240             ; 360 cells: tile number and attributes
    ld de,$9c00
    xor a
    ld [$d434],a            ; low byte of the tile's number
    ld c,0                  ; 1 from tile 256 on
map_row:
    ld b,20
map_cell:
    push hl
    ld hl,$d434
    ld a,c
    or a
    ld a,[hl]
    jr z,low_tile
    add $80                 ; tiles 256 on are bank 0's 80 on
low_tile:
    inc [hl]
    jr nz,same_bank
    inc c
same_bank:
    pop hl
    push af
    xor a
    ldh [$4f],a
    call vwait
    pop af
    ld [de],a
    ld a,1
    ldh [$4f],a
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,map_cell
    ld a,e
    add 12
    ld e,a
    jr nc,no_carry
    inc d
no_carry:
    ld a,d
    cp $9e                  ; 18 rows of 32 end at 9e40
    jr c,map_row
    ld a,e
    cp $40
    jr c,map_row
    ld hl,$8000             ; tiles 0-255, bank 1
    ld a,1
    ld c,8
    call tile_sectors
    ret nz
    ld hl,$8800             ; the rest, bank 0
    xor a
    ld c,4
    call tile_sectors
    ret nz
    ld a,[static]
    or a
    jr nz,no_lines          ; the plain picture's file ends here
    ld c,3                  ; then the palettes for lines 1 to 143, to banks 3 to 5
line_sector:
    push bc
    ld de,$d200
    call read_one
    pop bc
    ret nz
    ld de,$de00
    call across_banks
    inc c
    ld a,c
    cp 6
    jr nz,line_sector
no_lines:
    xor a
    ldh [$4f],a
    ldh [$42],a
    ldh [$43],a
    call vblank_line
    ld hl,$d550
    ld a,$80
    ld b,64
    call put_pal
    ldh a,[$40]
    or $08
    ldh [$40],a
    ld a,[static]
    xor 1                   ; 1 = paint its lines
    ld [$d437],a
    xor a
    ret

tile_sectors:               ; c sectors to hl in VRAM bank a; nz when a read fails
    ld b,a
tile_sector:
    push bc
    push hl
    ld de,$d200
    call read_one
    pop hl
    pop bc
    ret nz
    ld a,b
    ldh [$4f],a
    ld de,$d200
    push bc
    ld bc,512
tile_byte:
    call vwait
    ld a,[de]
    inc de
    ld [hl+],a
    dec bc
    ld a,b
    or c
    jr nz,tile_byte
    pop bc
    xor a
    ldh [$4f],a
    dec c
    jr nz,tile_sector
    ret

park:                       ; 4 bytes for each of the folder's entries, hl to de (bank 1)
    ld a,1
    ldh [$4f],a
    ld a,[$d5e8]
    ld c,a
    ld a,[$d5e9]
    ld b,a
    sla c
    rl b
    sla c
    rl b
park_byte:
    ld a,b
    or c
    jr z,parked
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    jr park_byte
parked:
    xor a
    ldh [$4f],a
    ret
copy_b:                     ; b bytes from hl to de
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,copy_b
    ret
nibble:                     ; low nibble of a -> [de+]
    and $0f
    cp 10
    jr c,nibble_digit
    add 7
nibble_digit:
    add $30
    ld [de],a
    inc de
    ret
box_dir:
    db "/SYSTEM/SLOT/BOXES/X7/"
box_file:
    db "/SCREEN"
grey_file:
    db "/SHADES"
box_end:
    db "BIN",0
steady_file:
    db "/STEADY"
flat_turn_file:
    db "/TURNFLATBIN",0
face_letters:
    db "FRBLTU"
box_line:
    db "View box art",0

box_path:                   ; /SYSTEM/SLOT/BOXES/X7/<hash> at d400; de = its end
    ld hl,box_dir
    ld de,$d400
    ld b,22
    call copy_b
    ld hl,$d60f
    ld b,4
box_hex:
    ld a,[hl-]
    ld c,a
    swap a
    call nibble
    ld a,c
    call nibble
    dec b
    jr nz,box_hex
    ret

; ---------------------------------------------------------------- the turning box
; Left and Right go round in 15 degree or so steps: each face flat (the screens above),
; then six angles to the next, worked out here from TURNDATA.BIN. The faces are held as
; columns in work RAM banks 2-7, which the menu never uses. Working memory: d5b0 step
; (0 flat), d5b1 turning screen set up, d5b2 faces loaded (1) or missing (2), d5b3 which
; half of the map shows, d5b4/5 loading counters, d620-2a this step's figures, d62b
; column, d62c left margin, d62d big face, d62e u, d630 height, d632 height mapped,
; d634 this column, d636 row count. c700 eight columns being drawn, c800 the
; face's column, c900 which of its rows goes on each line (the list, parked meanwhile).
right_turn:
    ld a,[$d430]
    cp 4
    jp nc,to_front
    ld a,[$d5b0]
    inc a
    cp 7
    jr c,angled
    ld a,[$d430]
    inc a
    and 3
    ld [$d430],a
    jp flat
left_turn:
    ld a,[$d430]
    cp 4
    jp nc,to_front
    ld a,[$d5b0]
    or a
    jr nz,step_less
    ld a,[$d430]
    add 3
    and 3
    ld [$d430],a
    ld a,6
    jr angled
step_less:
    dec a
    jp z,flat
angled:
    ld [$d5b0],a
    ld a,[$d5b2]
    or a
    call z,load_turn
    ld a,[$d5b2]
    dec a
    jr nz,no_turn
    call draw_step
    jp view_loop
no_turn:                    ; no TURNDATA.BIN: go from face to face
    ld a,[$d5b0]
    ld b,a
    ld a,[$d430]
    ld c,a
    ld a,b
    cp 1
    ld a,c
    jr nz,flat              ; was going left, q is already the face wanted
    inc a
    and 3
    ld [$d430],a
    jp flat
to_front:
    xor a
    ld [$d430],a
flat:
    xor a
    ld [$d5b0],a
    call show_view
    jp view_loop

load_turn:
    ld a,2
    ld [$d5b2],a
    call box_path
    ld hl,turn_file
    ld a,[static]
    or a
    jr z,turn_named
    ld hl,flat_turn_file
turn_named:
    ld b,13
    call copy_b
    call open_file
    ret nz
    ld de,$d200
    call read_one
    ret nz
    ld c,2                  ; the faces' palettes, 96 bytes each
    ld de,$de00
    call across_banks
    ld a,2
    ld [$d5b4],a
    ld de,$d000
fill_bank:
    ld a,7
    ld [$d5b5],a
fill_sector:
    push de
    ld de,$d200
    call read_one
    pop de
    ret nz
    ld hl,$d200
    call half_sector
    ld hl,$d300
    call half_sector
    ld hl,$d5b5
    dec [hl]
    jr nz,fill_sector
    ld de,$d000
    ld hl,$d5b4
    inc [hl]
    ld a,[hl]
    cp 8
    jr c,fill_bank
    ld a,1
    ld [$d5b2],a
    ret
across_banks:               ; 384 bytes at d200 (itself banked) to de in bank c, by way
    ld hl,$d200             ; of the text buffer
across_half:
    push de
    ld de,$c145
    ld b,192
    call copy_b
    pop de
    push hl
    ld hl,$c145
    ld b,192
    call bank_copy
    pop hl
    ld a,l
    cp $80                  ; both halves, to d380
    jr nz,across_half
    ret
half_sector:                ; 256 bytes at hl to de in the bank being filled
    push de
    ld de,$c145
    ld b,0
    call copy_b
    pop de
    ld a,[$d5b4]
    ld c,a
    ld hl,$c145
    ld b,0
bank_copy:                    ; b bytes from hl to de with work RAM bank c at d000
    ld a,c
    ldh [$70],a
banked:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,banked
    ld a,1
    ldh [$70],a
    ret

draw_step:
    ld a,[$d5b1]
    or a
    call z,set_up
    ld a,[$d430]
    and 1
    ld b,a
    add a
    add b
    add a                   ; 6 for the spine-first quarters
    ld b,a
    ld a,[$d5b0]
    dec a
    add b
    ld c,a
    add a
    add a
    add c
    add a
    add c                   ; 11 bytes a step
    ld c,a
    ld b,0
    ld hl,steps
    add hl,bc
    ld de,$d620
    ld b,11
    call copy_b
    ld a,[$d620]
    ld b,a
    ld a,[$d621]
    add b
    ld b,a
    ld a,96
    sub b
    rrca
    and $7c
    and $f8
    ld [$d62c],a
    xor a
    ld [$d62b],a
    ld [$d632],a
    ld hl,$c700             ; put aside what is in the way, list or not
    ld de,$9000
    call aside
eight:
    ld hl,$c700
    ld b,192
    xor a
wipe_eight:
    ld [hl+],a
    dec b
    jr nz,wipe_eight
one_column:
    call column
    ld hl,$d62b
    inc [hl]
    ld a,[hl]
    and 7
    jr nz,one_column
    call put_tiles
    call turn_poll
    call put_attrs
    call turn_poll
    ld a,[$d62b]
    cp 96
    jr c,eight
    ld hl,$9000
    ld de,$c700
    call aside

    ld a,[$d430]            ; the big face's six for rows 0-5 and six for rows 6-11,
    bit 0,a                 ; then the spine's two
    jr z,big_is_q
    inc a
    and 3
big_is_q:
    ld de,$c145             ; d550 and d200 are banked: by way of the text buffer
    ld bc,$6000
    call palettes_of
    ld a,[$d430]
    bit 0,a
    jr nz,thin_is_q
    inc a
    and 3
thin_is_q:
    ld bc,$1000
    call palettes_of
    call view_frame         ; to the foot of the screen, the old colours kept up
    ld hl,$c145             ; straight from the text buffer, while there is blanking
    ld a,$80
    ld b,48
    call put_pal
    ld hl,$c1a5
    ld a,$b0
    ld b,16
    call put_pal
    ld a,[$d5b3]
    xor 1
    ld [$d5b3],a
    rrca                    ; 0 or $80
    ldh [$43],a
    ld hl,$c145             ; then kept: rows 0-5 at d550, rows 6-11 at d200
    ld de,$d550
    ld b,48
    call copy_b
    ld de,$d200
    ld b,48
    call copy_b
    xor a
    ld [$d43a],a
    ld a,[static]
    or a
    ret nz
    ld a,2
    ld [$d437],a            ; from now the lower rows' palettes go in every frame
    ret
aside:                      ; 608 bytes from hl to de; one of them is video memory
    ld a,1
    ldh [$4f],a
    ld bc,608
aside_byte:
    ld a,c
    and 15
    call z,turn_poll
    call vwait
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,aside_byte
    xor a
    ldh [$4f],a
    ret
palettes_of:                ; b bytes of face a's palettes, from byte c of them, to de
    swap a                  ; 16 a
    ld l,a
    add a
    add l                   ; 48 a
    add a                   ; 96 a, carrying for face 3
    ld l,a
    ld a,$de
    adc 0
    ld h,a
    ld a,l
    add c
    ld l,a
    ld c,2
    jp bank_copy

; A turned box has twelve palettes down its big face and six places to put them, so rows
; 6-11 are written over rows 0-5 part way down each frame, and put back below the box.
; That has to carry on while the next step is drawn: the drawing calls this every few
; lines. d43a is how far this frame has got.
turn_poll:
    ld a,[$d437]
    cp 2
    ret nz
    push bc
    push de
    push hl
poll_again:
    ldh a,[$44]
    ld b,0                  ; line 120 to 39: rows 0-5
    cp 120
    jr nc,poll_due
    cp 40                   ; 40: palettes 0 and 1 are done with
    jr c,poll_due
    inc b
    cp 56                   ; 56: 2 and 3
    jr c,poll_due
    inc b
    cp 72                   ; 72: 4 and 5
    jr c,poll_due
    inc b
poll_due:
    ld a,[$d43a]
    cp b
    jr z,polled
    inc a
    and 3
    ld [$d43a],a
    jr z,put_back
    dec a
    swap a                  ; 16 bytes a time
    ld e,a
    ld d,0
    ld hl,$d200
    add hl,de
    or $80
    ld c,2
    jr poll_write
put_back:
    ld hl,$d550
    ld a,$80
    ld c,6
poll_write:
    ldh [$68],a
poll_palette:
    call hblank_next
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    ld a,[hl+]
    ldh [$69],a
    dec c
    jr nz,poll_palette
    jr poll_again
polled:
    pop hl
    pop de
    pop bc
    ret
hblank_next:                ; returns as a line's drawing ends, or at once below the screen
    ldh a,[$44]
    cp 143
    ret nc
    ldh a,[$41]
    and 3
    cp 3
    jr nz,hblank_next
drawn_yet:
    ldh a,[$41]
    and 3
    cp 3
    jr z,drawn_yet
    ret

column:                     ; add column d5cb to the eight at c700
    call turn_poll
    ld a,[$d62c]
    ld b,a
    ld a,[$d62b]
    sub b
    jp c,blank
    ld c,a                  ; how far into the box
    ld a,[$d620]
    ld b,a
    ld a,c
    sub b
    jr nc,second
    ld a,c
    or a
    jr nz,more_a
    ld a,[$d623]            ; start half a step in, at the far edge's height
    srl a
    ld [$d62f],a
    ld a,[$d622]
    rra
    ld [$d62e],a
    xor a
    ld [$d630],a
    ld a,[$d626]
    ld [$d631],a
    jr have_a
more_a:
    ld hl,$d622
    ld de,$d62e
    call add_word
    ld hl,$d627
    ld de,$d630
    call add_word
have_a:
    ld a,[$d430]
    jr sample
second:
    ld c,a
    ld a,[$d621]
    ld b,a
    ld a,c
    sub b
    jp nc,blank
    ld a,c
    or a
    jr nz,more_b
    ld a,[$d625]
    srl a
    ld [$d62f],a
    ld a,[$d624]
    rra
    ld [$d62e],a
    xor a
    ld [$d630],a
    ld a,96
    ld [$d631],a
    jr have_b
more_b:
    ld hl,$d624
    ld de,$d62e
    call add_word
    ld a,[$d629]
    ld b,a
    ld a,[$d630]
    sub b
    ld [$d630],a
    ld a,[$d62a]
    ld b,a
    ld a,[$d631]
    sbc b
    ld [$d631],a
have_b:
    ld a,[$d430]
    inc a
    and 3
sample:                     ; a = the face
    ld c,a
    ld b,0
    ld hl,face_bases
    add hl,bc
    ld a,[$d62f]
    add [hl]                ; the column among all four faces'
    ld c,2
which_bank:
    cp 37
    jr c,in_bank
    sub 37
    inc c
    jr which_bank
in_bank:
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de               ; 96 to a column
    ld de,$d000
    add hl,de
    ld de,$c800
    ld b,96
    call bank_copy
    xor a
    ld [$c860],a            ; row 96 is the black above and below
    ld a,[$d631]
    ld b,a
    ld a,[$d632]
    cp b
    call nz,map_rows
    call turn_poll
    ld de,$c900
    ld hl,$c700
    ld b,$c8
draw_rows:
    ld a,[de]
    ld c,a
    ld a,[bc]
    rra
    rl [hl]
    inc l
    rra
    rl [hl]
    inc l
    inc e
    ld a,[de]
    ld c,a
    ld a,[bc]
    rra
    rl [hl]
    inc l
    rra
    rl [hl]
    inc l
    inc e
    ld a,e
    cp 96
    jr nz,draw_rows
    ret
blank:
    ld hl,$c700
    ld b,192
shift:
    sla [hl]
    inc l
    dec b
    jr nz,shift
    ret
add_word:                   ; [de] += [hl], 16 bits
    ld a,[de]
    add [hl]
    ld [de],a
    inc hl
    inc de
    ld a,[de]
    adc [hl]
    ld [de],a
    ret
map_rows:                   ; b = height: which face row (or 96) goes on each of 96 lines
    ld a,b
    ld [$d632],a
    cpl
    inc a
    ld e,a
    ld d,$ff                ; -height
    ld hl,24576             ; 96 * 256
    ld bc,0
divide:
    add hl,de
    jr nc,divided
    inc bc
    jr divide
divided:
    call turn_poll
    ld de,$c900
    ld a,[$d632]
    ld l,a
    ld a,96
    sub l
    srl a                   ; lines above
    jr z,rows_in
    ld l,a
    ld a,96
above:
    ld [de],a
    inc de
    dec l
    jr nz,above
rows_in:
    ld a,[$d632]
    ld [$d636],a
    ld hl,0
down:
    ld a,h
    ld [de],a
    inc de
    add hl,bc
    ld a,[$d636]
    dec a
    ld [$d636],a
    jr nz,down
below:
    ld a,e
    cp 96
    ret nc
    ld a,96
    ld [de],a
    inc de
    jr below

tile_of:                    ; hl = tile number for row c of the column just drawn
    ld a,[$d62b]
    sub 8
    rrca
    ld b,a                  ; 4 * tile column
    add a
    add b                   ; 12 * tile column
    add c
    ld l,a
    ld h,0
    ld a,[$d5b3]
    or a
    ret nz                  ; map half 1 shows: draw half 0's tiles
    ld de,144
    add hl,de
    ret
put_tiles:
    ld c,0
tile_row:
    call turn_poll
    call tile_of
    ld a,h
    or a
    ld a,1
    jr z,tile_bank
    ld de,$ff80             ; 256 on are bank 0's 80 on
    add hl,de
    xor a
tile_bank:
    ldh [$4f],a
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,$8000
    add hl,de
    ld a,c
    swap a
    ld e,a
    ld d,$c7
    ld b,16
tile_copy:
    call vwait
    ld a,[de]
    inc de
    ld [hl+],a
    dec b
    jr nz,tile_copy
    inc c
    ld a,c
    cp 12
    jr c,tile_row
    xor a
    ldh [$4f],a
    ret

map_place:                  ; hl = the hidden map cell of row c, column e
    ld a,c
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld a,[$d5b3]
    xor 1
    swap a                  ; 0 or 16 columns along
    add e
    add $64                 ; row 3, column 4
    add l
    ld l,a
    ld a,h
    adc $9c
    ld h,a
    ret
put_attrs:
    ld a,[$d62c]
    ld b,a
    ld a,[$d62b]
    sub 8
    sub b
    ld d,0                  ; 0 nothing, 1 the big face, 2 the spine
    jr c,have_kind
    ld b,a
    ld a,[$d620]
    ld c,a
    ld a,b
    sub c
    jr c,first_face
    ld c,a
    ld a,[$d621]
    ld b,a
    ld a,c
    sub b
    jr nc,have_kind
    ld d,2
    jr either
first_face:
    ld d,1
either:
    ld a,[$d430]            ; in the odd quarters the second face is the big one
    bit 0,a
    jr z,have_kind
    ld a,d
    xor 3
    ld d,a
have_kind:
    ld c,0
attr_row:
    ld a,d
    or a
    jr z,have_pal
    cp 2
    ld a,c
    jr z,thin_pal
    ld a,[static]
    or a
    ld a,c
    jr z,banded
    srl a                   ; plain: a palette for every two rows
    jr have_pal
banded:
    cp 6                    ; rows 6-11 take rows 0-5's places
    jr c,have_pal
    sub 6
    jr have_pal
thin_pal:
    cp 6
    ld a,6
    jr c,have_pal
    inc a
have_pal:
    push af
    push de
    call tile_of
    ld a,h
    or a
    pop de
    pop hl                  ; the palette, without touching c
    ld a,h
    jr nz,attr_low
    or $08
attr_low:
    push af
    push de
    ld a,[$d62b]
    sub 8
    rrca
    rrca
    rrca
    and 15
    ld e,a
    call map_place
    ld a,1
    ldh [$4f],a
    pop de
    call vwait
    pop af
    ld [hl],a
    xor a
    ldh [$4f],a
    inc c
    ld a,c
    cp 12
    jr c,attr_row
    ret

set_up:                     ; black, an empty map, and both halves' tile numbers
    xor a
    ld [$d437],a            ; a flat face's line colours stop
    call black_all
    ld hl,$9c00
empty_map:
    call vwait
    ld a,170
    ld [hl],a
    ld a,1
    ldh [$4f],a
    call vwait
    xor a
    ld [hl+],a
    ldh [$4f],a
    ld a,h
    cp $a0
    jr c,empty_map
    ld hl,$8aa0             ; tile 170, black
    ld b,16
empty_tile:
    call vwait
    xor a
    ld [hl+],a
    dec b
    jr nz,empty_tile
    ld a,1
    ld [$d5b3],a
    call ids                ; half 0, then half 1
    xor a
    ld [$d5b3],a
    call ids
    ld a,1
    ld [$d5b1],a
    ret
ids:                        ; tile numbers for the half that is not d5b3's
    ld a,8
    ld [$d62b],a
ids_column:
    ld c,0
ids_row:
    call tile_of
    ld a,h
    or a
    ld a,l
    jr z,id_known
    sub 128
id_known:
    push af
    ld a,[$d62b]
    sub 8
    rrca
    rrca
    rrca
    and 15
    ld e,a
    call map_place
    call vwait
    pop af
    ld [hl],a
    inc c
    ld a,c
    cp 12
    jr c,ids_row
    ld a,[$d62b]
    add 8
    ld [$d62b],a
    cp 104
    jr c,ids_column
    ret

face_bases:
    db 0,93,109,202
turn_file:
    db "/TURNDATABIN",0
steps:
    db 88,8,14,1,0,2,94,5,0,64,1
    db 80,8,41,1,0,2,92,12,0,0,1
    db 64,16,116,1,0,1,90,24,0,128,0
    db 48,16,240,1,0,1,88,42,0,96,0
    db 32,16,232,2,0,1,88,64,0,64,0
    db 16,16,208,5,0,1,86,160,0,32,0
    db 16,16,0,1,208,5,94,32,0,160,0
    db 16,32,0,1,232,2,92,64,0,64,0
    db 16,48,0,1,240,1,90,96,0,42,0
    db 16,64,0,1,116,1,88,128,0,24,0
    db 8,80,0,2,41,1,88,0,1,12,0
    db 8,88,0,2,14,1,86,64,1,5,0

; ---------------------------------------------------------------- the manual viewer
; "Read manual" in the same menu. A page is one file of screens in the box viewer's
; layout (see make_x7_manual.py): the whole page, then the zoomed grid, three across.
; The system cannot skip through a file, so the screens before the wanted one are read
; and dropped. d438 1 when line 4 is the manual's, d439 1 in a manual, d5ba/b the grid's
; last column and row, d5bc the page, d5bd the number of pages.
man_line:
    db "Read manual",0
man_dir:
    db "/SYSTEM/SLOT/MANUALS/X7/"
man_index:
    db "/MANPAGESBIN",0
man_page:
    db "/PAGE"
man_path:                   ; /SYSTEM/SLOT/MANUALS/X7/<hash> at d400; de = its end
    ld hl,man_dir
    ld de,$d400
    ld b,24
    call copy_b
    ld hl,$d60f
    ld b,4
    jp box_hex
man_rows:                   ; page d5bc's last row to d5bb; nz when there is no manual
    call man_path
    ld hl,man_index
    ld b,13
    call copy_b
    call open_file
    ret nz
    ld de,$d200
    call read_one
    ret nz
    ld hl,$d200
    ld a,[hl+]
    ld [$d5bd],a
    ld a,[$d5bc]
    ld c,a
    ld b,0
    add hl,bc
    ld a,[hl]
    dec a
    ld [$d5bb],a
    xor a
    ret

man_turn:                   ; c = the buttons: Left and Right go a page
    ld hl,$d5bc
    bit 4,c
    jr z,man_back
    ld a,[$d5bd]
    dec a
    cp [hl]
    jp z,view_loop
    inc [hl]
    jr page_moved
man_back:
    bit 5,c
    jp z,view_loop
    ld a,[hl]
    or a
    jp z,view_loop
    dec [hl]
page_moved:
    xor a
    ld [$d432],a
    ld [$d433],a
    call man_rows
    jp redraw

man_show:                   ; the screen for d5bc and d431-d433; nz when it will not load
    xor a
    ld [$d437],a
    call grey_white
    ldh a,[$4f]
    inc a
    call nz,black_all       ; the old picture's line colours have stopped
    call man_path
    ld hl,man_page
    ld b,5
    call copy_b
    ld a,[$d5bc]
    inc a
    ld c,100
    call man_digit
    ld c,10
    call man_digit
    add $30
    ld [de],a
    inc de
    ldh a,[$4f]
    inc a
    ld bc,$470c             ; "G", 12 sectors a screen: an original Game Boy
    jr z,man_kind
    ld a,[static]
    or a
    ld bc,$4310             ; "C", 16
    jr z,man_kind
    ld bc,$530d             ; "S", 13
man_kind:
    ld a,b
    ld [de],a
    inc de
    ld a,c
    ld [$d5b9],a
    ld hl,box_end
    ld b,4
    call copy_b
    call open_file
    ret nz
    ld hl,0                 ; sectors before the screen
    ld a,[$d431]
    or a
    jr z,man_seek
    ld a,[$d433]
    ld c,a
    add a
    add c
    ld c,a
    ld a,[$d432]
    add c
    inc a                   ; past the whole page
    ld b,a
    ld a,[$d5b9]
    ld e,a
    ld d,0
man_times:
    add hl,de
    dec b
    jr nz,man_times
man_seek:
    ld a,h
    or l
    jr z,man_there
    push hl
    ld de,$d200
    call read_one
    pop hl
    ret nz
    dec hl
    jr man_seek
man_there:
    ld a,1
    ld [$d436],a
    jp read_box
man_digit:                  ; a / c -> [de+], a = the rest
    ld b,$2f
man_count:
    inc b
    sub c
    jr nc,man_count
    add c
    push af
    ld a,b
    ld [de],a
    inc de
    pop af
    ret
