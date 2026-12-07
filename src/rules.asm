; Kalah and its variations: sowing one stone at a time, capture, extra turn, the end of the game.

SOW_DELAY  = 6          ; frames per stone
FLASH_TIME = 48         ; a capture: 6 blinks of 8 frames
AI_DELAY   = 30

; X = the pit to play
StartSow
        stx sowpos
        lda board,x
        sta hand
        lda #0
        sta board,x
        lda #S_SOW
        sta state
        lda #SOW_DELAY
        sta timer
        rts

SowWait
        dec timer
        bne SowDone
        lda #SOW_DELAY
        sta timer
        ; falls through: one stone
SowStep
        ldx sowpos
        inx
        cpx #14
        bcc SowNoWrap
        ldx #0
SowNoWrap
        lda turn
        bne SowTop
        cpx #13                 ; player 1 skips their store
        bne SowDrop
        ldx #0
        beq SowDrop
SowTop
        cpx #6                  ; and they skip yours
        bne SowDrop
        ldx #7
SowDrop
        stx sowpos
        inc board,x
        dec hand
        beq Settle
SowDone
        rts

; X = turn's store
OwnStore
        ldx #6
        lda turn
        beq OwnDone
        ldx #13
OwnDone
        rts

; the last stone has landed in sowpos
Settle
        jsr OwnStore
        cpx sowpos
        bne SettleBoard
        lda rules
        and #R_NOEXTRA
        bne TurnDone
        beq MoveDone            ; same player again
SettleBoard
        lda rules
        and #R_NOCAP
        bne TurnDone
        ldx sowpos
        lda board,x
        cmp #1                  ; the pit was empty
        bne TurnDone
        lda turn                ; and on the mover's side: pits 0-5 or 7-12
        beq SettleBottom
        cpx #7
        bcc TurnDone
        cpx #13
        bcc SettleOpposite
        bcs TurnDone
SettleBottom
        cpx #6
        bcs TurnDone
SettleOpposite
        lda #12
        sec
        sbc sowpos
        tax
        lda board,x
        bne SettleCapture
        lda rules
        and #R_EMPTYCAP
        beq TurnDone
SettleCapture
        lda #S_FLASH
        sta state
        lda #FLASH_TIME
        sta timer
        rts

FlashWait
        dec timer
        bne SowDone
        lda #12                 ; the opposite stones and the landing stone go to the store
        sec
        sbc sowpos
        tax
        lda board,x
        clc
        adc #1
        sta hand
        lda #0
        sta board,x
        ldx sowpos
        sta board,x
        jsr OwnStore
        lda board,x
        clc
        adc hand
        sta board,x
        lda #0
        sta hand
        ; falls through

TurnDone
        lda turn
        eor #1
        sta turn
MoveDone
        jsr CheckEnd
        bcc NextTurn
        rts
NextTurn
        lda turn
        beq NextPick
        bit SWCHB               ; N = two players
        bmi NextPick
        lda #S_CPU
        sta state
        lda #AI_DELAY
        sta timer
        rts
NextPick
        jmp EnterPick

; if either side has no stones the game is over: carry set, leftovers swept into a store
CheckEnd
        lda #0
        ldx #5
EndBottom
        clc
        adc board,x
        dex
        bpl EndBottom
        tay                     ; Y = stones in player 1's pits
        lda #0
        ldx #5
EndTop
        clc
        adc board+7,x
        dex
        bpl EndTop              ; A = stones in the top pits
        cpy #0
        beq EndOver
        cmp #0
        beq EndOver
        clc
        rts
EndOver
        sta hand                ; top stones
        lda rules
        and #R_EMPTIER
        beq EndOwners
        cpy #0                  ; whoever ran out takes the others
        bne EndTopEmptied
        lda board+6
        clc
        adc hand
        sta board+6
        jmp EndClear
EndTopEmptied
        tya
        clc
        adc board+13
        sta board+13
        jmp EndClear
EndOwners
        tya
        clc
        adc board+6
        sta board+6
        lda hand
        clc
        adc board+13
        sta board+13
EndClear
        lda #0
        sta hand
        ldx #5
EndZero
        sta board,x
        sta board+7,x
        dex
        bpl EndZero
        lda #S_OVER
        sta state
        sec
        rts
