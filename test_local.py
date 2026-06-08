import unittest
from unittest.mock import patch

import bot
from game import Board, Game, Piece
from local import LocalBot, run_local


class TestLocal(unittest.TestCase):
    @patch('builtins.print')
    def test_run_local(self, mock_print):
        b = Board()
        alice = LocalBot("Alice", bot.rand)
        bob = LocalBot("Bob", bot.rand)
        g = Game(b, red=alice, yellow=bob)
        run_local(g)

    @patch('builtins.print')
    def test_run_local_tie(self, mock_print):
        b = Board(3, 3)
        alice = LocalBot("Alice", bot.rand)
        bob = LocalBot("Bob", bot.rand)
        g = Game(b, red=alice, yellow=bob)
        result = run_local(g)
        self.assertIsNone(result)

    @patch('builtins.print')
    def test_run_local_result(self, mock_print):
        b = Board()
        alice = LocalBot("Alice", bot.leftmost)
        bob = LocalBot("Bob", bot.rightmost)
        g = Game(b, red=alice, yellow=bob)
        result = run_local(g)
        # for leftmost vs. rightmost, RED goes first and wins
        self.assertEqual(Piece.RED, result)

    @patch('builtins.print')
    def test_run_local_max_invalid(self, mock_print):
        b = Board()
        alice = LocalBot("Alice", bot.invalid)
        bob = LocalBot("Bob", bot.rightmost)
        g = Game(b, red=alice, yellow=bob)
        result = run_local(g)
        self.assertEqual(Piece.YELLOW, result)


if __name__ == '__main__':
    unittest.main()
