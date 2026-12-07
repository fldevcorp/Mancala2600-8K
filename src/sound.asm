; Plays sfx while sfxtime counts down. Pitches follow the first version's beeps.
SoundStep
        lda sfxtime
        bne SoundOn
        sta AUDV0
        rts
SoundOn
        dec sfxtime             ; A still holds the time before this frame
        ldx sfx
        ldy #4                  ; a clear tone
        cpx #SFX_LOSE
        bcc SoundWave
        ldy #12                 ; a low one for losing and ties
SoundWave
        sty AUDC0
        cpx #SFX_TICK
        bne SoundNotTick
        lda hand                ; higher as the hand empties
        clc
        adc #6
        cmp #32
        bcc SoundSet
        lda #31
        bne SoundSet
SoundNotTick
        cpx #SFX_CAPTURE
        bcs SoundNotSteps
        lsr                     ; bank and extra turn: rising steps, time / 4 * 3 + 5
        lsr
        sta gfx
        asl
        adc gfx
        adc #5
        bne SoundSet
SoundNotSteps
        bne SoundNotCapture
        lsr                     ; a chirp
        lsr
        clc
        adc #8
        bne SoundSet
SoundNotCapture
        cpx #SFX_WIN
        bne SoundNotWin
        lsr                     ; rises in steps: time / 8 * 3 + 6
        lsr
        lsr
        sta gfx
        asl
        adc gfx
        adc #6
        bne SoundSet
SoundNotWin
        cpx #SFX_LOSE
        bne SoundTie
        lsr                     ; falls in steps: 21 - time / 16 * 3
        lsr
        lsr
        lsr
        sta gfx
        asl
        adc gfx
        eor #$FF
        sec
        adc #21
        bne SoundSet
SoundTie
        lda #24
SoundSet
        sta AUDF0
        lda #8
        sta AUDV0
        rts
