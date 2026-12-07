; Kalah and its variations: sowing one stone at a time, capture, extra turn, the end of the game.

SOW_DELAY  = 6          ; frames per stone
FLASH_TIME = 48         ; a capture: 6 blinks of 8 frames
AI_DELAY   = 30

; scratch: the picture buffer is free outside the picture
sim     = gfx                   ; a copy of the board
SIMBASE = gfx - board
cpos    = gfx+14
cside   = gfx+15
cbase   = gfx+16
srem    = gfx+17
slap    = gfx+18
sget    = gfx+19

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
        lda turn
        sta cside
        ldx sowpos
        jsr NextPit
        stx sowpos
        inc board,x
        lda #SFX_TICK
        jsr PlaySound
        ldx sowpos
        cpx #6
        beq SowBank
        cpx #13
        bne SowCount
SowBank
        lda #SFX_BANK
        jsr PlaySound
SowCount
        dec hand
        bne SowDone
        jmp Settle
SowDone
        rts

; X = a pit, cside = who is sowing -> X = where the next stone goes
NextPit
        inx
        cpx #14
        bcc NextNoWrap
        ldx #0
NextNoWrap
        lda cside
        bne NextTop
        cpx #13                 ; player 1 skips their store
        bne NextDone
        ldx #0
        rts
NextTop
        cpx #6                  ; and they skip yours
        bne NextDone
        ldx #7
NextDone
        rts

; A = sound
PlaySound
        sta sfx
        tax
        lda SfxLength-1,x
        sta sfxtime
        rts
SfxLength       .byte 2,8,20,40,30,60,30

; Does the last stone, now in cpos, capture? cside = mover, cbase = 0 for the board or SIMBASE.
; Carry set if so, with A = the stones it takes (the opposite pit and itself).
CaptureTest
        lda rules
        and #R_NOCAP
        bne CapNo
        ldx cpos
        lda cside
        beq CapBottom
        cpx #7                  ; on the mover's side: pits 7-12
        bcc CapNo
        cpx #13
        bcs CapNo
        bcc CapMine
CapBottom
        cpx #6                  ; or 0-5
        bcs CapNo
CapMine
        txa
        clc
        adc cbase
        tax
        lda board,x
        cmp #1                  ; it was empty
        bne CapNo
        lda #12
        sec
        sbc cpos
        clc
        adc cbase
        tax
        lda board,x
        bne CapYes
        lda rules
        and #R_EMPTYCAP
        beq CapNo
        lda #0
CapYes
        clc
        adc #1
        sec
        rts
CapNo
        clc
        rts

; Play pit A for side X on a copy of the board (sim).
; Returns A = where the last stone lands, Y = stones captured, carry = another turn.
Simulate
        sta cpos
        stx cside
        ldx #13
SimCopy
        lda board,x
        sta sim,x
        dex
        bpl SimCopy
        ldx cpos
        lda sim,x
        ldy #0                  ; whole laps of 13
SimLaps
        cmp #13
        bcc SimRest
        sbc #13
        iny
        bne SimLaps
SimRest
        sta srem
        lda #0
        sta sim,x
        sty slap
        tya
        beq SimWalk
        ldy #13                 ; the store a side never sows into
        lda cside
        beq SimSkipSet
        ldy #6
SimSkipSet
        sty sget
        ldx #13
SimAdd
        cpx sget
        beq SimSkip
        lda sim,x
        clc
        adc slap
        sta sim,x
SimSkip
        dex
        bpl SimAdd
SimWalk
        ldx cpos                ; with nothing left over, the last stone is back where it began
        ldy srem
        beq SimLanded
SimStone
        jsr NextPit
        inc sim,x
        dey
        bne SimStone
SimLanded
        stx cpos
        lda #0
        sta sget
        ldy #6
        lda cside
        beq SimOwnSet
        ldy #13
SimOwnSet
        sty slap                ; the mover's store
        cpx slap
        bne SimCapture
        ldy #0
        lda rules
        and #R_NOEXTRA
        bne SimNoExtra
        lda cpos
        sec
        rts
SimNoExtra
        lda cpos
        clc
        rts
SimCapture
        lda #SIMBASE
        sta cbase
        jsr CaptureTest
        bcc SimResult
        sta sget
        lda #12
        sec
        sbc cpos
        tax
        lda #0
        sta sim,x
        ldx cpos
        sta sim,x
        ldx slap
        lda sim,x
        clc
        adc sget
        sta sim,x
SimResult
        ldy sget
        lda cpos
        clc
        rts

; where would the pit under the cursor end? For the landing square.
Preview
        lda state
        cmp #S_PICK
        bne PreviewDone
        bit SWCHB               ; N = right difficulty A = no hints
        bmi PreviewNone
        jsr CurPit
        lda board,x
        beq PreviewNone
        txa
        ldx turn
        jsr Simulate
        sta land
        sty landcap
PreviewDone
        rts
PreviewNone
        lda #$FF
        sta land
        lda #0
        sta landcap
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
        lda #SFX_EXTRA          ; same player again
        jsr PlaySound
        jmp MoveDone
SettleBoard
        lda sowpos
        sta cpos
        lda turn
        sta cside
        lda #0
        sta cbase
        jsr CaptureTest
        bcc TurnDone
        lda #S_FLASH
        sta state
        lda #FLASH_TIME
        sta timer
        lda #SFX_CAPTURE
        jmp PlaySound

FlashWait
        dec timer
        beq FlashOver
        rts
FlashOver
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
        lda game
        cmp #TWO_PLAYERS
        bcs NextPick
        jmp AiStart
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
        lda #SFX_WIN            ; as player 1 hears it
        ldx board+6
        cpx board+13
        beq EndTie
        bcs EndSound
        lda #SFX_LOSE
        bne EndSound
EndTie
        lda #SFX_TIE
EndSound
        jsr PlaySound
        jsr ReadInput           ; a button already down does not restart
        sec
        rts
