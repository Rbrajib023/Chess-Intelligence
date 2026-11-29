
from modules.chesscom import fetch_latest_games
from modules.pgn_parser import parse_pgn
from modules.chess_engine import analyze_game

username = "Rbrajib"

games = fetch_latest_games(username)

if not games:
    print("No games found!")
    exit()

parsed_game = parse_pgn(games[0]["pgn"])

print("\nAnalysing:")
print(parsed_game["white"], "vs", parsed_game["black"])
print("Result:", parsed_game["result"])

analysis = analyze_game(parsed_game, depth=12)

print("\n========== GAME ANALYSIS ==========")

for move in analysis:

    print("\nMove:", move["move_number"])
    print("Player:", move["player"])
    print("Played:", move["played_move"])
    print("Best move:", move["best_move"])
    print("Centipawn loss:", move["centipawn_loss"])
    print("Classification:", move["classification"])

print("\nAnalysis completed!")

