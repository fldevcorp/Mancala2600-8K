; The screen routine. Two sprites, each shown three times 16 pixels apart, get a new shape in the
; gap between copies: six columns at pixels 36,52,68,84,100,116 (timing from P.E.G.S.).
;
; Visible lines (tests/vcs.py reads the picture at these places):
;   8-27    top store              163-182 bottom store
;   top row of pits starts at 34, bottom row at 99; from its start a row has
;   +2 landing square (4 lines), +8 pebbles (20), +28 bowl (4), +39 number (10), +53 cursor (3)
; Every "sta WSYNC" moves down one line, so the line counts here must not change.

; one scanline of six columns. {1} = shape row in gfx, {2} = which shade
        MAC LINE
        sta WSYNC
        lda gfx+{1}*6+0
        sta GRP0                ; 6
        lda gfx+{1}*6+3
        sta GRP1                ; 12
        ldx gfx+{1}*6+1
        ldy gfx+{1}*6+2         ; 18
        lda shade+{2}
        sta COLUP0              ; 24
        sta COLUP1              ; 27
        nop
        nop
        nop
        nop                     ; 35
        stx GRP0                ; 38  between copy 1 and 2 of the left half
        bit row
        sty GRP0                ; 44  between copy 2 and 3
        ldx gfx+{1}*6+4         ; 47
        ldy.w gfx+{1}*6+5       ; 51, one cycle slower on purpose
        stx GRP1                ; 54
        bit row
        sty GRP1                ; 60
        ENDM

        MAC PEBBLEROW           ; 4 lines of pebbles and a gap
        LINE {1},0
        LINE {1},1
        LINE {1},2
        LINE {1},3
        sta WSYNC
        lda #0
        sta GRP0
        sta GRP1
        jsr Sample
        ENDM

        MAC DIGITLINES          ; one number row, two lines tall
        LINE {1},{2}
        LINE {1},{2}
        ENDM

        MAC PREPPEB             ; {1} = column, X = row
        ldy disp+{1},x
        lda PebRow0,y
        sta gfx+0+{1}
        lda PebRow1,y
        sta gfx+6+{1}
        lda PebRow2,y
        sta gfx+12+{1}
        lda PebRow3,y
        sta gfx+18+{1}
        ENDM

        MAC PREPNUM             ; {1} = column, X = row
        ldy disp+{1},x
        lda NumRow0,y
        sta gfx+0+{1}
        lda NumRow1,y
        sta gfx+6+{1}
        lda NumRow2,y
        sta gfx+12+{1}
        lda NumRow3,y
        sta gfx+18+{1}
        lda NumRow4,y
        sta gfx+24+{1}
        ENDM

        MAC WAIT35              ; cycles between the two halves of a store line
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        bit row
        ENDM

; four lines of one pixel row of a store number. Y = count. {1} = table row
        MAC STORELEFT
        ldx #4
.line   sta WSYNC
        lda StoreRow{1},y
        sta PF1
        WAIT35
        lda #0
        sta PF1
        dex
        bne .line
        ENDM

        MAC STORERIGHT
        ldx #4
.line   sta WSYNC
        lda #0
        sta PF1
        WAIT35
        lda StoreRow{1},y
        sta PF1
        dex
        bne .line
        ENDM

; in vertical blank: the two sprites go to their places for the whole frame
PositionSprites
        sta HMCLR
        lda #39                 ; PositionObject takes the pixel + 3
        ldx #0
        jsr PositionObject
        lda #87
        ldx #1
        jsr PositionObject
        sta WSYNC
        sta HMOVE
        rts

; 192 visible lines. Called with vertical blank just switched off (line 0).
Picture
        lda cstore
        sta COLUPF
        lda #0
        sta CTRLPF
        sta padcnt
        ldy dstore
        ldx #7
        jsr Skip                ; line 7
        STORELEFT 0
        STORELEFT 1
        STORELEFT 2
        STORELEFT 3
        STORELEFT 4             ; line 27
        sta WSYNC
        lda #0
        sta PF1
        sta WSYNC               ; line 29
        lda #CPU_HUE
        jsr SetShades
        sta WSYNC               ; line 30
        ldx #3
        jsr Skip                ; line 33
        ldx #0
        jsr PitRow              ; back on line 90
        sta WSYNC               ; line 91
        lda #YOUR_HUE
        jsr SetShades
        sta WSYNC               ; line 92
        ldx #6
        jsr Skip                ; line 98
        ldx #6
        jsr PitRow              ; back on line 155
        lda cstore+1
        sta COLUPF
        lda #0
        sta CTRLPF
        ldy dstore+1
        ldx #7
        jsr Skip                ; line 162
        STORERIGHT 0
        STORERIGHT 1
        STORERIGHT 2
        STORERIGHT 3
        STORERIGHT 4            ; line 182
        sta WSYNC
        lda #0
        sta PF1
        rts

; X lines down, looking at the paddle on each
Skip
        stx row
SkipLine
        jsr Sample
        sta WSYNC
        dec row
        bne SkipLine
        rts

; count this look if the paddle has not charged yet. Changes A and X.
Sample
        ldx padsel
        lda INPT0,x             ; bit 7 = charged
        bmi SampleDone
        inc padcnt
SampleDone
        rts

; A = hue -> shades: 0-3 pebble lines, 4 bowl, 5-6 number
SetShades
        tax
        ora #$0E
        sta shade+0
        sta shade+5
        txa
        ora #$0C
        sta shade+1
        sta shade+6
        txa
        ora #$08
        sta shade+2
        txa
        ora #$06
        sta shade+3
        txa
        ora #$04
        sta shade+4
        rts

; A = curband or markband -> Y = 2 if the bar belongs to this row, else 0
BandOn
        ldy #2
        ldx row
        beq BandTop
        cmp #2
        beq BandDone
        bne BandOff
BandTop
        cmp #1
        beq BandDone
BandOff
        ldy #0
BandDone
        rts

; one row of pits. X = 0 top, 6 bottom. Called on the line before the row starts.
PitRow
        stx row
        lda markcolor
        sta COLUPF
        lda #$20                ; 4 pixel ball
        sta CTRLPF
        lda markband
        jsr BandOn
        sta WSYNC               ; +0
        sta HMCLR
        lda markx
        ldx #4
        jsr PositionObject      ; +1
        sta WSYNC               ; +2
        sta HMOVE
        sty ENABL
        sta WSYNC               ; +3
        ldx row
        PREPPEB 0
        PREPPEB 1
        sta WSYNC               ; +4
        ldx row
        PREPPEB 2
        PREPPEB 3
        sta WSYNC               ; +5
        ldx row
        PREPPEB 4
        PREPPEB 5
        sta WSYNC               ; +6
        lda #0
        sta ENABL
        sta WSYNC               ; +7
        jsr Sample
        PEBBLEROW 0             ; +8
        PEBBLEROW 1
        PEBBLEROW 2
        PEBBLEROW 3             ; through +27
        sta WSYNC               ; +28: the bowl, while the numbers are prepared
        lda #%10000001
        sta GRP0
        sta GRP1
        lda shade+4
        sta COLUP0
        sta COLUP1
        ldx row
        PREPNUM 0
        sta WSYNC               ; +29
        PREPNUM 1
        sta WSYNC               ; +30
        lda #%01111110
        sta GRP0
        sta GRP1
        PREPNUM 2
        sta WSYNC               ; +31
        PREPNUM 3
        sta WSYNC               ; +32
        lda #0
        sta GRP0
        sta GRP1
        PREPNUM 4
        sta WSYNC               ; +33
        PREPNUM 5
        sta WSYNC               ; +34
        jsr Sample
        sta WSYNC
        jsr Sample
        sta WSYNC
        jsr Sample
        sta WSYNC
        jsr Sample
        sta WSYNC               ; +38
        jsr Sample
        DIGITLINES 0,5          ; +39
        DIGITLINES 1,5
        DIGITLINES 2,5
        DIGITLINES 3,6
        DIGITLINES 4,6          ; through +48
        sta WSYNC               ; +49
        lda #0
        sta GRP0
        sta GRP1
        jsr Sample
        sta WSYNC               ; +50
        jsr Sample
        lda #$1E                ; yellow
        sta COLUPF
        lda #$30                ; 8 pixel ball
        sta CTRLPF
        lda curband
        jsr BandOn
        sta WSYNC               ; +51
        sta HMCLR
        lda curx
        ldx #4
        jsr PositionObject      ; +52
        sta WSYNC               ; +53
        sta HMOVE
        sty ENABL
        sta WSYNC
        jsr Sample
        sta WSYNC
        jsr Sample
        sta WSYNC               ; +56
        lda #0
        sta ENABL
        rts

        align 256
; A = screen position, X = 0 player 0, 1 player 1, 4 ball
PositionObject
        sec
        sta WSYNC
PositionLoop
        sbc #15
        bcs PositionLoop
        eor #7
        asl
        asl
        asl
        asl
        sta HMP0,x
        sta RESP0,x
        rts
