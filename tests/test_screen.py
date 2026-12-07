import unittest
import util
from vcs import VCS

RED, GREEN = 0x40, 0xC0
PITS = (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)
BOARD = [0, 1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 40, 72, 3]


class Screen(unittest.TestCase):
    def test_rom_and_frames(self):
        self.assertEqual(len(VCS().rom), 8192)
        for bank in (0, 1):
            v = VCS(bank=bank)
            v.run(30)
            self.assertEqual(set(v.lines[5:]), {262}, bank)
            self.assertIn(v.picture_line(), range(37, 44))

    def test_every_pit_shows_its_count(self):
        v = util.position(BOARD)
        for i in PITS:
            self.assertEqual(v.pit(i), (min(BOARD[i], 12), BOARD[i] or 'dots', GREEN if i < 6 else RED), i)
        self.assertEqual(set(v.lines[5:]), {262})

    def test_all_counts_decode(self):
        for start in range(0, 73, 12):
            board = [0] * 14
            counts = [min(start + k, 72) for k in range(12)]
            for i, n in zip(PITS, counts):
                board[i] = n
            v = util.position(board)
            for i in PITS:
                self.assertEqual(v.pit(i)[:2], (min(board[i], 12), board[i] or 'dots'), (i, board[i]))

    def test_stores_show_two_digits_in_side_colors(self):
        v = util.position(BOARD)
        self.assertEqual((v.store(6), v.store(13)), ((7, 0xCA), (3, 0x4A)))
        v = util.position([0] * 6 + [72] + [0] * 6 + [10])
        self.assertEqual((v.store(6)[0], v.store(13)[0]), (72, 10))

    def test_cursor_sits_under_every_pit(self):
        v = util.position(BOARD)
        for turn in (0, 1):
            v.poke('turn', turn)
            for column in range(6):
                v.poke('cur', column)
                v.run(2)
                self.assertEqual(v.cursor(), 12 - column if turn else column)
        self.assertEqual(set(v.lines[5:]), {262})

    def test_marker_sits_above_every_pit(self):
        v = util.position(BOARD)
        for pit in PITS:
            v.poke('land', pit)
            v.run(2)
            self.assertEqual(v.marker()[0], pit)
        v.poke('land', 0xFF)
        v.run(2)
        self.assertIsNone(v.marker())
        self.assertEqual(set(v.lines[5:]), {262})


if __name__ == '__main__':
    unittest.main()
