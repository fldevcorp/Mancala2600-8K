# Mancala 8K for the Atari 2600

6502 assembly, 8K (F8), NTSC. Kalah with 32 game variations, shaded pebble graphics, joystick or
paddle. How to play: `MANUAL.md`. Design and plan: `docs/superpowers/`. Status: `TODO.md`.
The first version (batari Basic, 4K) is in `..\Mancala`.

## Build, run, test
- `.\build.bat` builds `bin\mancala.bin`; `.\build.bat run` also opens it in Stella.
  Needs Python, `wasmtime` and batari Basic's folder `C:\batari\bB` (only for its DASM and `vcs.h`).
- `python -m unittest discover -s tests` (about 2 minutes; build first). Needs `pip install py65`.
- `python tests/soak.py [seed] [actions]` plays random games and checks every move.
- Paddle in Stella: set the left controller to paddles (Options, Game Properties, Controllers);
  the mouse is the knob.

## Code
| File | What is in it |
|---|---|
| `src/mancala.asm` | constants, RAM, banks, bank switch, frame loop |
| `src/kernel.asm` | screen routine, paddle sampling, positioning |
| `src/show.asm` | game state to what the screen shows |
| `src/sound.asm` | sounds |
| `src/tables.asm` | made by `tools/gentables.py`: the pictures for counts 0-72 |
| `src/game.asm` | input, menu, states, joystick and paddle |
| `src/rules.asm` | sowing, capture, game end, move simulation |
| `src/ai.asm` | computer player |
| `tests/model.py` | the rules and the computer's scoring again in Python, as a referee |
| `tests/vcs.py` | headless console that rebuilds the picture from the video chip writes |

## How it fits together
- **Two halves.** Only one 4K half is visible at a time. The second holds the screen, display and
  sound; the first holds the game. `CallGame` sits at the same address in both and switches over.
  They share only RAM.
- **Frame.** `Show` runs before the picture, one step of game logic and the sound after it. The
  computer looks at one pit per frame. Nothing waits in a loop.
- **Screen.** Two sprites shown three times each give six columns. Every `sta WSYNC` in
  `kernel.asm` is one scanline, so its line counts must not change; `tests/test_screen.py` checks
  where things land.
- **RAM.** 128 bytes. `gfx` (30 bytes) holds the row being drawn and doubles as scratch outside
  the picture.
- **ROM free:** about 2.6K in the game half, about 350 bytes in the screen half.

## Paddle
The picture looks at the paddle 51 times; the count before it charges picks the column
(`PadSteps`). A reading of 3 or more switches to paddle mode; joystick fire, up or down switches
back.

## Not verified
A real console or CRT. The paddle has only been tested in the headless harness, not in Stella or
on hardware: its feel and the width of each column's zone may need tuning.
