import argparse
import socket
import sys

import bot
from game import Board, IllegalMoveError, Piece
from local import LocalBot, LocalHuman
from protocol import recv_msg, send_msg


def run_client(host: str, port: int, bot_name: str):
    """Starts a game client."""
    if bot_name:
        if not hasattr(bot, bot_name):
            print(f"Unrecognized Bot: {bot_name}")
            sys.exit(1)
        player = LocalBot(name=bot_name, move=getattr(bot, bot_name))
        print(f"Starting client as bot {bot_name}")
    else:
        player = LocalHuman()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.connect((host, port))
        except ConnectionRefusedError as e:
            print(f"Could not connect to the server: {e}")
            return
        send_msg(s, {"type": "JOIN_GAME", "payload": {"name": player.name}})
        print("Waiting in lobby for an opponent ⏳...")

        while True:
            msg = recv_msg(s)
            if not msg:
                print("Server connection lost.")
                return
            msg_type = msg.get("type")
            payload = msg.get("payload", {})
            if msg_type == "GAME_START":
                my_piece = payload["your_piece"]
                print(f"\nGame Started! Opponent: {payload['opponent_name']}")
                print(f"You are playing as: {my_piece} (First turn: {payload['current_turn']})")
            elif msg_type == "REQUEST_MOVE":
                board_state = Board.from_dict(payload["board_state"])
                print(board_state)
                my_piece = payload["your_piece"]
                timeout = payload.get("timeout")
                prompt = f"Your turn {player.name} ({my_piece}), Make your Selection(0-{board_state.cols-1}):"
                move = None
                while move is None:
                    try:
                        move = player.move(board_state, Piece[my_piece])
                    except IllegalMoveError as e:
                        print(f"{e}, try again.")
                        move = None
                        continue
                # Send move off to the server
                send_msg(s, {"type": "SUBMIT_MOVE", "payload": {"column": move}})
            elif msg_type == "MOVE_UPDATE":
                print(f"\n🎬 {payload['last_move_by']} dropped a piece in column {payload['column']}")
            
                # If it's the opponent's turn next, render the board and show status
                if payload["next_turn"] != "NONE" and payload["next_turn"] != my_piece:
                    board_state = Board.from_dict(payload["board_state"])
                    print(board_state)
                    print(f"⏳ Waiting for opponent ({payload['next_turn']}) to move...")

            elif msg_type == "ERROR":
                # Handles things like Column Full or Out of Bounds
                print(f"❌ Error: {payload['message']}")
                # Note: The server will instantly follow this up with a brand new REQUEST_MOVE

            elif msg_type == "GAME_OVER":
                print("\n🏁 === GAME OVER === 🏁")
                print(f"📢 Reason: {payload['reason']}")
            
                if payload["result"] == "WIN":
                    if payload["winner"] == my_piece:
                        print("🎉 Victory! You won the match!")
                    else:
                        print("💀 Defeat! Your opponent won.")
                else:
                    print("🤝 Draw! The board is completely locked up.")
                    break
            else:
                print(f"Unrecognized message type: {msg_type}")


def main():
    parser = argparse.ArgumentParser(description="Client Arguments")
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
        "--bot",
        type=str,
        default=None,
        help="The name of the bot to play as")
    args = parser.parse_args()
    run_client(host=args.host, port=args.port, bot_name=args.bot)


if __name__ == '__main__':
    main()
