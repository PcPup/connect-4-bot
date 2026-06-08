import unittest
from unittest.mock import patch
import warnings

import bot
from game import Board, Game, IllegalMoveError, Piece
from local import LocalBot, LocalHuman


class TestPiece(unittest.TestCase):
    def test_unknown(self):
        with self.assertRaises(ValueError):
            Piece(3)

    def test_str(self):
        self.assertEqual("🔴", str(Piece.RED))
        self.assertEqual("🟡", str(Piece.YELLOW))
        for p in Piece:
            with self.subTest(p=p):
                # should never be empty
                self.assertTrue(str(p))


class TestBoard(unittest.TestCase):
    def test_init(self):
        b = Board()
        self.assertEqual(7, b.cols)
        self.assertEqual(6, b.rows)
        self.assertEqual(Piece.EMPTY, b.board[0][0])
        self.assertEqual(Piece.EMPTY, b.board[6][5])
        with self.assertRaises(IndexError):
            b.board[7][5]

    def test_init_custom_size(self):
        b = Board(3, 4)
        self.assertEqual(3, b.cols)
        self.assertEqual(4, b.rows)
        self.assertEqual(Piece.EMPTY, b.board[0][0])
        self.assertEqual(Piece.EMPTY, b.board[2][3])
        with self.assertRaises(IndexError):
            b.board[3][3]

    def test_str(self):
        b = Board()
        b.move_pieces([
            (0, Piece.YELLOW),
            (0, Piece.RED),
            (1, Piece.RED)])
        self.assertEqual(
            "　　　　　　　\n"
            "　　　　　　　\n"
            "　　　　　　　\n"
            "　　　　　　　\n"
            "🔴　　　　　　\n"
            "🟡🔴　　　　　\n"
            "－－－－－－－\n",
            str(b))

    def test_to_dict(self):
        b = Board(3, 4)
        b.move_pieces([
            (0, Piece.YELLOW),
            (0, Piece.RED),
            (1, Piece.RED)])
        self.assertEqual(
            [[2, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]],
            b.to_dict())

    def test_to_json(self):
        b = Board(3, 4)
        b.move_pieces([
            (0, Piece.YELLOW),
            (0, Piece.RED),
            (1, Piece.RED)])
        self.assertEqual(
            "[[2, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]]",
            b.to_json())

    def test_from_dict(self):
        b = Board.from_dict([[2, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]])
        self.assertEqual(3, b.cols)
        self.assertEqual(4, b.rows)
        self.assertEqual(Piece.YELLOW, b.board[0][0])
        self.assertEqual(Piece.RED, b.board[0][1])
        self.assertEqual(Piece.RED, b.board[1][0])
        self.assertEqual(Piece.EMPTY, b.board[1][1])

    def test_from_json(self):
        b = Board.from_json("[[2, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]]")
        self.assertEqual(3, b.cols)
        self.assertEqual(4, b.rows)
        self.assertEqual(Piece.YELLOW, b.board[0][0])
        self.assertEqual(Piece.RED, b.board[0][1])
        self.assertEqual(Piece.RED, b.board[1][0])
        self.assertEqual(Piece.EMPTY, b.board[1][1])

    def test_copy(self):
        b = Board(3, 4)
        b.move_piece(0, Piece.YELLOW)
        c = b.copy()
        self.assertEqual(b.cols, c.cols)
        self.assertEqual(b.rows, c.rows)
        self.assertEqual(Piece.YELLOW, c[0][0])
        c.move_piece(1, Piece.RED)
        self.assertEqual(Piece.RED, c[1][0])
        self.assertEqual(Piece.EMPTY, b[1][0])

    def test_parse_column(self):
        self.assertEqual(0, Board.parse_column("0"))
        # input should be stripped
        self.assertEqual(1, Board.parse_column(" 1 "))
        self.assertEqual(99, Board.parse_column("99"))
        with self.assertRaisesRegex(IllegalMoveError, 'Column "asdf" is invalid'):
            Board.parse_column("asdf")

    def test_move_piece(self):
        b = Board()
        with self.assertRaisesRegex(IllegalMoveError, "Column -1 is out of bounds"):
            b.move_piece(-1, Piece.RED)
        with self.assertRaisesRegex(IllegalMoveError, "Column 7 is out of bounds"):
            b.move_piece(7, Piece.RED)
        b.move_piece(6, Piece.RED)
        self.assertEqual(Piece.RED, b.board[6][0])
        b.move_piece(6, Piece.YELLOW)
        self.assertEqual(Piece.YELLOW, b.board[6][1])

    def test_drop_piece(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=DeprecationWarning)
            b = Board()
            with self.assertRaisesRegex(ValueError, "Column -1 is out of bounds"):
                b.drop_piece(-1, 0, Piece.RED)
            with self.assertRaisesRegex(ValueError, "Column 7 is out of bounds"):
                b.drop_piece(7, 0, Piece.RED)
            with self.assertRaisesRegex(ValueError, "Row -1 is out of bounds"):
                b.drop_piece(0, -1, Piece.RED)
            with self.assertRaisesRegex(ValueError, "Row 6 is out of bounds"):
                b.drop_piece(0, 6, Piece.RED)
            self.assertEqual(Piece.EMPTY, b.board[3][3])
            b.drop_piece(3, 3, Piece.RED)
            self.assertEqual(Piece.RED, b.board[3][3])

    def test_drop_pieces(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=DeprecationWarning)
            b = Board(3, 4)
            b.drop_pieces([
                (0, 0, Piece.YELLOW),
                (0, 1, Piece.RED),
                (1, 0, Piece.RED)])
            self.assertEqual(Piece.YELLOW, b.board[0][0])
            self.assertEqual(Piece.RED, b.board[0][1])
            self.assertEqual(Piece.RED, b.board[1][0])

    def test_drop_piece_collision(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=DeprecationWarning)
            b = Board(3, 4)
            b.drop_piece(0, 0, Piece.YELLOW)
            with self.assertRaisesRegex(IllegalMoveError, r"Position \(0, 0\) is full"):
                b.drop_piece(0, 0, Piece.YELLOW)

    def test_is_full(self):
        b = Board(2, 3)
        b.move_pieces([
            (0, Piece.YELLOW),
            (0, Piece.RED),
            (0, Piece.YELLOW),
            (1, Piece.RED),
            (1, Piece.YELLOW),
        ])
        self.assertFalse(b.is_full())
        b._put_piece(1, 2, Piece.RED)
        self.assertTrue(b.is_full())

    def test_is_column_playable(self):
        b = Board()
        with self.assertRaisesRegex(ValueError, "Column -1 is out of bounds"):
            b.is_column_playable(-1)
        with self.assertRaisesRegex(ValueError, "Column 7 is out of bounds"):
            b.is_column_playable(7)
        self.assertTrue(b.is_column_playable(0))
        for _ in range(b.rows):
            b.move_piece(0, Piece.RED)
        self.assertFalse(b.is_column_playable(0))

    def test_get_next_open_row(self):
        b = Board()
        self.assertEqual(0, b.get_next_open_row(0))
        b.move_pieces([
            (0, Piece.RED),
            (0, Piece.RED),
            (0, Piece.RED)])
        self.assertEqual(3, b.get_next_open_row(0))

    def test_get_next_open_row_full(self):
        b = Board()
        for _ in range(b.rows):
            b.move_piece(0, Piece.RED)
        self.assertIsNone(b.get_next_open_row(0))

    def test_check_win_empty_board(self):
        b = Board()
        for p in (Piece.RED, Piece.YELLOW):
            with self.subTest(p=p):
                self.assertFalse(b.check_win(p))

    def test_check_win_horizontal(self):
        for p in (Piece.RED, Piece.YELLOW):
            b = Board()
            with self.subTest(p=p):
                b.move_pieces([
                    (2, p),
                    (3, p),
                    (4, p),
                    (5, p)])
                self.assertTrue(b.check_win(p))

    def test_check_win_mixed_colors(self):
        b = Board()
        b.move_pieces([
            (0, Piece.RED),
            (1, Piece.YELLOW),
            (2, Piece.RED),
            (3, Piece.RED)])
        self.assertFalse(b.check_win(Piece.RED))

    def test_check_win_vertical(self):
        for p in (Piece.RED, Piece.YELLOW):
            b = Board()
            with self.subTest(p=p):
                b.move_pieces([
                    (6, p),
                    (6, p),
                    (6, p),
                    (6, p)])
                self.assertTrue(b.check_win(p))

    def test_check_win_positive_slop(self):
        for p in (Piece.RED, Piece.YELLOW):
            b = Board()
            with self.subTest(p=p):
                b._put_pieces([
                    (1, 2, p),
                    (2, 3, p),
                    (3, 4, p),
                    (4, 5, p)])
                self.assertTrue(b.check_win(p))

    def test_check_win_negative_slope(self):
        for p in (Piece.RED, Piece.YELLOW):
            b = Board()
            with self.subTest(p=p):
                b._put_pieces([
                    (1, 5, p),
                    (2, 4, p),
                    (3, 3, p),
                    (4, 2, p)])
                self.assertTrue(b.check_win(p))

    def test_check_win_negative_slope_edge(self):
        for p in (Piece.RED, Piece.YELLOW):
            b = Board()
            with self.subTest(p=p):
                b._put_pieces([
                    (3, 3, p),
                    (4, 2, p),
                    (5, 1, p),
                    (6, 0, p)])
                self.assertTrue(b.check_win(p))

    def test_check_win_at_boundaries(self):
        b = Board()
        # Horizontal win on the very top row
        b._put_pieces([(3, 5, Piece.RED), (4, 5, Piece.RED), (5, 5, Piece.RED), (6, 5, Piece.RED)])
        self.assertTrue(b.check_win(Piece.RED))

        # Vertical win in the very last column
        b2 = Board()
        b2._put_pieces([(6, 0, Piece.YELLOW), (6, 1, Piece.YELLOW), (6, 2, Piece.YELLOW), (6, 3, Piece.YELLOW)])
        self.assertTrue(b2.check_win(Piece.YELLOW))

    def test_check_win_custom_length(self):
        """Test if the win_length parameter is respected."""
        b = Board()
        b.move_pieces([(0, Piece.RED), (1, Piece.RED), (2, Piece.RED)])
        # Should be false for default (4)
        self.assertFalse(b.check_win(Piece.RED))
        # Should be true for custom length 3
        self.assertTrue(b.check_win(Piece.RED, win_length=3))

    def test_getitem(self):
        b = Board()
        b.move_piece(0, Piece.RED)
        self.assertEqual(Piece.RED, b[0][0])

    @patch('builtins.input', return_value="")
    @patch('builtins.print')
    def test_local_human_init_default(self, mock_print, mock_input):
        player = LocalHuman()
        self.assertEqual("Anonymous", player.name)

    @patch('builtins.input', return_value="  <script>alert()</script> SuperHacker67!   ")
    @patch('builtins.print')
    def test_local_human_init(self, mock_print, mock_input):
        player = LocalHuman()
        self.assertEqual("scriptalerts", player.name)

    @patch('builtins.input', return_value="Alice")
    @patch('builtins.print')
    def test_local_human_move(self, mock_print, mock_input):
        b = Board()
        for p in Piece:
            with self.subTest(p=p):
                player = LocalHuman()
                with patch('builtins.input', return_value=" 1 "):
                    col = player.move(b, p)
                    self.assertEqual(1, col)

    def test_local_bot_move(self):
        b = Board()
        player = LocalBot("Alice", bot.rand)
        self.assertEqual("Alice", player.name)
        for p in Piece:
            with self.subTest(p=p):
                m = player.move(b, p)
                self.assertIn(m, range(0, b.cols))

    def test_game_init(self):
        b = Board()
        alice = LocalBot("Alice", bot.rand)
        bob = LocalBot("Bob", bot.rand)
        g = Game(b, red=alice, yellow=bob)
        self.assertIs(alice, g.players[Piece.RED])
        self.assertIs(bob, g.players[Piece.YELLOW])
        self.assertEqual(Piece.RED, g.current)
        self.assertTrue(g.game_id)

    def test_game_init_id(self):
        b = Board()
        alice = LocalBot("Alice", bot.rand)
        bob = LocalBot("Bob", bot.rand)
        b = Game(b, red=alice, yellow=bob, game_id="unique-str")
        self.assertEqual("unique-str", b.game_id)


if __name__ == '__main__':
    unittest.main()
