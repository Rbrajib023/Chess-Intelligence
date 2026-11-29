
from modules.chesscom import fetch_latest_games

username = "Rbrajib"

games = fetch_latest_games(username)

print("Total games found:", len(games))

for game in games[:5]:

    white = game["white"]["username"]
    black = game["black"]["username"]

    result = game["white"]["result"]

    print("--------------------------")
    print("White:", white)
    print("Black:", black)
    print("Result:", result)
    print("Time Class:", game.get("time_class"))
    print("PGN available:", bool(game.get("pgn")))
