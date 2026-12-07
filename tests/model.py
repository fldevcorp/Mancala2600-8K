"""The rules again in Python: the referee for the assembly."""
from util import R_NOCAP, R_EMPTYCAP, R_NOEXTRA, R_EMPTIER

STORE = (6, 13)
PITS = (range(0, 6), range(7, 13))


def move(board, side, pit, rules):
    """Play `pit` for `side`. Returns (board, next_side, over, landing, captured)."""
    b = list(board)
    hand, b[pit] = b[pit], 0
    assert hand and pit in PITS[side]
    pos = pit
    while hand:
        pos = (pos + 1) % 14
        if pos == STORE[1 - side]:
            continue
        b[pos] += 1
        hand -= 1
    captured, next_side = 0, 1 - side
    if pos == STORE[side]:
        if not rules & R_NOEXTRA:
            next_side = side
    elif not rules & R_NOCAP and pos in PITS[side] and b[pos] == 1:
        opposite = 12 - pos
        if b[opposite] or rules & R_EMPTYCAP:
            captured = b[opposite] + 1
            b[opposite] = b[pos] = 0
            b[STORE[side]] += captured
    left = [sum(b[i] for i in PITS[s]) for s in (0, 1)]
    over = not (left[0] and left[1])
    if over:
        for owner in (0, 1):
            to = (1 - owner) if rules & R_EMPTIER else owner
            b[STORE[to]] += left[owner]
            for i in PITS[owner]:
                b[i] = 0
    return b, next_side, over, pos, captured
