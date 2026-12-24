; The Game Boy's side of the SNES version (shelf.asm says how the two talk): it sends the program, then does as it is
; asked for good. Used by the menu and by the test cartridge; whichever it is has these:
;   from_file   b sectors of the SNES's file, from sector c, to de. The screen is off.
;   supply      bc = what is wanted, below $7000 or 7010 to 7012: with the screen off, the picture's 10 sectors at 8000, or 5120
;               zeros; at `head`, 6 bytes: 0, 0, how many games, which is picked; and at `head_words` the words.
; It returns if there is no answer from the SNES.
link:
    call link_off
    ld de,$8000
    ld bc,$0800                 ; the program is the file's first 8 sectors
    call from_file
    call link_map
    ld a,$91
    ldh [$40],a
    ld b,3
    call link_frames
    ld hl,program_packet
    call link_send
    ld b,6
    call link_frames
    ld hl,jump_packet
    call link_send
    ld hl,480                   ; tries: some seconds
hello:
    push hl
    call pads
    pop hl
    ld a,b
    cp $5a
    jr nz,not_yet
    ld a,c
    cp $a5
    jr z,answered
not_yet:
    ld b,1
    call link_frames
    dec hl
    ld a,h
    or l
    jr nz,hello
    ret
answered:
    ld a,b
    ld [link_now+1],a
    ld a,c
    ld [link_now],a
serve:                          ; one frame
    ldh a,[$44]
    cp 96
    jr nz,serve
    ld a,$81                    ; the tiles after the first 256 are at 9000
    ldh [$40],a
serve_foot:
    ldh a,[$44]
    cp 144
    jr nz,serve_foot
    ld a,$91
    ldh [$40],a
    call pads
    jr nz,serve                 ; it was changing
    ld hl,link_now
    ld a,[hl+]
    cp c
    jr nz,wanted
    ld a,[hl]
    cp b
    jr z,serve
wanted:
    ld a,b
    cp $7f                      ; nothing
    jr z,serve
    ld [link_now+1],a
    ld a,c
    ld [link_now],a
    xor a                       ; as we are at the foot of the picture
    ldh [$40],a
    ld hl,head
    ld c,70
no_head:
    ld [hl+],a
    dec c
    jr nz,no_head
    ld a,[link_now]
    ld c,a
    ld a,b
    cp $70
    jr nz,not_file
    ld a,c
    cp 3
    jr nc,not_file
    ld de,$8000                 ; 0 and 1 the consoles, 2 the letters: 10 sectors each from 8
    ld b,a
    add a
    add a
    add b
    add a
    add 8
    ld c,a
    ld b,10
    call from_file
    jr supplied
not_file:
    call supply
supplied:
    ld hl,$8000
    ld a,$41
    ld [hl+],a
    ld a,$4f
    ld [hl+],a
    ld a,[link_now]
    ld [hl+],a
    ld c,a
    ld a,[link_now+1]
    ld [hl+],a
    ld b,a                      ; bc = what is to be taken from the sum
    ld de,head+2
    ld hl,$8006
    ld a,2
    call add_words
    ld hl,$8030
    ld a,32
    call add_words
    ld hl,$8004
    ld a,[hl]
    sub c
    ld [hl+],a
    ld a,[hl]
    sbc b
    ld [hl],a
    ld a,[$8002]                ; a shelf's block is all zeros, without the "AO" in its sum
    ld c,a
    ld a,[link_now+1]
    cp $70
    jr nz,has_sum
    ld a,c
    cp $10
    jr c,has_sum
    ld hl,$8004
    ld a,[hl]
    sub $41
    ld [hl+],a
    ld a,[hl]
    sbc $4f
    ld [hl],a
has_sum:
    call link_map
    ld a,$91
    ldh [$40],a
    jp serve

add_words:                      ; a words from de to hl, and to bc
    push af
    ld a,[de]
    inc de
    ld [hl+],a
    add c
    ld c,a
    ld a,[de]
    ld [hl+],a
    adc b
    ld b,a
    inc de
    pop af
    dec a
    jr nz,add_words
    ret

pads:                           ; bc = the two pads; z when they are the same twice over
    call pads_once
    push de
    call pads_once
    pop bc
    ld a,b
    cp d
    ret nz
    ld a,c
    cp e
    ret
pads_once:                      ; de
    call pad_one
    jr nz,pad_two
    ld e,a
    call pad_one
    ld d,a
    ret
pad_two:
    ld d,a
    call pad_one
    ld e,a
    ret
pad_one:                        ; a = its byte, z if it is pad 1
    ld a,$30
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    and 1                       ; f, then e
    xor 1
    ld h,a
    ld a,$20
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    and $0f
    ld l,a
    ld a,$10
    ldh [$00],a
    ldh a,[$00]
    ldh a,[$00]
    swap a
    and $f0
    or l
    ld l,a
    ld a,$30                    ; the next pad's turn
    ldh [$00],a
    ld a,h
    or a
    ld a,l
    ret

link_off:
    ldh a,[$40]
    rla
    ret nc
link_foot:
    ldh a,[$44]
    cp 144
    jr nz,link_foot
    xor a
    ldh [$40],a
    ret

link_map:                       ; tiles in order, 20 a row
    ld hl,$9800
    xor a
    ld d,18
link_row:
    ld b,20
link_cell:
    ld [hl+],a
    inc a
    dec b
    jr nz,link_cell
    ld bc,12
    add hl,bc
    dec d
    jr nz,link_row
    xor a
    ldh [$42],a
    ldh [$43],a
    ld a,$e4
    ldh [$47],a
    ret

link_send:                      ; the 16 bytes at hl, and four frames
    xor a
    ldh [$00],a
    ld a,$30
    ldh [$00],a
    ld b,16
link_byte:
    ld e,8
    ld a,[hl+]
    ld d,a
link_bit:
    bit 0,d
    ld a,$10
    jr nz,link_it
    ld a,$20
link_it:
    ldh [$00],a
    nop
    ld a,$30
    ldh [$00],a
    rr d
    dec e
    jr nz,link_bit
    dec b
    jr nz,link_byte
    ld a,$20
    ldh [$00],a
    nop
    ld a,$30
    ldh [$00],a
    ld b,4
link_frames:                    ; b of them, the screen on
    ldh a,[$44]
    cp 144
    jr nz,link_frames
link_past:
    ldh a,[$44]
    cp 144
    jr z,link_past
    dec b
    jr nz,link_frames
    ret

program_packet:                 ; DATA_TRN to 7e:b000
    db $81,$00,$b0,$7e,0,0,0,0,0,0,0,0,0,0,0,0
jump_packet:                    ; JUMP there, and what is to run between frames
    db $91,$00,$b0,$7e
    dw snes_nmi
    db $7e,0,0,0,0,0,0,0,0,0
