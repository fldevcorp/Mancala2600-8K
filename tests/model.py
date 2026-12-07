"""The rules again in Python: the referee for the assembly."""
from util import R_NOCAP, R_EMPTYCAP, R_NOEXTRA, R_EMPTIER

STORE = (6, 13)
PITS = (range(0, 6), range(7, 13))


def simulate(board, side, pit, rules):
    """Sow and capture, without ending anything. Returns (board, landing, captured, extra)."""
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
    captured = 0
    extra = pos == STORE[side] and not rules & R_NOEXTRA
    if pos != STORE[side] and not rules & R_NOCAP and pos in PITS[side] and b[pos] == 1:
        opposite = 12 - pos
        if b[opposite] or rules & R_EMPTYCAP:
            captured = b[opposite] + 1
            b[opposite] = b[pos] = 0
            b[STORE[side]] += captured
    return b, pos, captured, extra


def move(board, side, pit, rules):
    """Play `pit` for `side`. Returns (board, next_side, over, landing, captured)."""
    b, landing, captured, extra = simulate(board, side, pit, rules)
    next_side = side if extra else 1 - side
    left = [sum(b[i] for i in PITS[s]) for s in (0, 1)]
    over = not (left[0] and left[1])
    if over:
        for owner in (0, 1):
            to = (1 - owner) if rules & R_EMPTIER else owner
            b[STORE[to]] += left[owner]
            for i in PITS[owner]:
                b[i] = 0
    return b, next_side, over, landing, captured


def reply(board, rules):
    """The best single move player 1 could make next, as the computer judges it."""
    best = 0
    for q in range(6):
        m = board[q]
        if not 1 <= m <= 12:
            continue
        land = q + m - (13 if q + m > 12 else 0)
        value = 0
        if land == 6:
            value = 0 if rules & R_NOEXTRA else 100
        elif land < 6 and not rules & R_NOCAP and board[land] == 0:
            if board[12 - land] or rules & R_EMPTYCAP:
                value = 50 + min(board[12 - land] + 1, 40)
        best = max(best, value)
    return best


def ai_scores(board, rules, hard):
    """{pit: score} for the computer (top side)."""
    scores = {}
    for pit in PITS[1]:
        if not board[pit]:
            continue
        after, _, captured, extra = simulate(board, 1, pit, rules)
        if extra:
            scores[pit] = 200 if hard else 100
            continue
        score = 50 + min(captured, 40) if captured else after[13] - board[13]
        if hard:
            score += 100 - reply(after, rules) // 2
        scores[pit] = score
    return scores
