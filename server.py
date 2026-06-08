import argparse
from dataclasses import dataclass
import queue
import socket
import threading

from game import Board, DEFAULT_COLUMNS, DEFAULT_ROWS, Game, IllegalMoveError, MAX_INVALID_MOVES, Piece, Player
from protocol import recv_msg, send_msg


LOBBY_TIMEOUT = 5.0
MOVE_TIMEOUT = 30.0  # Time in seconds a player has to make a move


@dataclass
class RemotePlayer(Player):
    sock: socket.socket

    def move(self, b: Board, p: Piece) -> int:
        # Send the move request to the client
        send_msg(self.sock, {
            "type": "REQUEST_MOVE",
            "payload": {
                "board_state": b.to_dict(),
                "your_piece": p.name,
                "timeout": MOVE_TIMEOUT,
            }
        })
        self.sock.settimeout(MOVE_TIMEOUT)
        try:
            msg = recv_msg(self.sock)
            if not msg:
                raise ConnectionError(f"{self.name} disconnected.")
            msg_type = msg.get("type")
            if msg_type != "SUBMIT_MOVE":
                raise ConnectionError(f"Wrong message type: {msg_type}")

            return Board.parse_column(str(msg["payload"]["column"]))
        except socket.timeout:
            raise ConnectionError(f"{self.name} timed out.")
        finally:
            self.sock.settimeout(None)


class GameManager:
    """Tracks all active games running concurrently on the server."""
    def __init__(self):
        self.active_games = {}
        self.lock = threading.Lock()

    def register_game(self, game):
        with self.lock:
            self.active_games[game.game_id] = game

    def unregister_game(self, game):
        with self.lock:
            if game.game_id in self.active_games:
                del self.active_games[game.game_id]

    def __len__(self):
        with self.lock:
            return len(self.active_games)


def run_game(game: Game) -> Piece:
    """
    Run one game to completion.

    Return the winner, or None for a tie.
    """
    red = game.players[Piece.RED]
    yellow = game.players[Piece.YELLOW]
    print(f"[GAME STARTED] Game {game.game_id[:8]}: {red.name} (RED) vs {yellow.name} (YELLOW)")

    send_msg(red.sock, {"type": "GAME_START", "payload": {"your_piece": Piece.RED.name, "opponent_name": yellow.name, "current_turn": game.current.name}})
    send_msg(yellow.sock, {"type": "GAME_START", "payload": {"your_piece": Piece.YELLOW.name, "opponent_name": red.name, "current_turn": game.current.name}})

    invalid = 0
    while not game.board.is_full():
        current_player = game.players[game.current]
        opponent = game.current.opponent()
        opponent_player = game.players[game.current.opponent()]
        if invalid >= MAX_INVALID_MOVES:
            # prevent invalid move infinite loop
            end_payload = {"type": "GAME_OVER", "payload": {"result": "WIN", "winner": opponent.name, "reason": f"{game.current.name} exceeded {MAX_INVALID_MOVES} invalid moves!"}}
            for _, player in game.players.items():
                send_msg(player.sock, end_payload)
            return opponent

        # Advance the game one move
        col = None
        try:
            col = current_player.move(game.board, game.current)
            game.board.move_piece(col, game.current)
        except IllegalMoveError as e:
            send_msg(current_player.sock, {
                "type": "ERROR",
                "payload": {"code": "ILLEGAL_MOVE", "message": str(e)}
            })
            invalid += 1
            continue
        except ConnectionError:
            print(f"[TIMEOUT/DISCONNECT] {current_player.name} failed to respond.")

            # Notify the survivor that they won by timeout/forfeit
            end_payload = {
                "type": "GAME_OVER",
                "payload": {
                    "result": "WIN", 
                    "winner": opponent_player.name,
                    "reason": f"{game.current.name} timed out or disconnected! {opponent.name} wins."
                }
            }
            send_msg(opponent_player.sock, end_payload)
            return opponent

        win = game.board.check_win(game.current)
        broadcast_payload = {
            "type": "MOVE_UPDATE",
            "payload": {
                "last_move_by": game.current.name,
                "column": col,
                "board_state": game.board.to_dict(),
                "next_turn": game.current.opponent().name if not win else "NONE"
            }
        }
        for _, player in game.players.items():
            send_msg(player.sock, broadcast_payload)

        if win:
            end_payload = {"type": "GAME_OVER", "payload": {"result": "WIN", "winner": game.current.name, "reason": f"{current_player.name} won!"}}
            for _, player in game.players.items():
                send_msg(player.sock, end_payload)
            return game.current

        # Switch turns
        invalid = 0
        game.current = game.current.opponent()
    # Board is full
    tie_payload = {"type": "GAME_OVER", "payload": {"result": "TIE", "winner": None, "reason": "The board is full!"}}
    for _, player in game.players.items():
        send_msg(player.sock, tie_payload)
    return None


def handle_game(game: Game, manager: GameManager):
    manager.register_game(game)
    try:
        run_game(game)
    finally:
        print(f"[GAME ENDED] Game {game.game_id[:8]} concluded.")
        for _, player in game.players.items():
                player.sock.close()
        manager.unregister_game(game)


def run_lobby(lobby_queue: queue.Queue, manager: GameManager, cols: int, rows: int):
    """Background thread that constantly pairs up waiting clients safely."""
    while True:
        # Blocks until at least one player is available
        p1 = lobby_queue.get()
        # Blocks until a second player is available
        p2 = lobby_queue.get()

        board = Board(cols, rows)
        game = Game(board, p1, p2)
        game_thread = threading.Thread(
            target=handle_game,
            args=(game, manager),
            daemon=True)
        game_thread.start()


def run_server(host: str, port: int, cols: int, rows: int):
    """Starts a game server."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        s.listen()
        print(f"Server listening on {host}:{port}...")

        lobby_queue = queue.Queue()
        manager = GameManager()
        lobby_worker = threading.Thread(
            target=run_lobby,
            args=(lobby_queue, manager, cols, rows),
            daemon=True)
        lobby_worker.start()

        while True:
            try:
                sock, addr = s.accept()
                print(f"Client connected: {addr}")
                sock.settimeout(LOBBY_TIMEOUT)
                msg = recv_msg(sock)
                sock.settimeout(None) # Reset back to blocking mode for the lobby queue
                if not msg:
                    print(f"Client timeout or message failure: {addr}")
                    sock.close()
                    continue
                if not msg.get("type") == "JOIN_GAME":
                    print(f"Client failed to join: {addr}")
                    sock.close()
                    continue
                name = Player.sanitize_name(msg["payload"].get("name"))
                player = RemotePlayer(name=name, sock=sock)
                lobby_queue.put(player)
                print(f"[LOBBY] {player.name} joined. Queue size: {lobby_queue.qsize()}")
            except KeyboardInterrupt:
                print("\nShutting down server...")
                break


def main():
    parser = argparse.ArgumentParser(description="Server Arguments")
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="The host address (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=65432,
        help="The port number (default: 65432)"
    )
    parser.add_argument(
        "--cols",
        type=int,
        default=DEFAULT_COLUMNS,
        help=f"The number of columns (default: {DEFAULT_COLUMNS})")
    parser.add_argument(
        "--rows",
        type=int,
        default=DEFAULT_ROWS,
        help=f"The number of rows (default: {DEFAULT_ROWS})")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, cols=args.cols, rows=args.rows)


if __name__ == '__main__':
    main()
