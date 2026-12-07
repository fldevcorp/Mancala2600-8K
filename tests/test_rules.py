import random
import unittest
import model
import util
from util import (S_MENU, S_PICK, S_SOW, S_FLASH, S_OVER, RULES, R_NOCAP, R_EMPTYCAP, R_NOEXTRA,
                  R_EMPTIER, ram_board)
from vcs import AUDV0


def b(yours=(0,) * 6, theirs=(0,) * 6, mine=0, other=0):
    return list(yours) + [mine] + list(theirs) + [other]


def play(v, pit, fast=True):
    """Fire on `pit` and run until the move is over. fast: no waiting between stones."""
    v.poke('cur', 12 - pit if pit > 6 else pit)
    v.hold('p2fire' if pit > 6 else 'fire')     # player 2 has their own stick
    v.run(2)
    v.release()
    for _ in range(1500):
        if v.peek('state') not in (S_SOW, S_FLASH):
            return
        if fast:
            v.poke('timer', 1)
        v.run(1)
    raise AssertionError('the move never ended')


def random_position(rng):
    while True:
        board = [0] * 14
        total = rng.choice((36, 48, 72))
        heap = rng.randrange(14)
        for _ in range(total):
            board[heap if rng.random() < 0.15 else rng.randrange(14)] += 1
        if rng.random() < 0.1:                      # a hoard
            side = rng.randrange(2)
            pit = rng.choice(model.PITS[side])
            for i in range(14):
                if i != pit and board[i] > 1:
                    board[pit] += board[i] - 1
                    board[i] = 1
        if rng.random() < 0.3:                      # nearly finished
            side = rng.randrange(2)
            keep = rng.choice(model.PITS[side])
            for i in model.PITS[side]:
                if i != keep:
                    board[model.STORE[side]] += board[i]
                    board[i] = 0
        side = rng.randrange(2)
        full = [i for i in model.PITS[side] if board[i]]
        if full and any(board[i] for i in model.PITS[1 - side]):
            return board, side, rng.choice(full)


class Model(unittest.TestCase):
    def test_standard_capture(self):
        board = b((1, 0, 4, 0, 0, 0), (0, 0, 0, 0, 5, 1))
        got, side, over, landing, captured = model.move(board, 0, 0, 0)
        self.assertEqual((landing, captured, got[6], got[11], got[1], side), (1, 6, 6, 0, 0, 1))

    def test_empty_opposite_only_captures_with_that_rule(self):
        board = b((1, 0, 4, 0, 0, 0), (1, 0, 0, 0, 0, 0))
        self.assertEqual(model.move(board, 0, 0, 0)[4], 0)
        got = model.move(board, 0, 0, R_EMPTYCAP)
        self.assertEqual((got[4], got[0][6], got[0][1]), (1, 1, 0))

    def test_no_capture_rule(self):
        board = b((1, 0, 4, 0, 0, 0), (0, 0, 0, 0, 5, 1))
        got = model.move(board, 0, 0, R_NOCAP)
        self.assertEqual((got[4], got[0][1], got[0][11]), (0, 1, 5))

    def test_extra_turn_on_and_off(self):
        board = b((0, 0, 0, 0, 2, 1), (4, 4, 4, 4, 4, 4))
        self.assertEqual(model.move(board, 0, 5, 0)[1], 0)
        self.assertEqual(model.move(board, 0, 5, R_NOEXTRA)[1], 1)

    def test_opponent_store_is_skipped(self):
        board = b((0, 0, 0, 0, 0, 10), (1, 1, 1, 1, 1, 1))
        got = model.move(board, 0, 5, R_NOCAP)[0]
        self.assertEqual((got[13], got[0], got[6]), (0, 1, 1))

    def test_leftovers_to_owner_or_to_emptier(self):
        board = b((0, 0, 0, 0, 0, 1), (4, 4, 0, 0, 0, 0))
        self.assertEqual(model.move(board, 0, 5, 0)[0][13], 8)
        got = model.move(board, 0, 5, R_EMPTIER)
        self.assertEqual((got[0][6], got[0][13], got[2]), (9, 0, True))

    def test_thirteen_stones_end_in_the_emptied_pit_and_capture(self):
        board = b((13, 0, 1, 0, 0, 0), (0, 0, 0, 0, 0, 2))
        got = model.move(board, 0, 0, 0)
        self.assertEqual((got[3], got[4]), (0, 4))     # opposite pit 12 had 2 + 1 sown


class Assembly(unittest.TestCase):
    def check(self, board, side, pit, game):
        v = util.position(board, turn=side, game=game, two=True)
        play(v, pit)
        want, next_side, over, *_ = model.move(board, side, pit, RULES[(game - 1) & 7])
        note = (game, board, side, pit)
        self.assertEqual(ram_board(v), want, note)
        self.assertEqual(v.peek('state') == S_OVER, over, note)
        if not over:
            self.assertEqual((v.peek('state'), v.peek('turn')), (S_PICK, next_side), note)
        self.assertEqual(set(v.lines[5:]), {262}, note)

    def test_assembly_matches_model_in_all_rule_sets(self):
        rng = random.Random(1)
        for rule_set in range(8):
            for _ in range(40):
                self.check(*random_position(rng), game=rule_set + 1)

    def test_hand_cases_on_the_console(self):
        self.check(b((13, 0, 1, 0, 0, 0), (0, 0, 0, 0, 0, 2)), 0, 0, 1)
        self.check(b((1, 0, 4, 0, 0, 0), (1, 0, 0, 0, 0, 0)), 0, 0, 5)
        self.check(b((0, 0, 0, 0, 0, 60), (2, 2, 2, 2, 2, 2)), 0, 5, 1)

    def test_one_stone_every_six_frames(self):
        v = util.position(b((4, 4, 4, 4, 4, 4), (4, 4, 4, 4, 4, 4)), two=True)
        v.press('fire')                    # 6 frames pass during the press
        counts = []
        for _ in range(5):
            counts.append(sum(ram_board(v)))
            v.run(6)
        self.assertEqual([y - x for x, y in zip(counts, counts[1:])], [1, 1, 1, 1])      # four stones in the hand

    def test_select_and_reset_while_sowing_and_flashing(self):
        capture = b((1, 0, 4, 0, 0, 0), (0, 0, 0, 0, 5, 1))
        for state, board, pit in ((S_SOW, b((0, 0, 0, 0, 0, 40), (2,) * 6), 5), (S_FLASH, capture, 0)):
            for button, after in (('select', S_MENU), ('reset', S_PICK)):
                v = util.position(board, two=True)
                v.poke('cur', pit)
                v.press('fire')
                v.run(10)
                self.assertEqual(v.peek('state'), state)
                v.press(button)
                v.run(30)
                self.assertEqual(v.peek('state'), after, (state, button))
                self.assertEqual(ram_board(v), [4] * 6 + [0] + [4] * 6 + [0])
                self.assertEqual(v.register(AUDV0), 0)


if __name__ == '__main__':
    unittest.main()
