import unittest
import util
from util import S_MENU, S_PICK, S_SOW, ram_board
from vcs import VCS

# charge time in scanlines that points at each column, left to right
AT = (175, 132, 107, 87, 57, 20)


def paddled(board=None, turn=0, two=False):
    v = util.position(board or [4] * 14, turn=turn, two=two)
    v.paddle[turn] = AT[2]
    v.run(4)
    return v


class Paddle(unittest.TestCase):
    def test_joystick_alone_stays_in_joystick_mode(self):
        v = util.position([4] * 14, two=True)
        v.run(300)
        self.assertEqual(v.peek('padflags'), 0)
        v.press('right')
        self.assertEqual(v.cursor(), 1)

    def test_a_line_stuck_high_is_not_a_paddle(self):       # a Genesis pad
        v = util.position([4] * 14, two=True)
        v.paddle[0] = 0
        v.run(30)
        self.assertEqual(v.peek('padflags'), 0)

    def test_paddle_is_noticed_and_picks_all_six_columns(self):
        v = paddled()
        self.assertTrue(v.peek('padflags') & 0x80)
        for column in (0, 1, 2, 3, 4, 5, 3, 1, 0, 5):
            v.paddle[0] = AT[column]
            v.run(3)
            self.assertEqual(v.cursor(), column)
        self.assertEqual(set(v.lines[5:]), {262})

    def test_boundary_does_not_flicker(self):
        v = paddled()
        v.paddle[0] = 72
        v.run(3)
        seen = set()
        for lines in (69, 70, 69, 70, 69, 70) * 3:
            v.paddle[0] = lines
            v.run(2)
            seen.add(v.cursor())
        self.assertEqual(len(seen), 1, seen)

    def test_a_wandering_reading_never_flickers_anywhere_on_the_knob(self):
        v = paddled()
        bad = []
        for centre in range(36, 146):       # every boundary lies in here
            seen = []
            for lines in (centre - 3, centre + 3) * 4:
                v.paddle[0] = lines
                v.run(2)
                seen.append(v.cursor())
            if len(set(seen[2:])) > 1:
                bad.append(centre)
        self.assertEqual(bad, [])

    def test_button_sows_and_is_not_joystick_right(self):
        v = paddled()
        v.press('pfire0')
        self.assertEqual((v.peek('state'), v.peek('board', 2)), (S_SOW, 0))

    def test_button_starts_from_the_menu_and_knob_leaves_the_number(self):
        v = VCS()
        v.run(5)
        v.paddle[0] = AT[1]
        v.run(5)
        v.paddle[0] = AT[4]
        v.run(5)
        self.assertEqual((v.peek('state'), v.peek('game')), (S_MENU, 0))
        v.press('pfire0')
        self.assertEqual((v.peek('state'), v.peek('game')), (S_PICK, 0))

    def test_button_on_an_empty_pit_does_nothing(self):
        board = [4] * 14
        board[2] = 0
        v = paddled(board)
        v.press('pfire0')
        v.run(3)
        self.assertEqual((v.peek('state'), v.cursor(), v.marker()), (S_PICK, 2, None))
        self.assertEqual(ram_board(v), board)

    def test_player_two_uses_the_second_paddle(self):
        v = paddled(turn=1, two=True)
        v.paddle[0] = AT[0]                 # player 1's knob is ignored
        v.paddle[1] = AT[5]
        v.run(3)
        self.assertEqual(v.cursor(), 7)     # column 5 of the top row
        v.press('pfire0')
        self.assertEqual(v.peek('state'), S_PICK)
        v.press('pfire1')
        self.assertEqual((v.peek('state'), v.peek('board', 7)), (S_SOW, 0))

    def test_joystick_fire_or_up_returns_to_the_joystick(self):
        for button in ('fire', 'up'):
            v = paddled()
            v.paddle[0] = None              # unplugged
            v.run(10)
            v.press(button)
            self.assertEqual(v.peek('padflags'), 0, button)


if __name__ == '__main__':
    unittest.main()
