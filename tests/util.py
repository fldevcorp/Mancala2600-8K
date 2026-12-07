"""Shared test setup."""
from vcs import VCS

S_MENU, S_PICK, S_SOW, S_FLASH, S_CPU, S_OVER = range(6)
R_NOCAP, R_EMPTYCAP, R_NOEXTRA, R_EMPTIER = 1, 2, 4, 8
RULES = (0, R_NOCAP, R_NOEXTRA, R_NOCAP | R_NOEXTRA, R_EMPTYCAP, R_EMPTYCAP | R_NOEXTRA,
         R_EMPTIER, R_EMPTYCAP | R_EMPTIER)
STONES = (4, 3, 5, 6)


def position(board, turn=0, game=1, two=False, hard=False):
    """A console waiting for `turn` to choose, with this board and game number."""
    game += 32 if two else 0            # games 33-64 are the two player ones
    v = VCS()
    v.hard_left = hard
    v.run(5)
    v.poke('state', S_PICK)
    v.poke('game', game - 1)
    v.poke('rules', RULES[(game - 1) & 7])
    v.poke('turn', turn)
    v.poke('cur', 0)
    v.poke('land', 0xFF)
    for i, n in enumerate(board):
        v.poke('board', n, i)
    v.run(3)
    return v


def start(game=1, two=False, hard=False):
    """From power on, through the menu, into game number `game`."""
    v = VCS()
    v.hard_left = hard
    v.run(5)
    game += 32 if two else 0
    for _ in range(game - 1):
        v.press('select')
    v.press('fire')
    v.run(5)
    return v


def ram_board(v):
    return [v.peek('board', i) for i in range(14)]
