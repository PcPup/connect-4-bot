from __future__ import annotations

import ctypes
import os
from pathlib import Path


class CBotBridge:
    def __init__(self):
        self._library = self._load_library()
        self._library.getBestMoveFromBoard.argtypes = [
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        self._library.getBestMoveFromBoard.restype = ctypes.c_int

    @staticmethod
    def _project_root() -> Path:
        return Path(__file__).resolve().parent.parent

    @classmethod
    def _candidate_paths(cls) -> list[Path]:
        override = os.environ.get("CONNECT4_CBOT_LIBRARY")
        if override:
            return [Path(override)]

        root = cls._project_root()
        if os.name == "nt":
            return [root / "c-bot.dll"]
        return [root / "libc-bot.so"]

    @classmethod
    def _load_library(cls):
        for candidate in cls._candidate_paths():
            if candidate.is_file():
                return ctypes.CDLL(str(candidate))
        raise FileNotFoundError("C bot library not found.")

    def best_move(self, board, piece, depth: int = 2) -> int:
        board_state = board.to_dict()
        if not board_state or not board_state[0]:
            raise ValueError("Board is empty or malformed.")

        cells = [cell for column in board_state for cell in column]
        cell_array = (ctypes.c_int * len(cells))(*cells)
        move = self._library.getBestMoveFromBoard(
            cell_array,
            len(board_state),
            len(board_state[0]),
            depth,
        )
        if move < 0:
            raise RuntimeError("The C bot was unable to calculate a move.")
        return move


_bridge: CBotBridge | None = None


def get_best_move(board, piece, depth: int = 2) -> int:
    global _bridge
    if _bridge is None:
        _bridge = CBotBridge()
    return _bridge.best_move(board, piece, depth=depth)