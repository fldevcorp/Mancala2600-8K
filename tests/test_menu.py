import unittest
import util
from util import S_MENU, S_PICK, RULES, STONES, ram_board
from vcs import VCS

PITS = (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)


def menu():
    v = VCS()
    v.run(8)
    return v


def board_of(stones):
    return [stones] * 6 + [0] + [stones] * 6 + [0]


class Menu(unittest.TestCase):
    def test_boot_menu_shows_game_1_and_its_stones(self):
        v = menu()
        self.assertEqual((v.peek('state'), v.store(13)[0], v.store(6)[0]), (S_MENU, 1, None))
        for i in PITS:
            self.assertEqual(v.pit(i)[:2], (4, 4), i)
        self.assertIsNone(v.cursor())
        self.assertIsNone(v.marker())
        self.assertEqual(set(v.lines[5:]), {262})

    def test_select_and_stick_step_and_wrap(self):
        v = menu()
        for button, number in (('select', 2), ('right', 3), ('left', 2), ('left', 1), ('left', 64),
                               ('select', 1)):
            v.press(button)
            self.assertEqual(v.store(13)[0], number, button)

    def test_stick_up_and_down_jump_by_eight(self):
        v = menu()
        for button, number in (('up', 9), ('up', 17), ('up', 25), ('up', 33), ('down', 25),
                               ('down', 17), ('down', 9), ('down', 1), ('down', 57), ('up', 1)):
            v.press(button)
            self.assertEqual(v.store(13)[0], number, button)

    def test_preview_follows_the_stone_count(self):
        v = menu()
        for game, stones in ((9, 3), (17, 5), (32, 6), (33, 4), (41, 3), (64, 6)):
            v.poke('game', game - 1)
            v.run(2)
            self.assertEqual(ram_board(v), board_of(stones))
            self.assertEqual((v.store(13)[0], v.pit(0)[1]), (game, stones))

    def test_all_64_games_start_correctly(self):
        for n in range(64):
            v = menu()
            v.poke('game', n)
            v.press('fire')
            self.assertEqual((v.peek('state'), v.peek('rules'), v.peek('turn'), v.peek('game')),
                             (S_PICK, RULES[n & 7], 0, n), n)
            self.assertEqual(ram_board(v), board_of(STONES[(n >> 3) & 3]), n)
            self.assertEqual((v.cursor(), v.store(6)[0], v.store(13)[0]), (0, 0, 0), n)

    def test_reset_starts_the_shown_game_from_the_menu(self):
        v = menu()
        v.press('select')
        v.press('reset')
        self.assertEqual((v.peek('state'), v.peek('game'), ram_board(v)), (S_PICK, 1, board_of(4)))

    def test_held_fire_does_not_sow(self):
        v = menu()
        v.hold('fire')
        v.run(60)
        self.assertEqual((v.peek('state'), ram_board(v)), (S_PICK, board_of(4)))

    def test_select_returns_to_the_same_game_and_reset_restarts_it(self):
        v = util.start(game=3)
        v.poke('board', 9, 0)
        v.press('reset')
        self.assertEqual((v.peek('state'), v.peek('game'), ram_board(v)), (S_PICK, 2, board_of(4)))
        v.press('select')
        self.assertEqual((v.peek('state'), v.peek('game'), v.store(13)[0]), (S_MENU, 2, 3))


class Cursor(unittest.TestCase):
    def test_stick_skips_empty_pits_and_wraps(self):
        v = util.position([4, 0, 0, 4, 0, 4, 0, 4, 4, 4, 4, 4, 4, 0])
        seen = []
        for button in ('right', 'right', 'right', 'left'):
            v.press(button)
            seen.append(v.cursor())
        self.assertEqual(seen, [3, 5, 0, 5])


if __name__ == '__main__':
    unittest.main()
