; Mancala for the Atari 2600, 8K F8. See README.md and docs/superpowers/.
; Second 4K: frame loop, screen, display and sound. First 4K: the game itself.
; The two halves talk only through the RAM below.
        processor 6502
        include "vcs.h"

S_MENU  = 0
S_PICK  = 1             ; a person is choosing a pit
S_SOW   = 2
S_FLASH = 3             ; a capture is being shown
S_CPU   = 4
S_OVER  = 5

R_NOCAP    = 1
R_EMPTYCAP = 2
R_NOEXTRA  = 4
R_EMPTIER  = 8

SFX_TICK    = 1         ; bank 0 sets sfx and sfxtime, bank 1 plays them
SFX_BANK    = 2
SFX_EXTRA   = 3
SFX_CAPTURE = 4
SFX_WIN     = 5
SFX_LOSE    = 6
SFX_TIE     = 7

PADDLE_SAMPLES = 51     ; places in the picture that look at the paddle

BLANKNUM = 73           ; a count that draws nothing
CPU_HUE  = $40          ; red
YOUR_HUE = $C0          ; green

        SEG.U ram
        org $80
; ---- game state
board   ds 14           ; 0-5 your pits, 6 your store, 7-12 their pits, 13 their store
game    ds 1            ; 0-31
rules   ds 1
state   ds 1
turn    ds 1            ; 0 = player 1 (bottom), 1 = player 2 or computer (top)
cur     ds 1            ; cursor column, 0-5 left to right
hand    ds 1
sowpos  ds 1
timer   ds 1
land    ds 1            ; pit the last stone would reach, $FF none
landcap ds 1            ; that move would capture
sfx     ds 1
sfxtime ds 1
pad     ds 1
newpad  ds 1
prevpad ds 1
padflags ds 1
frames  ds 1
rand    ds 1
rand16  ds 1
aiidx   ds 1            ; computer: pit being looked at, best so far and its score
aibest  ds 1
aiscore ds 1
padcnt  ds 1            ; paddle samples still uncharged in the last picture
padsel  ds 1            ; which paddle is being read, 0 or 1
; ---- the picture: written by Show, read by the screen routine
disp    ds 12           ; counts, top row left to right then bottom row
dstore  ds 2            ; top and bottom store
cstore  ds 2            ; their colors
curband ds 1            ; cursor bar: 0 none, 1 under the top row, 2 under the bottom row
curx    ds 1
markband ds 1           ; landing square: 0 none, 1 above the top row, 2 above the bottom row
markx   ds 1
markcolor ds 1
shade   ds 7            ; colors of the row being drawn
row     ds 1            ; 0 or 6: which half of disp
gfx     ds 30           ; shapes of the row being drawn; scratch outside the picture
vars_end

; ---------------------------------------------------------------------------
        SEG code

        org $0000
        rorg $F000
        .byte 0                 ; anchors the file

        include "game.asm"
        include "rules.asm"
        include "ai.asm"

; the same bytes at the same place in both halves: switching banks carries on in the other one
        org $0FD0
        rorg $FFD0
        lda $FFF8
        jsr Logic
        lda $FFF9
        rts

        org $0FE8
        rorg $FFE8
        lda $FFF9               ; select the second half; the next instruction is read from there
        jmp Start

        org $0FFC
        rorg $FFFC
        .word $FFE8
        .word $FFE8

        org $1000
        rorg $F000

Start
        sei
        cld
        ldx #0
        txa
Clear   dex
        txs
        pha
        bne Clear
        lda #3                  ; three copies of each sprite
        sta NUSIZ0
        sta NUSIZ1

Frame
        lda #$82                ; bit 7: hold the paddle capacitors empty until the picture
        sta VBLANK
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #43                 ; the picture must not start earlier: a TV would cut it off
        sta TIM64T
        lda #0
        sta VSYNC
        jsr Show
        jsr PositionSprites
WaitVB  lda INTIM
        bne WaitVB
        sta WSYNC
        sta VBLANK

        lda #228                ; 228 * 64 cycles = 192 lines
        sta TIM64T
        jsr Picture
WaitPic lda INTIM
        bne WaitPic
        sta WSYNC

        lda #$82
        sta VBLANK
        lda #37
        sta TIM64T
        jsr CallGame            ; one step of the game
        jsr SoundStep
        inc frames
WaitOS  lda INTIM
        bne WaitOS
        sta WSYNC
        jmp Frame

        include "kernel.asm"
        include "show.asm"
        include "sound.asm"
        include "tables.asm"

        org $1FD0
        rorg $FFD0
CallGame
        lda $FFF8               ; into the first half
        jsr Logic
        lda $FFF9               ; and back
        rts

        org $1FE8
        rorg $FFE8
        lda $FFF9
        jmp Start

        org $1FFC
        rorg $FFFC
        .word $FFE8
        .word $FFE8
