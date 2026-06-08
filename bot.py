import random

from c_bot_bridge import get_best_move as get_c_bot_move
from game import Board, Piece


def leftmost(board: Board, piece: Piece) -> int:
    for c in range(board.cols):
        if board.is_column_playable(c):
            return c
    raise ValueError("Board appears full")


def rightmost(board: Board, piece: Piece) -> int:
    for c in reversed(range(board.cols)):
        if board.is_column_playable(c):
            return c
    raise ValueError("Board appears full")


def rand(board: Board, piece: Piece) -> int:
    choices = [
        c for c in range(board.cols) if board.is_column_playable(c)]
    if not choices:
        raise ValueError("Board appears full")
    return random.choice(choices)


def invalid(board: Board, piece: Piece) -> int:
    return board.cols

def humus(board: Board, piece: Piece) -> int:
    valid_cols = [c for c in range(board.cols) if board.is_column_playable(c)]
    print(f"Valid columns: {valid_cols}")
    while True:
        line = input(f"Select a column for {piece.name} ({board.cols} columns): ")
        try:
            col = Board.parse_column(line)
        except ValueError as e:
            print(f"Invalid move: {e}. Try again.")
            continue
        if col not in valid_cols:
            print(f"Invalid move: Column {col} is not playable. Try again.")
            continue
        return col

def simple(board: Board, piece: Piece) -> int:
    # Check for winning move
    for c in range(board.cols):
        if board.is_column_playable(c):
            temp_board = board.copy()
            temp_board.move_piece(c, piece)
            if temp_board.check_win(piece):
                return c

    # Check for blocking opponent's winning move
    opponent = piece.opponent()
    for c in range(board.cols):
        if board.is_column_playable(c):
            temp_board = board.copy()
            temp_board.move_piece(c, opponent)
            if temp_board.check_win(opponent):
                return c

    # Otherwise, pick a random valid column
    return rand(board, piece)

def sim_1lk(board: Board, piece: Piece) -> int:
    # Simulate one random game for each valid move and pick the move with the best outcome
    valid_cols = [c for c in range(board.cols) if board.is_column_playable(c)]
    best_col = None
    best_score = float('-inf')
    opponent = piece.opponent()

    for col in valid_cols:
        temp_board = board.copy()
        temp_board.move_piece(col, piece)
        if temp_board.check_win(piece):
            return col  # Immediate win

        # Simulate opponent's response
        opponent_moves = [c for c in range(temp_board.cols) if temp_board.is_column_playable(c)]
        if not opponent_moves:
            score = 0  # Tie
        else:
            opponent_col = random.choice(opponent_moves)
            temp_board.move_piece(opponent_col, opponent)
            if temp_board.check_win(opponent):
                score = -1  # Opponent wins
            else:
                score = 0  # Neutral outcome

        if score > best_score:
            best_score = score
            best_col = col

    return best_col

def _playable_columns(board: Board) -> list[int]:
    return [c for c in range(board.cols) if board.is_column_playable(c)]


def _evaluate_future(board: Board, turn: Piece, root: Piece, plies_left: int) -> int:
    if board.check_win(root):
        return 1_000_000 + plies_left
    if board.check_win(root.opponent()):
        return -1_000_000 - plies_left
    if plies_left == 0 or board.is_full():
        return 0

    moves = _playable_columns(board)
    if not moves:
        return 0

    if turn == root:
        best = float('-inf')
        for col in moves:
            next_board = board.copy()
            next_board.move_piece(col, turn)
            score = _evaluate_future(next_board, turn.opponent(), root, plies_left - 1)
            best = max(best, score)
        return best

    best = float('inf')
    for col in moves:
        next_board = board.copy()
        next_board.move_piece(col, turn)
        score = _evaluate_future(next_board, turn.opponent(), root, plies_left - 1)
        best = min(best, score)
    return best


def sim_3lk(board: Board, piece: Piece) -> int:
    valid_cols = _playable_columns(board)
    if not valid_cols:
        raise ValueError("Board appears full")

    best_col = valid_cols[0]
    best_score = float('-inf')
    center = (board.cols - 1) / 2

    for col in valid_cols:
        temp_board = board.copy()
        temp_board.move_piece(col, piece)
        if temp_board.check_win(piece):
            return col

        score = _evaluate_future(
            temp_board,
            piece.opponent(),
            piece,
            plies_left=5,
        )

        if (
            score > best_score
            or (
                score == best_score
                and abs(col - center) < abs(best_col - center)
            )
        ):
            best_score = score
            best_col = col

    return best_col


def _score_position(board: Board, root: Piece) -> int:
    if board.check_win(root):
        return 1_000_000
    if board.check_win(root.opponent()):
        return -1_000_000
    return 0


def _minmax(board: Board, turn: Piece, root: Piece, depth: int) -> int:
    score = _score_position(board, root)
    if score != 0 or depth == 0 or board.is_full():
        return score

    moves = _playable_columns(board)
    if turn == root:
        best = float('-inf')
        for col in moves:
            next_board = board.copy()
            next_board.move_piece(col, turn)
            best = max(best, _minmax(next_board, turn.opponent(), root, depth - 1))
        return best

    best = float('inf')
    for col in moves:
        next_board = board.copy()
        next_board.move_piece(col, turn)
        best = min(best, _minmax(next_board, turn.opponent(), root, depth - 1))
    return best


def minmax(board: Board, piece: Piece) -> int:
    valid_cols = _playable_columns(board)
    if not valid_cols:
        raise ValueError("Board appears full")

    best_col = valid_cols[0]
    best_score = float('-inf')
    center = (board.cols - 1) / 2

    for col in valid_cols:
        temp_board = board.copy()
        temp_board.move_piece(col, piece)
        if temp_board.check_win(piece):
            return col

        score = _minmax(temp_board, piece.opponent(), piece, depth=1)
        if (
            score > best_score
            or (
                score == best_score
                and abs(col - center) < abs(best_col - center)
            )
        ):
            best_score = score
            best_col = col

    return best_col


def c_bot(board: Board, piece: Piece) -> int:
    try:
        return get_c_bot_move(board, piece, depth=2)
    except (FileNotFoundError, OSError, RuntimeError, ValueError):
        return minmax(board, piece)


c_minmax = c_bot