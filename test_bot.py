import unittest
from unittest.mock import patch

from game import Board, IllegalMoveError, Piece
import bot


class TestBots(unittest.TestCase):

    def test_leftmost(self):
        b = Board()
        self.assertEqual(0, bot.leftmost(b, Piece.RED))
        for _ in range(b.rows):
            b.move_piece(0, Piece.RED)
        self.assertEqual(1, bot.leftmost(b, Piece.RED))

    def test_rightmost(self):
        b = Board()
        self.assertEqual(6, bot.rightmost(b, Piece.RED))
        for _ in range(b.rows):
            b.move_piece(6, Piece.RED)
        self.assertEqual(5, bot.rightmost(b, Piece.RED))

    def test_random(self):
        b = Board()
        bot.rand(b, Piece.RED)

    def test_invalid(self):
        b = Board()
        col = bot.invalid(b, Piece.RED)
        for p in Piece:
            with self.subTest(p=p):
                with self.assertRaises(IllegalMoveError):
                    b.move_piece(col, p)

    def test_minmax(self):
        b = Board()
        b.move_piece(0, Piece.RED)
        b.move_piece(1, Piece.RED)
        b.move_piece(2, Piece.RED)

        self.assertEqual(3, bot.minmax(b, Piece.RED))

    @patch("bot.get_c_bot_move")
    def test_c_bot_uses_bridge(self, mock_get_c_bot_move):
        b = Board()
        mock_get_c_bot_move.return_value = 4

        self.assertEqual(4, bot.c_bot(b, Piece.RED))
        mock_get_c_bot_move.assert_called_once_with(b, Piece.RED, depth=2)


if __name__ == '__main__':
    unittest.main()
