; EverDrive GB X7 menu patch: one game at a time, with its cartridge art.
; Assembled in pieces into the file browser overlay (see patch_screen.py).
;
; OS jump table words: os_* are the addresses of the table slots at 0200.

; ---------------------------------------------------------------- piece 1: A6F8
screen:
    ld a,[$bc9a]            ; something is waiting for this folder's list
    or a
    jp nz,waiting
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
    ld hl,sp+4
    push hl
    call $a8b6
    add sp,2
    xor a
    call attr

    ld hl,sp+4
    ld d,h
    ld e,l
    call art                ; a = 0 when the picture is up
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
    ld de,$8800
    jr list
unguard:                    ; keeps e, the result of open
    push de
    ld hl,attrs
    ld de,$c2df
    ld b,20
    call move
    ld hl,$8800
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
; 3 ROM found, press A for the player, 4 back from the launch menu, $80 Select.
waiting:
    cp 2
    jp z,find
    cp 3
    jp z,normal             ; draw it; the button hook presses A
    cp 4
    jp nz,sibling
    xor a                   ; launch menu closed: back to the shelf
    ld [$bc9a],a
    call $b7ae
    jp $a30d

enter_a:                    ; A on a folder; on a shelf that is a game folder
    ld a,[$bc9a]
    cp $80
    jr nz,by_a
    xor a                   ; opened with Select: just show what is inside
    jr set_waiting
by_a:
    ld a,[$bc86]
    cp 3                    ; Games/<system>/<tier>
    jp nz,enter
    ld a,2
set_waiting:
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
; stack frame: sector buffer 0-511, FIL 512-740, path 741-764, hash 765-768
piece2:
art:                        ; de = the game's file name
    ldh a,[$4f]             ; reads $ff on an original Game Boy, $fe on Color
    inc a
    jr nz,colour
    inc a
    ret
colour:
    ld hl,$fcfc             ; make room for 772 bytes
    add hl,sp
    ld sp,hl

    ; hash = 5381 ; for each byte: hash = hash * 33 + byte
    ld hl,765
    add hl,sp
    ld [hl],$05
    inc hl
    ld [hl],$15
    inc hl
    ld [hl],0
    inc hl
    ld [hl],0
hashbyte:
    ld a,[de]
    or a
    jr z,hashed
    inc de
    push de
    push af
    ld hl,769               ; 765 + the two pushes
    add hl,sp
    ld a,[hl+]
    ld c,a
    ld a,[hl+]
    ld b,a
    ld a,[hl+]
    ld e,a
    ld a,[hl]
    ld d,a                  ; de:bc = hash
    push de
    push bc
    ld a,5
times32:
    sla c
    rl b
    rl e
    rl d
    dec a
    jr nz,times32
    pop hl
    add hl,bc               ; low half + original low half
    ld b,h
    ld c,l
    pop hl
    ld a,l
    adc e
    ld e,a
    ld a,h
    adc d
    ld d,a
    pop af                  ; the byte (flags gone, a kept)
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
    ld hl,767               ; 765 + one push
    add hl,sp
    ld a,c
    ld [hl+],a
    ld a,b
    ld [hl+],a
    ld a,e
    ld [hl+],a
    ld [hl],d
    pop de
    jr hashbyte

hashed:
    ; path = prefix + first digit + "/" + 8 hex digits + "ART"
    ld hl,741
    add hl,sp
    ld de,prefix
copy:
    ld a,[de]
    inc de
    or a
    jr z,digits
    ld [hl+],a
    jr copy
digits:
    ld d,h
    ld e,l                  ; de = where the digits go
    ld hl,768
    add hl,sp
    ld a,[hl]               ; one folder per first digit, so each stays small
    swap a
    call hexdigit
    ld a,$2f
    ld [de],a
    inc de
    ld hl,768               ; top byte of the hash
    add hl,sp
    ld b,4
hexbyte:
    ld a,[hl-]
    ld c,a
    swap a
    call hexdigit
    ld a,c
    call hexdigit
    dec b
    jr nz,hexbyte
    ld a,$41                ; A
    ld [de],a
    inc de
    ld a,$52                ; R
    ld [de],a
    inc de
    ld a,$54                ; T
    ld [de],a
    inc de
    xor a
    ld [de],a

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
    call flush

    ; then switch those cells to the picture's bank and palettes
    ld a,1
    ldh [$4f],a
    ld hl,$9800+69          ; 2 * 32 + 5
    ld de,attrs
    ld b,11
attr_row:
    ld c,10
attr_cell:
    call vwait
    ld a,[de]
    inc de
    ld [hl+],a
    dec c
    jr nz,attr_cell
    ld a,l
    add 22
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,attr_row
    xor a
    ldh [$4f],a
    ld c,0
    jr leave
fail:
    ld c,1
leave:
    ld hl,772
    add hl,sp
    ld sp,hl
    ld a,c
    ret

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

vwait:                      ; until video memory is writable
    ldh a,[$41]
    and 2
    jr nz,vwait
    ret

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
    call $b81d              ; hl = the stock wait routine
    jr waited
press_a:
    ld a,4
    ld [$bc9a],a
    ld e,1                  ; A
waited:
    push de
    ldh a,[$4f]
    inc a
    jr z,unhooked
    ld hl,$c145+45
    ld de,10
    ld b,11
blank_row:
    ld c,10
blank:
    ld a,$20
    ld [hl+],a
    dec c
    jr nz,blank
    add hl,de
    dec b
    jr nz,blank_row
    call flush
    ld a,1
    ldh [$4f],a
    ld hl,$9800+69
    ld b,11
clear_row:
    ld c,10
clear:
    call vwait
    xor a
    ld [hl+],a
    dec c
    jr nz,clear
    ld a,l
    add 22
    ld l,a
    ld a,h
    adc 0
    ld h,a
    dec b
    jr nz,clear_row
    xor a
    ldh [$4f],a
unhooked:
    pop de
    ret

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

open_folder:
    ld a,$80
    ld [$bc9a],a
    ld a,[$bc84]
    ld l,a
    ld a,[$bc85]
    ld h,a
    push hl
    call $a9ba
    add sp,2
    xor a
    ld [$bc9a],a
    ld a,e
    or a
    jp z,$a079
    jp $a306

prefix:
    db "/GBCSYS/A/",0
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

header:                     ; "<parent>  <folder>" over the stock page number
    cp 4
    ret nc                  ; not inside a game folder
    ld hl,$0114             ; clear row 0
    push hl
    ld hl,0
    push hl
    ld hl,$0020
    push hl
    call os_fill
    add sp,6
    ld hl,sp+6              ; the name buffer, past our return address
    ld d,h
    ld e,l
    push de
    ld a,[$bc86]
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

select:                     ; Select on a shelf opens the game folder (other versions)
    ld a,[$bc86]
    cp 3
    jp z,open_folder
    ld hl,$0012             ; elsewhere, the main menu as before
    jp $a2e5
; piece4: the old page-up body at A212
piece4:
previous_shelf:
    ld a,$ff
    jp shelf_key

sibling:                    ; runs in the drawing routine's frame (name buffer at 4)
    ld a,[$bc84]
    ld l,a
    ld a,[$bc85]
    ld h,a
    ld a,[$bc9a]
    inc a
    jr z,back
    inc hl
    ld a,[$bc8c]
    cp l
    jr nz,store
    ld a,[$bc8d]
    cp h
    jr nz,store
    ld hl,0
    jr store
back:
    ld a,h
    or l
    jr nz,less
    ld a,[$bc8c]
    ld l,a
    ld a,[$bc8d]
    ld h,a
less:
    dec hl
store:
    ld a,l
    ld [$bc84],a
    ld a,h
    ld [$bc85],a
    ld hl,sp+4
    ld d,h
    ld e,l
    call selected
    ld hl,232               ; the entry's "is a folder" byte, at 4 + 228
    add hl,sp
    ld a,[hl]
    or a
    jr z,sibling            ; a file: keep going (the folder we left is in this list)
    xor a
    ld [$bc9a],a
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
    ld a,3
    jr found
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
