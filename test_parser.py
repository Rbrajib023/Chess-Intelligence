
from modules.chesscom import fetch_latest_games
from modules.pgn_parser import parse_pgn

username = "Rbrajib"

games = fetch_latest_games(username)

if not games:
    print("No games found!")
else:

    game_data = games[0]

    parsed = parse_pgn(game_data["pgn"])

    if parsed:

        print("White:", parsed["white"])
        print("Black:", parsed["black"])
        print("Result:", parsed["result"])
        print("Total moves:", parsed["total_moves"])

        print("\nFirst 10 moves:")

        for move in parsed["moves"][:10]:
            print(move["move"], "|", move["uci"])

    else:
        print("Could not parse PGN.")
