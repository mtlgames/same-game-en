; Proportional English text for the message engine ($81:9C9F). docs/re/text.md explains the original.
;
; The original draws every character as its own 8x16 glyph in a new tile slot. Here glyphs are packed pixel by pixel:
; a slot and a tile column are used up only when 8 px are full. The task's variables keep their meaning, with
; $159C,x = the column being filled, so {nl}, {item} and the button wait work unchanged: whenever column, row or colour
; are not where the last character left them, a new tile is started.
; Font and widths come from tools/msgfont.py. All code here runs with 8-bit A and X/Y, DP = 0.

asar 1.90
hirom

!font   = $C3E000       ; 16 bytes a glyph, 1bpp, from code $20
!widths = $C3E800       ; advance in px, a byte per glyph
!ram    = $1F00         ; free RAM (docs/re/map.md): $1F00-$1F47

!x      = !ram+0        ; px used in the current tile, 0-7
!col    = !ram+1        ; tile column, row and colour the last character left
!row    = !ram+2
!pal    = !ram+3
!width  = !ram+4        ; advance of this character
!ink    = !ram+6        ; 16 rows x 16 px: high byte = current tile, low byte = the next one
!shadow = !ram+38       ; the same for the shadow, 1 px right and down (17 rows, the last one is cut off)

; --- hooks -----------------------------------------------------------------------------------------------------------

org $819C9F             ; start of a string: was STZ $0568
        jsr vwf_start

org $819D49             ; draw the character in $CE: was the glyph and its two map words, up to INC $159C,x at $9D97
        jmp vwf_draw

org $819DBB             ; frames between two letters: English has more of them than kana
        db $03          ; was 5

org $819DC3             ; the typing sound skips codes below this ...
        db $30          ; was $26
org $819DCB             ; ... and this one
        db $3F          ; was $2F

org $819F4B             ; digits of {num2} and {num5}: ASCII, leading zeros take no room
        db $30          ; was $C0
org $819F4F
        db $7F          ; was $20
org $819F77
        db $30          ; was $C0

; --- code ------------------------------------------------------------------------------------------------------------

org $81F5A0
vwf_start:
        stz $0568       ; next tile slot
        stz !x
        lda #$FF
        sta !col        ; the first character starts a tile
        rts

vwf_draw:
        ldx $B6
        lda $159C,x
        cmp !col
        bne .elsewhere
        lda $15DC,x
        cmp !row
        bne .elsewhere
        lda $056B
        cmp !pal
        beq .place
        lda !x          ; another colour needs its own tile
        beq .new
        inc $159C,x
.elsewhere:
        lda !x
        beq .new
        jsr next_slot   ; the half-filled tile stays on screen
.new:
        stz !x
        jsr clear
.place:
        lda $15DC,x
        sta !row
        lda $056B
        sta !pal

        lda $CE         ; character -> advance and glyph address
        sec
        sbc #$20
        tax
        lda.l !widths,x
        sta !width
        bne +
        jmp .done
+       rep #$20
        txa
        asl #4
        clc
        adc.w #!font
        sta $C5
        sep #$20
        lda.b #!font>>16
        sta $C7

        ldy #$00        ; add the glyph to the two tiles
.glyph:
        stz $CE
        lda [$C5],y
        sta $CF
        ldx !x
        rep #$20
        lda $CE
.shift:
        dex
        bmi +
        lsr a
        bra .shift
+       sta $CE
        tya
        asl a
        tax
        lda $CE
        ora !ink,x
        sta !ink,x
        lda $CE
        lsr a
        ora !shadow+2,x
        sta !shadow+2,x
        sep #$20
        iny
        cpy #$10
        bcc .glyph

        lda !x
        clc
        adc !width
        sta !x
        cmp #$08
        bcc .partial
        jsr upload      ; the tile is full: on to the next one
        lda !x
        sec
        sbc #$08
        sta !x
        jsr next_slot
        ldx $B6
        inc $159C,x
        jsr next_tile
        lda !x
        beq .done
.partial:
        jsr more        ; when the next character comes in this frame too, it uploads the tile
        bcs .done
        jsr upload
.done:
        ldx $B6
        lda $159C,x
        sta !col
        stz $0564
        jmp $9D9A

next_slot:              ; ring of 64 slots, as in the original
        lda $0568
        inc a
        and #$3F
        sta $0568
        rts

; Carry set: text is drawn at once ({instant}) and the next byte is a character.
more:
        lda $057D
        bit #$04
        beq .no
        lda $057E       ; inside a number
        bne .no
        ldy #$01
        lda [$4A],y
        cmp #$20
        rts
.no:
        clc
        rts

clear:
        phx
        ldx #$41
-       stz !ink,x
        dex
        bpl -
        plx
        rts

next_tile:              ; the second tile becomes the current one
        ldx #$1E
-       lda !ink,x
        sta !ink+1,x
        stz !ink,x
        lda !shadow,x
        sta !shadow+1,x
        stz !shadow,x
        dex
        dex
        bpl -
        rts

upload:                 ; the current tile: 16 words to its slot, two map words to its place
        stz $C9
        lda $0568
        asl a
        rol $C9
        asl a
        rol $C9
        asl a
        rol $C9
        asl a
        rol $C9
        sta $8B
        lda $C9
        clc
        adc #$58
        sta $8C
        jsl $80CA42     ; new entry in the VRAM queue, target $8B
        ldy #$00
-       lda !ink+1,y
        sta $CE
        lda !shadow+1,y
        sta $CF
        jsl $80CA64     ; add the word in $CE
        iny
        iny
        cpy #$20
        bcc -
        jsl $80CA79     ; close the entry

        lda $0568       ; the map, as the original did at $81:9D54
        asl a
        sta $CE
        lda #$21
        adc $056B       ; carry is clear: the slot is below 64
        sta $CF
        ldx $B6
        lda $159C,x
        sta $C8
        lda $15DC,x
        sta $C9
        jsr $9F79       ; tile position -> $8B
        lda #$01
        sta $0EDD       ; vertical
        jsl $80CA42
        jsl $80CA64
        inc $CE
        jsl $80CA64
        jsl $80CA79
        rts

assert pc() <= $81FA00  ; rebuild.FREE starts here
