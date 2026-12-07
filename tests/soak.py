"""python tests/soak.py [seed] [actions] - plays random games and checks, as it goes: 262 line
frames, no stones lost, the stack clear of the variables, spare time after game logic, and every
finished move against the referee. Fire, sticks, paddles, switches, Select and Reset at random."""
import random
import sys

import model
from util import S_MENU, S_PICK, S_SOW, S_FLASH, S_CPU, S_OVER, STONES, ram_board
from vcs import VCS


def main(seed=1, actions=3000):
    rng = random.Random(seed)
    v = VCS()
    v.run(5)
    pending = None              # (expected board, over, next side) of the move being sown
    settled = ram_board(v)      # the board when somebody was last choosing
    games, moves, checked_frames = set(), 0, 5

    def fail(what):
        raise AssertionError(f'seed {seed} action {n}: {what}; board {ram_board(v)}, state '
                             f'{v.peek("state")}, game {v.peek("game") + 1}')

    for n in range(actions):
        state = v.peek('state')
        roll = rng.random()
        side = v.peek('turn')
        two = v.hard_right
        stick = ('p2' if two and side == 1 and state not in (S_MENU, S_OVER) else '')
        if state == S_MENU:
            v.poke('game', rng.randrange(32))
            v.run(1)
            button = 'fire'
        elif state == S_OVER and roll < 0.7:
            button = 'select'                       # on to another game number
        elif roll < 0.012:
            button = rng.choice(('select', 'reset'))
        elif roll < 0.02:
            v.hard_right = not v.hard_right
            button = None
        elif roll < 0.03:
            v.hard_left = not v.hard_left
            button = None
        elif roll < 0.04:
            v.paddle = [rng.choice((None, rng.randrange(3, 190))) for _ in range(2)]
            button = None
        elif state in (S_PICK, S_OVER):
            if v.peek('padflags') & 0x80:
                v.paddle[v.peek('padsel')] = rng.randrange(3, 190)
                v.run(2)
                button = rng.choice(('pfire0', 'pfire1', 'fire'))
            else:
                button = stick + rng.choice(('left', 'right', 'fire', 'fire'))
        else:
            button = None

        v.hold(*([button] if button else []))
        for _ in range(rng.randrange(2, 8)):
            if v.peek('state') in (S_SOW, S_FLASH) and rng.random() < 0.8:
                v.poke('timer', 1)
            before = v.peek('state')
            v.run(1)
            after = v.peek('state')
            board = ram_board(v)
            if button in ('select', 'reset') or after == S_MENU or (before == S_OVER and after != S_OVER):
                pending = None                      # the game was left or restarted
                settled = board
            elif after == S_SOW and before in (S_PICK, S_CPU):
                pit, mover = v.peek('sowpos'), v.peek('turn')
                want, next_side, over, *_ = model.move(settled, mover, pit, v.peek('rules'))
                pending = (want, over, next_side)
            elif pending and after not in (S_SOW, S_FLASH):
                want, over, next_side = pending
                if board != want:
                    fail(f'move went wrong, wanted {want}')
                if (after == S_OVER) != over or (not over and v.peek('turn') != next_side):
                    fail(f'wrong player or ending, wanted over={over} side={next_side}')
                pending, settled = None, board
                moves += 1
            elif after in (S_PICK, S_CPU):
                settled = board
            if after != S_MENU:
                total = 12 * STONES[v.peek('game') >> 3]
                # in S_SOW the hand holds the rest; elsewhere `hand` is zero
                if sum(board) + (v.peek('hand') if after == S_SOW else 0) != total:
                    fail(f'stones lost or made: {sum(board)} + {v.peek("hand")} != {total}')
        v.release()
        games.add(v.peek('game'))
        if set(v.lines[checked_frames:]) - {262}:
            fail(f'frame length {set(v.lines[checked_frames:])}')
        checked_frames = len(v.lines)
        if v.stack_low < v.sym['vars_end']:
            fail(f'stack reached {v.stack_low:02x}')
        if v.slack < 3:
            fail(f'only {v.slack} timer ticks to spare')
    print(f'seed {seed}: {actions} actions, {checked_frames} frames, {moves} moves checked, '
          f'{len(games)} game numbers, least spare time {v.slack * 64} cycles, '
          f'stack low ${v.stack_low:02x}, variables end ${v.sym["vars_end"]:02x}')


if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))
