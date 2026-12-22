; EverDrive GB X7 menu patch: one game at a time, with its cartridge art.
; Assembled in two pieces into the file browser overlay (see patch_screen.py).
;
; OS jump table words: os_* are the addresses of the table slots at 0200.

; ---------------------------------------------------------------- piece 1: A6F8
screen:
    ld a,[$bc84]            ; selected entry
    ld l,a
    ld a,[$bc85]
    ld h,a
    add hl,hl
    add hl,hl
    ld a,[$bc94]            ; -> array of 32-bit entry ids
    ld e,a
    ld a,[$bc95]
    ld d,a
    add hl,de
    ld e,[hl]
    inc hl
    ld d,[hl]
    inc hl
    ld c,[hl]
    inc hl
    ld b,[hl]
    ld hl,sp+4              ; name buffer in the stock routine's frame
    push hl
    push bc
    push de
    call os_entry
    add sp,6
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
    add sp,-128
    add sp,-128
    add sp,-128
    add sp,-128
    add sp,-128
    add sp,-128
    add sp,-4               ; 772 bytes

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
    add sp,127
    add sp,127
    add sp,127
    add sp,127
    add sp,127
    add sp,127
    add sp,10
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
    call $b81d              ; hl = the stock wait routine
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

prefix:
    db "/GBCSYS/A/",0
attrs:                      ; 110 bytes of scratch, in the overlay itself
