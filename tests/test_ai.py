import random
import unittest
import model
import util
from util import S_PICK, S_SOW, S_CPU, S_OVER, RULES, ram_board
from test_rules import b, random_position

YOURS = (2, 2, 2, 2, 2, 2)


def choice(board, game=1, hard=False):
    """The pit the computer sows from this position."""
    v = util.position(board, turn=1, game=game, hard=hard)
    for _ in range(80):
        if v.peek('state') != S_CPU:
            break
        v.run(1)
    assert v.peek('state') == S_SOW, v.peek('state')
    return v.peek('sowpos'), v


class Choices(unittest.TestCase):
    def test_extra_turn_over_capture_over_gain(self):
        self.assertEqual(choice(b(YOURS, (1, 0, 0, 0, 5, 1)))[0], 12)
        self.assertEqual(choice(b(YOURS, (1, 0, 0, 0, 5, 0)))[0], 7)
        self.assertEqual(choice(b((2, 2, 2, 2, 0, 2), (1, 0, 0, 0, 5, 0)))[0], 11)

    def test_no_extra_rule_prefers_the_capture(self):
        self.assertEqual(choice(b(YOURS, (1, 0, 0, 0, 5, 1)), game=3)[0], 7)

    def test_no_capture_rule_ignores_captures(self):
        self.assertEqual(choice(b(YOURS, (1, 0, 0, 0, 5, 0)), game=2)[0], 11)

    def test_empty_capture_rule_takes_the_lone_stone(self):
        self.assertEqual(choice(b((2, 2, 2, 2, 0, 2), (1, 0, 0, 0, 5, 0)), game=5)[0], 7)

    def test_choices_match_the_referee(self):
        rng = random.Random(3)
        differ = 0
        for n in range(240):
            while True:
                board, side, _ = random_position(rng)
                if side == 1:
                    break
            game, hard = (n & 7) + 1, bool(n & 8)
            scores = model.ai_scores(board, RULES[game - 1], hard)
            best = {p for p, s in scores.items() if s == max(scores.values())}
            self.assertIn(choice(board, game, hard)[0], best, (board, game, hard, scores))
            easy = model.ai_scores(board, RULES[game - 1], False)
            if hard and not best & {p for p, s in easy.items() if s == max(easy.values())}:
                differ += 1                     # hard turned down what easy would take
        self.assertGreater(differ, 0)

    def test_thinking_keeps_262_lines_and_spare_time(self):
        for board in (b((12,) * 6, (0, 0, 0, 0, 0, 0)), b((0, 1, 0, 1, 0, 1), (70, 1, 1, 0, 0, 0)),
                      b((1,) * 6, (11, 12, 11, 12, 11, 9))):
            if not any(board[7:13]):
                continue
            v = choice(board, hard=True)[1]
            self.assertEqual(set(v.lines[5:]), {262})
            self.assertGreaterEqual(v.slack, 5, board)


class Players(unittest.TestCase):
    def test_player_two_uses_stick_two_on_the_top_row(self):
        v = util.position([4] * 14, turn=1, two=True)
        v.press('right')                                    # stick 1: ignored
        self.assertEqual(v.cursor(), 12)
        v.press('p2right')
        self.assertEqual(v.cursor(), 11)
        v.press('p2fire')
        self.assertEqual((v.peek('state'), v.peek('board', 11)), (S_SOW, 0))

    def test_the_game_number_sets_the_players_not_the_switch(self):
        for game, state in ((32, S_CPU), (33, S_PICK)):
            for switch in (False, True):
                v = util.position([4] * 14, turn=1, game=game)
                v.hard_right = switch
                v.run(4)
                self.assertEqual(v.peek('state'), state, (game, switch))

    def test_the_turn_passes_to_a_person_or_the_computer_by_game_number(self):
        for game, state in ((1, S_CPU), (33, S_PICK)):
            v = util.position([4] * 14, game=game)
            v.press('fire')
            for _ in range(200):
                if v.peek('turn') == 1 and v.peek('state') != S_SOW:
                    break
                v.poke('timer', 1)
                v.run(1)
            self.assertEqual((v.peek('turn'), v.peek('state')), (1, state), game)

    def test_whole_game_against_the_computer_ends(self):
        v = util.start(game=1)
        for _ in range(3000):
            state = v.peek('state')
            if state == S_OVER:
                break
            if state == S_PICK:
                v.press('fire')
            else:
                if state != S_CPU:
                    v.poke('timer', 1)          # no waiting between stones
                v.run(1)
            self.assertEqual(sum(ram_board(v)) + v.peek('hand'), 48)
        self.assertEqual(v.peek('state'), S_OVER)


if __name__ == '__main__':
    unittest.main()
