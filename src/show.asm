; Decides what the screen shows, from the game state. In vertical blank, just before the picture.
Show
        ldx #0
        ldy #12
ShowPits
        lda board,y             ; top row: pit 12 at the left
        sta disp,x
        lda board,x
        sta disp+6,x
        dey
        inx
        cpx #6
        bne ShowPits
        lda board+13
        sta dstore
        lda board+6
        sta dstore+1
        lda state
        bne ShowStores
        ldx game                ; the menu: game number at the top, nothing below
        inx
        stx dstore
        lda #BLANKNUM
        sta dstore+1
ShowStores
        lda #CPU_HUE+$0A
        sta cstore
        lda #YOUR_HUE+$0A
        sta cstore+1
        lda frames              ; the landing square runs through the colors
        asl
        asl
        asl
        asl
        ora #$0E
        sta markcolor
        lda #0
        sta curband
        sta markband
        lda state
        cmp #S_FLASH
        bne ShowNotFlash
        lda timer               ; the two captured pits blink
        and #4
        beq ShowFlashDone
        lda sowpos
        jsr ShowBlank
        lda #12
        sec
        sbc sowpos
        jsr ShowBlank
ShowFlashDone
        rts
ShowNotFlash
        cmp #S_OVER
        bne ShowNotOver
        lda frames              ; the winner's number blinks, both on a tie
        and #16
        beq ShowFlashDone
        lda #BLANKNUM
        ldx board+6
        cpx board+13
        beq ShowTie
        bcc ShowTopWon
        sta dstore+1
        rts
ShowTie
        sta dstore+1
ShowTopWon
        sta dstore
        rts
ShowNotOver
        cmp #S_PICK
        bne ShowDone
        lda cur
        asl
        asl
        asl
        asl
        clc
        adc #40
        sta curx
        lda #2
        ldx turn
        beq ShowCurBand
        lda #1
ShowCurBand
        sta curband
        lda land                ; $FF = nowhere
        bmi ShowDone
        cmp #6                  ; into a store: its number runs through the colors instead
        bne ShowNotYours
        lda markcolor
        sta cstore+1
        rts
ShowNotYours
        cmp #13
        bne ShowSquare
        lda markcolor
        sta cstore
        rts
ShowSquare
        ldx landcap             ; a capture makes the square blink
        beq ShowSteady
        tax
        lda frames
        and #8
        bne ShowDone
        txa
ShowSteady
        ldx #2
        cmp #6
        bcc ShowMark
        sec                     ; top row: column = 12 - pit
        sbc #12
        eor #$FF
        clc
        adc #1
        ldx #1
ShowMark
        stx markband
        asl
        asl
        asl
        asl
        clc
        adc #42
        sta markx
ShowDone
        rts

; blank the pit A on screen
ShowBlank
        cmp #6
        bcs ShowBlankTop
        adc #6                  ; bottom row
        bne ShowBlankSet
ShowBlankTop
        sec
        sbc #12
        eor #$FF
        clc
        adc #1
ShowBlankSet
        tax
        lda #BLANKNUM
        sta disp,x
        rts
