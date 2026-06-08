import argparse
import sys

from client import run_client
import game
from local import run_basic, run_bot
from server import run_server


def main():
    parser = argparse.ArgumentParser(description="Basic Mode vs. Client/Server")
    parser.add_argument(
        '--mode',
        choices=['basic', 'bot', 'server', 'client'],
        default='basic',
        help="Run as server or as client (default: basic)")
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
        default=game.DEFAULT_COLUMNS,
        help=f"The number of columns (default: {game.DEFAULT_COLUMNS})")
    parser.add_argument(
        "--rows",
        type=int,
        default=game.DEFAULT_ROWS,
        help=f"The number of rows (default: {game.DEFAULT_ROWS})")
    parser.add_argument(
        "--bot",
        type=str,
        default="rand",
        help="The name of the bot to play locally")
    args = parser.parse_args()
    match args.mode:
        case 'server':
            run_server(host=args.host, port=args.port, cols=args.cols, rows=args.rows)
        case 'client':
            run_client(host=args.host, port=args.port, bot_name=args.bot)
        case 'basic':
            run_basic(cols=args.cols, rows=args.rows)
        case 'bot':
            run_bot(cols=args.cols, rows=args.rows, bot_name=args.bot)
        case _:
            print(f"Invalid Mode: {args.mode}")
            sys.exit(1)


if __name__ == '__main__':
    main()
