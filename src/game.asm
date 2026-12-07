; One step of the game, once a frame, in overscan. First 4K.

PAD_LEFT   = $01
PAD_RIGHT  = $02
PAD_FIRE   = $04
PAD_SELECT = $08
PAD_RESET  = $10

Logic
        jsr WhichPaddle
        jsr ReadInput
        lda state
        beq Menu                ; S_MENU = 0
        lda newpad
        and #PAD_SELECT
        beq NoSelect
        jmp ToMenu
NoSelect
        lda newpad
        and #PAD_RESET
        beq NoReset
        jmp NewGame
NoReset
        lda state
        cmp #S_PICK
        bne NotPick
        lda turn                ; player 2's seat was just given to the computer?
        beq PickPerson
        bit SWCHB
        bmi PickPerson
        jmp AiStart
PickPerson
        jsr PickStep
        jmp Preview
NotPick
        cmp #S_CPU
        bne NotCpu
        jmp AiStep
NotCpu
        cmp #S_SOW
        bne NotSow
        jmp SowWait
NotSow
        cmp #S_FLASH
        bne NotFlash
        jmp FlashWait
NotFlash
        cmp #S_OVER
        beq OverStep
        rts

; the finished board stays until a new press of fire
OverStep
        lda newpad
        and #PAD_FIRE
        beq OverDone
        jmp NewGame
OverDone
        rts

Menu
        jsr Random              ; so that every game starts differently
        lda newpad
        and #PAD_RIGHT|PAD_SELECT
        beq MenuNoUp
        inc game
MenuNoUp
        lda newpad
        and #PAD_LEFT
        beq MenuNoDown
        dec game
MenuNoDown
        lda game
        and #31
        sta game
        lda newpad
        and #PAD_FIRE|PAD_RESET
        bne NewGame
        ; falls through: the board shows this game's starting stones

; the board as this game starts
FillBoard
        lda game
        lsr
        lsr
        lsr
        tax
        lda StoneTable,x
        ldx #13
FillLoop
        sta board,x
        dex
        bpl FillLoop
        lda #0
        sta board+6
        sta board+13
        rts

NewGame
        jsr FillBoard
        lda game
        and #7
        tax
        lda RuleTable,x
        sta rules
        lda #0
        sta turn
        sta cur
        sta sfx
        sta sfxtime
        ; falls through

; the side in `turn` gets to choose
EnterPick
        lda #S_PICK
        sta state
        jsr SelectPaddle
        jsr ReadInput           ; a button already down does not count as a press
        jsr FixCursor
        jmp Preview

ToMenu
        lda #S_MENU
        sta state
        sta sfx
        sta sfxtime
        jmp FillBoard

StoneTable      .byte 4,3,5,6
RuleTable       .byte 0, R_NOCAP, R_NOEXTRA, R_NOCAP|R_NOEXTRA
                .byte R_EMPTYCAP, R_EMPTYCAP|R_NOEXTRA, R_EMPTIER, R_EMPTYCAP|R_EMPTIER

; a person is choosing: left/right moves to the next pit that has stones
PickStep
        bit padflags
        bpl PickStick
        jsr PaddleCursor
        jmp PickFire
PickStick
        lda newpad
        and #PAD_LEFT
        beq PickNotLeft
        ldy #$FF                ; left wins if both
        bne PickMove
PickNotLeft
        lda newpad
        and #PAD_RIGHT
        beq PickFire
        ldy #1
PickMove
        sty timer               ; the step
        ldy #6
PickNext
        lda cur
        clc
        adc timer
        bpl PickNoWrapLow
        lda #5
PickNoWrapLow
        cmp #6
        bcc PickStore
        lda #0
PickStore
        sta cur
        jsr CurPit
        lda board,x
        bne PickDone
        dey
        bne PickNext
PickDone
        rts

PickFire
        lda newpad
        and #PAD_FIRE
        beq PickDone
        jsr CurPit
        lda board,x
        beq PickDone
        jmp StartSow

; X = board pit under the cursor
CurPit
        ldx cur
        lda turn
        beq CurPitDone
        lda #12
        sec
        sbc cur
        tax
CurPitDone
        rts

; keep the cursor on a pit with stones: if it is on an empty one, take the leftmost
FixCursor
        jsr CurPit
        lda board,x
        bne FixDone
        sta cur                 ; A = 0
FixLoop
        jsr CurPit
        lda board,x
        bne FixDone
        inc cur
        lda cur
        cmp #6
        bcc FixLoop
        lda #0
        sta cur
FixDone
        rts

; pad = buttons down for the side to move, newpad = pressed since last frame
ReadInput
        lda SWCHA               ; joystick 1 in bits 4-7, joystick 2 in bits 0-3, low = pushed
        ldx INPT4
        ldy state
        beq InputOne            ; the menu and a finished game listen to joystick 1
        cpy #S_OVER
        beq InputOne
        ldy turn
        beq InputOne
        bit SWCHB               ; N = right difficulty A = two players
        bpl InputOne
        asl
        asl
        asl
        asl
        ldx INPT5
InputOne
        eor #$FF                ; now bit 7 = right, bit 6 = left, high = pushed
        ldy #0
        bit padflags
        bpl InputStick
        lda SWCHA               ; both paddle buttons are on port 1
        eor #$FF
        ldx padsel              ; paddle buttons: paddle 0 on the right wire, paddle 1 on the left
        beq InputPaddle
        asl
InputPaddle
        ldx #$80
        asl
        bcc InputNoFire
        ldx #0
        beq InputNoLeft         ; X = pressed -> fire below
InputStick
        asl
        bcc InputNoRight
        ldy #PAD_RIGHT
InputNoRight
        asl
        bcc InputNoLeft
        iny                     ; PAD_LEFT = 1
InputNoLeft
        txa
        bmi InputNoFire
        tya
        ora #PAD_FIRE
        tay
InputNoFire
        lda SWCHB
        lsr                     ; carry = Reset, low = pressed
        bcs InputNoReset
        tax
        tya
        ora #PAD_RESET
        tay
        txa
InputNoReset
        lsr                     ; carry = Select
        bcs InputNoSelect
        tya
        ora #PAD_SELECT
        tay
InputNoSelect
        sty pad
        lda prevpad
        eor #$FF
        and pad
        sta newpad
        lda pad
        sta prevpad
        rts

; 16 bit xorshift. A = next number. Zero would stick, so it is replaced.
Random
        lda rand
        ora rand16
        bne RandomStep
        inc rand
RandomStep
        lda rand16
        lsr
        lda rand
        ror
        eor rand16
        sta rand16
        ror
        eor rand
        sta rand
        eor rand16
        sta rand16
        rts

; player 2's turn in a two player game reads the second paddle
SelectPaddle
        ldx #0
        lda state
        beq SelectSet           ; the menu
        cmp #S_OVER
        beq SelectSet
        lda turn
        beq SelectSet
        bit SWCHB
        bpl SelectSet
        inx
SelectSet
        stx padsel
        rts

; Paddle or joystick? A paddle shows itself by charging part way through the picture. A joystick
; never charges, and a pad that holds the line high charges at once. Joystick fire, up or down,
; which no paddle can send, goes back to the joystick.
WhichPaddle
        jsr SelectPaddle
        lda INPT4
        bpl WhichStick
        lda SWCHA
        and #$30
        cmp #$30
        bne WhichStick
        lda padcnt
        cmp #3
        bcc WhichDone
        cmp #PADDLE_SAMPLES
        bcs WhichDone
        lda #$80
        sta padflags
WhichDone
        rts
WhichStick
        lda #0
        sta padflags
        rts

; the knob picks the column; one sample of slack keeps it from flickering between two
PaddleCursor
        lda padcnt
        jsr PadZone
        cpx cur
        beq PaddleDone
        bcc PaddleLeft
        lda padcnt
        clc
        adc #1
        jsr PadZone
        cpx cur
        bcc PaddleDone
        stx cur
        rts
PaddleLeft
        lda padcnt
        sec
        sbc #1
        jsr PadZone
        cpx cur
        bcs PaddleDone
        stx cur
PaddleDone
        rts

; A = samples before it charged -> X = column. A quick charge is the right end.
PadZone
        ldx #5
        ldy #0
PadZoneNext
        cmp PadSteps,y
        bcc PadZoneDone
        dex
        iny
        cpy #5
        bne PadZoneNext
PadZoneDone
        rts
PadSteps        .byte 11,20,30,33,40
