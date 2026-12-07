; The computer plays the top side: one candidate pit a frame, then it moves.
;   100  the last stone reaches its store (another turn); 200 on hard
;   50+n a capture of n stones (n at most 40)
;   else the stones it gains
; Hard adds 100 - (your best reply / 2). Random choice among equals.

aibase  = gfx+20                ; scratch, one frame long
aireply = gfx+21
aiq     = gfx+22

AiStart
        lda #7
        sta aiidx
        lda #0
        sta aibest
        lda #S_CPU
        sta state
        lda #AI_DELAY
        sta timer
        rts

AiStep
        lda timer
        beq AiThink
        dec timer
        rts
AiThink
        ldx aiidx
        cpx #13
        bcc AiLook
        ldx aibest
        jmp StartSow
AiLook
        lda board,x
        beq AiNext
        txa
        ldx #1
        jsr Simulate            ; A = landing, Y = captured, carry = another turn
        bcc AiNoExtra
        lda #100
        bit SWCHB               ; V = left difficulty A = hard
        bvc AiScored
        lda #200
        bne AiScored
AiNoExtra
        tya
        beq AiGain
        cmp #40
        bcc AiCapture
        lda #40
AiCapture
        clc
        adc #50
        bne AiHard
AiGain
        lda sim+13
        sec
        sbc board+13
AiHard
        bit SWCHB
        bvc AiScored
        sta aibase
        jsr AiReply             ; A = your best reply
        lsr
        eor #$FF
        sec
        adc #100                ; 100 - reply / 2
        clc
        adc aibase
AiScored
        sta aibase
        ldx aibest
        beq AiTake              ; the first one found
        cmp aiscore
        beq AiTie
        bcc AiNext
        bcs AiTake
AiTie
        jsr Random
        and #1
        beq AiNext
AiTake
        lda aiidx
        sta aibest
        lda aibase
        sta aiscore
AiNext
        inc aiidx
        rts

; your best single move on the board in sim: 100 another turn, 50+n a capture of n
AiReply
        lda #0
        sta aireply
        ldx #5
AiReplyPit
        lda sim,x
        beq AiReplyNext
        cmp #13
        bcs AiReplyNext
        stx aiq
        clc
        adc aiq                 ; where it lands
        cmp #13
        bcc AiReplyLand
        sbc #13
AiReplyLand
        cmp #6
        bcc AiReplyOwn
        bne AiReplyNone
        lda rules
        and #R_NOEXTRA
        bne AiReplyNone
        lda #100
        bne AiReplyKeep
AiReplyOwn
        tay                     ; Y = an empty pit of yours?
        lda rules
        and #R_NOCAP
        bne AiReplyNone
        lda.wy sim,y
        bne AiReplyNone
        sty aiq
        lda #12
        sec
        sbc aiq
        tay
        lda.wy sim,y
        bne AiReplyTake
        lda rules
        and #R_EMPTYCAP
        beq AiReplyNone
        lda #0
AiReplyTake
        clc
        adc #1                  ; your stone too
        cmp #40
        bcc AiReplyCapped
        lda #40
AiReplyCapped
        clc
        adc #50
AiReplyKeep
        cmp aireply
        bcc AiReplyNext
        sta aireply
        bcs AiReplyNext
AiReplyNone
AiReplyNext
        dex
        bpl AiReplyPit
        lda aireply
        rts
