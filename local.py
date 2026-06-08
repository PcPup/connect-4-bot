from dataclasses import dataclass
import sys
from typing import Callable

import bot
from game import Board, Game, IllegalMoveError, MAX_INVALID_MOVES, Piece, Player


@dataclass
class LocalHuman(Player):
    def __init__(self):
        line = input("Welcome Human, enter your name:")
        self.name = Player.sanitize_name(line)

    def move(self, b: Board, p: Piece) -> int:
        prompt = f"{self.name} ({p.name}), Make your Selection(0-{b.cols-1}):"
        line = input(prompt)
        col = Board.parse_column(line)
        return col


@dataclass
class LocalBot(Player):
    move: Callable[[Board, Piece], int]


def run_basic(cols: int, rows: int):
    board = Board(cols, rows)
    g = Game(
        board,
        red=LocalHuman(),
        yellow=LocalHuman())
    run_local(g)


def run_bot(cols: int, rows: int, bot_name: str):
    board = Board(cols, rows)
    if not hasattr(bot, bot_name):
        print(f"Unrecognized Bot: {bot_name}")
        sys.exit(1)
    bot_func = getattr(bot, bot_name)
    local_bot = LocalBot(name=bot_name, move=bot_func)
    g = Game(
        board=board,
        red=LocalHuman(),
        yellow=local_bot)
    run_local(g)


def run_local(game: Game) -> Piece:
    """
    Run one game to completion.

    Return the winner, or None for a tie.
    """
    invalid = 0
    while not game.board.is_full():
        if invalid >= MAX_INVALID_MOVES:
            # prevent invalid move infinite loop
            opponent = game.current.opponent()
            print(f"Too many invalid moves, {opponent} wins!")
            return opponent
        print(game.board)
        # Advance the game one move
        player = game.players[game.current]
        try:
            col = player.move(game.board, game.current)
            game.board.move_piece(col, game.current)
        except IllegalMoveError as e:
            invalid += 1
            # TODO: tell the player the error
            print(f"Illegal move: {e}")
            continue
        if game.board.check_win(game.current):
            print(game.board)
            print(f"{game.current} Player wins!")
            return game.current
        # Switch turns
        invalid = 0
        game.current = game.current.opponent()
    # Board is full
    print(game.board)
    print("The game ended in a tie!")
    return None
