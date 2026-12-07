import random
import unittest
import model
import util
from util import S_PICK, S_SOW, S_FLASH, S_CPU, S_OVER, RULES, ram_board
from test_rules import b, play, random_position
from vcs import AUDV0

SFX_TICK, SFX_BANK, SFX_EXTRA, SFX_CAPTURE, SFX_WIN, SFX_LOSE, SFX_TIE = range(1, 8)
PITS = (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)
CAPTURE = b((1, 0, 4, 0, 0, 0), (0, 0, 0, 0, 5, 1))


def choose(v, board, side, pit, rules=0):
    for i, n in enumerate(board):
        v.poke('board', n, i)
    v.poke('turn', side)
    v.poke('rules', rules)
    v.poke('cur', 12 - pit if pit > 6 else pit)
    v.run(2)


def markers(v, frames=32):
    seen = []
    for _ in range(frames):
        v.run(1)
        seen.append(v.marker())
    return seen


class Preview(unittest.TestCase):
    def test_landing_and_capture_match_the_referee(self):
        rng = random.Random(2)
        v = util.position([4] * 14, two=True)
        for n in range(600):
            board, side, pit = random_position(rng)
            rules = RULES[n & 7]
            choose(v, board, side, pit, rules)
            *_, landing, captured = model.move(board, side, pit, rules)
            self.assertEqual((v.peek('land'), v.peek('landcap') != 0), (landing, captured > 0),
                             (board, side, pit, rules))
        self.assertEqual(set(v.lines[5:]), {262})
        self.assertGreaterEqual(v.slack, 3)

    def test_square_sits_above_every_landing_pit(self):
        v = util.position([4] * 14, two=True)
        for side in (0, 1):
            for src in model.PITS[side]:
                for stones in (1, 3, 6, 9, 13, 20):
                    board = [4] * 14
                    board[src] = stones
                    choose(v, board, side, src)
                    *_, landing, captured = model.move(board, side, src, 0)
                    found = {m[0] for m in markers(v, 16 if captured else 1) if m}
                    self.assertEqual(found, set() if landing in model.STORE else {landing},
                                     (side, src, stones))

    def test_landing_in_a_store_colors_the_store(self):
        for side, pit, store in ((0, 5, 6), (1, 12, 13)):
            board = [4] * 14
            board[pit] = 1
            v = util.position(board, turn=side, two=True)
            v.poke('cur', 12 - pit if pit > 6 else pit)
            v.run(2)
            colors = set()
            for _ in range(16):
                v.run(1)
                self.assertIsNone(v.marker())
                colors.add(v.store(store)[1])
            self.assertGreaterEqual(len(colors), 8)

    def test_capture_makes_the_square_blink(self):
        v = util.position(CAPTURE, two=True)
        seen = {m[0] if m else None for m in markers(v)}
        self.assertEqual(seen, {1, None})

    def test_square_color_cycles(self):
        v = util.position([4] * 14, two=True)
        v.poke('cur', 0)
        v.run(2)
        self.assertGreaterEqual(len({m[1] for m in markers(v, 16)}), 8)

    def test_right_difficulty_a_hides_every_hint(self):
        into_store = [4] * 14
        into_store[5] = 1
        for board, cur in (([4] * 14, 0), (CAPTURE, 0), (into_store, 5)):
            v = util.position(board, two=True)
            v.poke('cur', cur)
            v.hard_right = True
            v.run(2)
            colors = set()
            for _ in range(32):
                v.run(1)
                self.assertIsNone(v.marker(), board)
                colors.add((v.store(6)[1], v.store(13)[1]))
            self.assertEqual(len(colors), 1, board)     # no store number runs through colors
            self.assertEqual(v.cursor(), cur)           # the cursor stays
            v.hard_right = False                        # and the hint comes straight back
            v.run(2)
            shown = set()
            for _ in range(16):
                v.run(1)
                shown.add((v.marker(), v.store(6)[1]))
            self.assertGreater(len(shown), 1, board)

    def test_no_square_while_sowing_computer_or_over(self):
        for state in (S_SOW, S_CPU, S_OVER):
            v = util.position([4] * 14)
            v.poke('state', state)
            v.poke('timer', 200)
            v.run(3)
            self.assertIsNone(v.marker(), state)


class Signals(unittest.TestCase):
    def test_capture_flashes_both_pits(self):
        v = util.position(CAPTURE, two=True)
        v.press('fire')
        v.run(8)
        self.assertEqual(v.peek('state'), S_FLASH)
        seen = set()
        while v.peek('state') == S_FLASH:
            v.run(1)
            if v.peek('state') == S_FLASH:
                seen.add((v.pit(1)[1], v.pit(11)[1], v.pit(2)[1]))
        self.assertEqual(seen, {(1, 5, 4), (None, None, 4)})

    def sounds(self, board, pit, game=1):
        v = util.position(board, game=game, two=True)
        v.poke('cur', pit)
        v.hold('fire')
        v.run(2)
        v.release()
        heard, volume = [], set()
        for _ in range(200):
            v.run(1)
            if v.peek('sfxtime'):
                volume.add(v.register(AUDV0))
                if not heard or heard[-1] != v.peek('sfx'):
                    heard.append(v.peek('sfx'))
        self.assertEqual(v.register(AUDV0), 0)
        self.assertNotIn(0, volume)
        return heard

    def test_each_event_has_its_sound(self):
        self.assertEqual(self.sounds([4] * 14, 0), [SFX_TICK])
        self.assertEqual(self.sounds([4] * 14, 2), [SFX_TICK, SFX_EXTRA])
        self.assertEqual(self.sounds(b((0, 0, 0, 0, 3, 0), (4,) * 6), 4),
                         [SFX_TICK, SFX_BANK, SFX_TICK])
        self.assertEqual(self.sounds(CAPTURE, 0), [SFX_CAPTURE])
        over = (0, 0, 0, 0, 0, 1)
        self.assertEqual(self.sounds(b(over, (1,) * 6, mine=20), 5), [SFX_WIN])
        self.assertEqual(self.sounds(b(over, (4,) * 6), 5), [SFX_LOSE])
        self.assertEqual(self.sounds(b(over, (1,) * 6, mine=5), 5), [SFX_TIE])

    def test_the_winner_store_blinks_and_both_on_a_tie(self):
        for mine, other, blinking in ((30, 18, {6}), (18, 30, {13}), (24, 24, {6, 13})):
            v = util.position(b(mine=mine, other=other))
            v.poke('state', S_OVER)
            shown = {6: set(), 13: set()}
            for _ in range(40):
                v.run(1)
                for s in shown:
                    shown[s].add(v.store(s)[0])
            self.assertEqual({s for s in shown if None in shown[s]}, blinking)

    def test_fire_after_game_over_restarts_the_same_game(self):
        for two, side, pit in ((False, 0, 5), (True, 1, 12)):
            board = b((0, 0, 0, 0, 0, 1), (4,) * 6) if side == 0 else b((4,) * 6, (0, 0, 0, 0, 0, 1))
            v = util.position(board, turn=side, game=11, two=two)
            play(v, pit)
            self.assertEqual(v.peek('state'), S_OVER)
            v.run(30)
            v.press('fire')                 # joystick 1 restarts, whoever moved last
            self.assertEqual((v.peek('state'), v.peek('game'), v.peek('board')), (S_PICK, 42 if two else 10, 3))


if __name__ == '__main__':
    unittest.main()
