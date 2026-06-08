from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, unique
import json
import numpy as np
import re
from typing import Self
import uuid
try:
    from warnings import deprecated
except ImportError:
    def deprecated(message):
        def decorator(func):
            return func
        return decorator


DEFAULT_COLUMNS = 7
DEFAULT_ROWS = 6
DEFAULT_WIN_LENGTH = 4

@unique
class Piece(Enum):
    EMPTY = 0
    RED = 1
    YELLOW = 2

    def __str__(self):
        match self:
            case Piece.EMPTY:
                # A space character that should be as wide as an emoji
                return '\u3000'
            case Piece.RED:
                return '🔴'
            case Piece.YELLOW:
                return '🟡'
        return self.name

    def opponent(self):
        if self == Piece.EMPTY:
            raise ValueError()
        return Piece.YELLOW if self == Piece.RED else Piece.RED


class IllegalMoveError(ValueError):
    def __init__(self, message="Illegal move attempted"):
        super().__init__(message)


class Board():
    @property
    def cols(self):
        return self._cols

    @property
    def rows(self):
        return self._rows

    @property
    def board(self):
        return self._board

    def __init__(self, cols=DEFAULT_COLUMNS, rows=DEFAULT_ROWS):
        """Create an empty Board."""
        self._cols = cols
        self._rows = rows
        self._board = np.full((cols, rows), Piece.EMPTY)

    def __str__(self):
        """Return a string suitable for humans to view in a terminal."""
        matrix = np.flipud(np.transpose(self._board))
        return (
            '\n'.join(''.join(str(piece) for piece in row) for row in matrix)
            + '\n'
            # Fullwidth hyphen-minus (emoji width)
            + ('\uff0d' * self._cols)
            + '\n')

    def to_dict(self) -> dict:
        """Serialize to a data dict."""
        return [[piece.value for piece in col] for col in self._board]

    def to_json(self) -> str:
        """Serialize to a JSON string."""
        return json.dumps(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        """Create a Board instance from a data dict."""
        board = Board(cols=len(data), rows=len(data[0]))
        # Convert nested list of ints back to numpy array of Piece enums
        board._board = np.array([[Piece(val) for val in col] for col in data])
        return board

    @classmethod
    def from_json(cls, serialized_data: str) -> Self:
        """Create a Board instance from a JSON string."""
        return cls.from_dict(json.loads(serialized_data))

    def copy(self) -> Self:
        """Create a deep copy."""
        b = Board(self._cols, self._rows)
        b._board = self._board.copy()
        return b

    @classmethod
    def parse_column(cls, col: str) -> int:
        strip = col.strip()
        try:
            result = int(strip)
            return result
        except ValueError:
            pass
        raise IllegalMoveError(f"Column \"{strip}\" is invalid")

    def move_piece(self, col: int, piece: Piece):
        if not 0 <= col < self._cols:
            raise IllegalMoveError(f"Column {col} is out of bounds")
        row = self.get_next_open_row(col)
        if row is None:
            raise IllegalMoveError(f"Column {col} is full")
        self._board[col][row] = piece

    def move_pieces(self, pieces):
        for c, p in pieces:
            self.move_piece(c, p)

    @deprecated("Use move_piece() instead")
    def drop_piece(self, col: int, row: int, piece: Piece):
        self._put_piece(col, row, piece)

    def _put_piece(self, col: int, row: int, piece: Piece):
        # Expose for tests
        if not 0 <= col < self._cols:
            raise IllegalMoveError(f"Column {col} is out of bounds")
        if not 0 <= row < self._rows:
            raise IllegalMoveError(f"Row {row} is out of bounds")
        if self._board[col][row] != Piece.EMPTY:
            raise IllegalMoveError(f"Position ({col}, {row}) is full")
        self._board[col][row] = piece

    @deprecated("Use move_pieces() instead")
    def drop_pieces(self, pieces):
        self._put_pieces(pieces)

    def _put_pieces(self, pieces):
        # Expose for tests
        for c, r, p in pieces:
            self._put_piece(c, r, p)

    def is_full(self):
        return not any(
            self.is_column_playable(c) for c in range(self._cols))

    def is_column_playable(self, col):
        if not 0 <= col < self._cols:
            raise ValueError(f"Column {col} is out of bounds.")
        return self._board[col][self._rows-1] == Piece.EMPTY

    def get_next_open_row(self, col):
        if not 0 <= col < self._cols:
            raise IllegalMoveError(f"Column {col} is out of bounds")
        for r in range(self._rows):
            if self._board[col][r] == Piece.EMPTY:
                return r
        return None

    def check_win(self, piece, win_length=DEFAULT_WIN_LENGTH):
        if win_length <= 0:
            raise ValueError(f"Win length {win_length} must be positive.")
        # Check horizontal locations
        for c in range(self._cols-win_length+1):
            for r in range(self._rows):
                if all(self._board[c+walk][r] == piece for walk in range(win_length)):
                    return True
        # Check vertical locations
        for c in range(self._cols):
            for r in range(self._rows-win_length+1):
                if all(self._board[c][r+walk] == piece for walk in range(win_length)):
                    return True
        # Check positively sloped diagonals
        for c in range(self._cols-win_length+1):
            for r in range(self._rows-win_length+1):
                if all(self._board[c+walk][r+walk] == piece for walk in range(win_length)):
                    return True
        # Check negatively sloped diagonals
        for c in range(self._cols-win_length+1):
            for r in range(win_length-1, self._rows):
                if all(self._board[c+walk][r-walk] == piece for walk in range(win_length)):
                    return True
        return False

    def __getitem__(self, i):
        """
        Allow b.board[i] to be shorter: b[i]
        """
        return self._board[i]


MAX_NAME_LENGTH = 12
MAX_INVALID_MOVES = 5


@dataclass
class Player:
    name: str

    @abstractmethod
    def move(self, b: Board, p: Piece) -> int:
        pass

    @classmethod
    def sanitize_name(cls, name) -> str:
        name = name.strip()
        # Allow only letters, numbers, spaces, and standard punctuation
        name = re.sub(r'[^a-zA-Z0-9\s]', '', name)
        name = name[:MAX_NAME_LENGTH]
        return name or "Anonymous"


class Game:
    def __init__(self, board: Board, red: Player, yellow: Player, game_id: str = ""):
        self.board = board
        self.players = {
            Piece.RED: red,
            Piece.YELLOW: yellow,
        }
        self.current = Piece.RED
        self.game_id = game_id or str(uuid.uuid4())
