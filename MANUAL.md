# Mancala - instructions

## The board
- **Bottom row (green)** is yours, with your store at the bottom right.
- **Top row (red)** belongs to the computer or player 2, with their store at the top left.
- Each pit shows its stones as pebbles and a number. The pile stops at 12 pebbles; the number
  keeps counting. A faint dotted zero is an empty pit.

## Starting
The menu shows the **game number** (top left) and the board as that game starts.
- Game Select, or joystick left/right: change the number (1-32).
- Fire: play.

## Playing
- Joystick left/right moves the yellow bar to a pit with stones. Fire sows it.
- The small rainbow square shows where your **last stone** will land.
  - It **blinks** when the move would capture.
  - When the last stone would land in a store, that store's number turns rainbow instead.
- Stones go one at a time to the right along your row, into your store, then along the other row.
  The other player's store is skipped.
- When either side's pits are all empty the game ends. The winner's store blinks (both on a tie).
  Fire plays the same game again; Game Select goes to the menu.

## Console
| Control | Does |
|---|---|
| Game Reset | restarts the current game; on the menu, starts the shown game |
| Game Select | back to the menu |
| Left difficulty | **B** easy, **A** hard |
| Right difficulty | **B** one player, **A** two players |

With two players, player 2 uses the right joystick port and plays the top row.

## Paddle
Plug paddles into the **left** port. **Turn the knob** to wake it, then it picks the pit and its
button sows. Turn the knob before pressing the button: until then the console cannot tell the
button from joystick right. With two players, player 2 uses the other paddle of the pair.
To go back to a joystick, plug it in and press fire.

## Game matrix
| Rule set | Capture | Extra turn | Leftovers go to | 4 stones | 3 stones | 5 stones | 6 stones |
|---|---|---|---|---|---|---|---|
| Classic | standard | yes | owner | 1 | 9 | 17 | 25 |
| No capture | off | yes | owner | 2 | 10 | 18 | 26 |
| No extra turn | standard | no | owner | 3 | 11 | 19 | 27 |
| Beginner | off | no | owner | 4 | 12 | 20 | 28 |
| Greedy | empty too | yes | owner | 5 | 13 | 21 | 29 |
| Greedy, no extra turn | empty too | no | owner | 6 | 14 | 22 | 30 |
| Clean sweep | standard | yes | emptier | 7 | 15 | 23 | 31 |
| Wild | empty too | yes | emptier | 8 | 16 | 24 | 32 |

- **Standard capture:** your last stone lands in an empty pit on your side and the opposite pit has
  stones. Both go to your store.
- **Empty too:** the same, but your stone goes to your store even if the opposite pit is empty.
- **Extra turn:** if your last stone lands in your store, you go again.
- **Leftovers:** at the end, the stones still in pits go to the **owner** of that side, or to the
  **emptier**, the player whose side ran out.
