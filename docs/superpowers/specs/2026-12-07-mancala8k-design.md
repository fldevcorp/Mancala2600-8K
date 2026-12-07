# Mancala 8K - design

Date: 2026-12-07. Status: waiting for the owner's approval.

"Owner" marks what the owner asked for or picked. "My call" marks what was filled in and can be changed.

## Intent
A better looking, better playing Mancala for the Atari 2600, built fresh now that the first version
(`..\Mancala`, batari Basic, 4K) has proven the rules. Owner: optimize for gameplay and visual
appeal, use an 8K cartridge, offer rule variations, and take the paddle as well as the joystick if
that is cheap.

## Goals
- A board that looks like Mancala: pebbles in pits, exact counts always readable.
- 32 game variations picked by game number.
- The player can see what a move will do before making it.
- Joystick or paddle, 1 or 2 players, easy or hard.

## Non-goals
Avalanche, fewest-wins, Oware (possible later). PAL. Music. Changes to the first version.

## Anti-goals
- Counts that are hard to read, for the sake of decoration.
- A picture that jumps, rolls or drops lines while sowing or while the computer thinks.

## Approaches
- **6502 assembly with the P.E.G.S. screen technique (picked).** Fine shaded graphics in six
  columns; the technique and a headless test harness already exist in `..\PEGS`. Cost: a rewrite.
- 8K batari Basic: less work and more room, but the same blocky playfield board.
- batari Basic rules with a custom screen routine: two tool styles fighting over RAM and timing.

Look: **pebbles plus count (owner)**, over large shaded numbers alone.

## Constraints
- NTSC, 262 lines every frame. 8K F8 cartridge. 128 bytes RAM including the stack.
- Build like P.E.G.S.: DASM run by `wasmtime`, `build.bat`, `build.bat run` opens Stella.
- Local git repository. No remote unless the owner asks.

## The screen
The still mock-up in `_other\mockup\` is the reference (owner approved changes included).

Top to bottom: computer's store (red, left, two digits), computer's six pits (red, pit nearest
its store at the left), marker band, your six pits (green), cursor band, your store (green,
right). Vertical spacing stays as in the mock-up (owner).

- A pit is a pile of pebbles on a bowl, with the count below. At most 12 pebbles; the number
  carries the rest (up to 72).
- Empty pit: bare bowl and a faint dotted zero (owner: dimmer; the dots are my call because all
  numbers in a row share one color).
- Cursor: yellow bar under the chosen pit.
- Landing marker: small square just above the row where the last stone would land, cycling
  rainbow colors (owner). My calls:
  - Landing in your row or the computer's row: the square sits above that row.
  - Landing in a store: that store's number cycles rainbow instead.
  - The move would capture: the square also blinks.
  - Shown only while a person is choosing.
- Player 2 (top row) has the cursor bar and the same markers, mirrored for that side (my call).

## Playing (my calls unless marked)
- Sowing is shown one stone at a time, with a rising tick; a stone into a store has its own sound.
- Capture: the two pits flash, with a chirp. Extra turn: a short rising tune.
- Game over: the winner's store blinks (both on a tie) with a win, lose or tie sound. Fire starts
  the same game again.
- Rules otherwise as in the first version: counter-clockwise, skip the opponent's store, the game
  ends when either side's pits are all empty (checked after each move).

## Game matrix
Game Select steps through 1-32 (owner: an Atari-style matrix; the choice of sets is my call).

| Rule set | Capture | Extra turn | Leftovers | 4 stones | 3 stones | 5 stones | 6 stones |
|---|---|---|---|---|---|---|---|
| Classic | standard | yes | owner | 1 | 9 | 17 | 25 |
| No capture | off | yes | owner | 2 | 10 | 18 | 26 |
| No extra turn | standard | no | owner | 3 | 11 | 19 | 27 |
| Beginner | off | no | owner | 4 | 12 | 20 | 28 |
| Greedy | empty too | yes | owner | 5 | 13 | 21 | 29 |
| Greedy, no extra turn | empty too | no | owner | 6 | 14 | 22 | 30 |
| Clean sweep | standard | yes | emptier | 7 | 15 | 23 | 31 |
| Wild | empty too | yes | emptier | 8 | 16 | 24 | 32 |

- **Standard capture:** your last stone lands in an empty pit on your side and the opposite pit
  has stones: both go to your store.
- **Empty too:** the same, but your stone goes to your store even if the opposite pit is empty.
- **No extra turn:** ending in your store passes the turn.
- **Leftovers:** at game end the remaining stones go to the **owner** of that side, or to the
  **emptier**, the player whose side ran out.

So `game - 1` gives the rule set (remainder by 8) and the stone count (4, 3, 5, 6 by block of 8).

## Menu and switches
- Power on and Game Select show the menu: the game number where the computer's store sits, and
  the board filled with that game's starting stones. The rules are read from the matrix in the
  manual, as with period cartridges (my call).
- Game Select or joystick left/right changes the number (the paddle does not). Fire starts.
- Game Reset restarts the current game. Select during a game returns to the menu.
- Left difficulty: B easy, A hard. Right difficulty: B one player, A two players. Same as the
  first version.

## Controls
- Joystick: left/right moves between non-empty pits, fire sows.
- Paddle (owner, if cheap): the knob picks one of the six pits, its button sows. The cursor may
  rest on an empty pit; the button then does nothing and no landing marker shows.
  - Detected by itself: a paddle makes its input charge within a frame, a joystick never does.
  - It has to be told apart because the paddle button is on the same wire as joystick right.
  - Read once between rows of graphics; six positions need little precision. A little
    hysteresis stops the cursor flickering between pits.
  - Paddles go in the left port. With two players, player 2 uses the second paddle of that pair.
  - Estimate: under 100 bytes. Not yet measured. If it will not fit the screen timing, stop and
    ask the owner.

## Computer player
Same strategy as the first version, made aware of the game's rules:
- Prefer an extra turn, then the biggest capture, then stones into its store; random ties.
- Hard also looks at your best reply.
- No capture: captures score nothing. Empty too: a lone landing stone counts as a capture.
  No extra turn: ending in the store counts only as a stone gained.
- Leftover rule: ignored by the computer (a known simplification).
- It thinks in steps spread over frames.

## Verification
- Headless tests (from the P.E.G.S. harness) for every rule in the matrix, the stone total, frame
  length, stack depth, and what the screen shows.
- A random soak across all 32 games.
- Stella screenshots, then the owner's play-test. A real console and CRT are not verified.

## Left to the builder
Bank split, RAM layout, exact sound values, color shades, timing constants, README and manual
layout.
