
from modules.chesscom import (
    fetch_latest_games,
    fetch_recent_games,
    fetch_game_by_url
)
from modules.pgn_parser import parse_pgn
from modules.chess_engine import analyze_game


def identify_player_color(parsed_game, username):
    """Identify whether the Chess.com player is White or Black."""

    username = username.strip().lower()

    if parsed_game["white"].lower() == username:
        return "White"

    if parsed_game["black"].lower() == username:
        return "Black"

    return None


def create_summary(analysis, user_color=None):
    """Generate move-classification statistics."""

    if user_color:
        selected_moves = [
            move for move in analysis
            if move["player"] == user_color
        ]
    else:
        selected_moves = analysis

    summary = {
        "total_moves": len(selected_moves),
        "blunders": 0,
        "mistakes": 0,
        "inaccuracies": 0,
        "acceptable": 0
    }

    for move in selected_moves:
        classification = move["classification"]

        if classification.startswith("Blunder"):
            summary["blunders"] += 1
        elif classification.startswith("Mistake"):
            summary["mistakes"] += 1
        elif classification.startswith("Inaccuracy"):
            summary["inaccuracies"] += 1
        elif classification == "Acceptable":
            summary["acceptable"] += 1

    return summary


def analyse_single_game(game_data, username, depth=12):
    """Analyse one Chess.com game."""

    pgn = game_data.get("pgn", "")

    parsed_game = parse_pgn(pgn)

    if not parsed_game:
        return {"error": "Could not parse the PGN."}

    user_color = identify_player_color(parsed_game, username)

    if not user_color:
        return {"error": "Username not found in this game."}

    print("Starting Stockfish analysis...")

    analysis = analyze_game(parsed_game, depth)

    user_moves = [
        move for move in analysis
        if move["player"] == user_color
    ]

    return {
        "username": username,
        "white": parsed_game["white"],
        "black": parsed_game["black"],
        "result": parsed_game["result"],
        "date": parsed_game["date"],
        "end_time": game_data.get("end_time"),
        "time_class": game_data.get("time_class"),
        "pgn": pgn,
        "user_color": user_color,
        "game_url": game_data.get("url"),
        "summary": create_summary(analysis, user_color),
        "analysis": analysis,
        "user_moves": user_moves
    }


def run_game_analysis(username, depth=12):
    """Fetch and analyse the player's latest Chess.com game."""

    print("Fetching Chess.com games...")

    games = fetch_latest_games(username)

    if not games:
        return {"error": "No games found."}

    latest_game = max(
        games,
        key=lambda game: game.get("end_time", 0)
    )

    print("Analysing latest game...")

    return analyse_single_game(
        latest_game,
        username,
        depth
    )


def analyse_game_by_url(username, game_url, depth=12):
    """Fetch and analyse a specific Chess.com game."""

    print("Searching for the requested game...")

    game_data = fetch_game_by_url(username, game_url)

    if not game_data:
        return {"error": "Game not found in this player's archives."}

    print("Analysing selected game...")

    return analyse_single_game(
        game_data,
        username,
        depth
    )


def import_recent_games(username, limit=50, depth=12):
    """
    Fetch the latest N games from Chess.com.

    This function returns raw game data for the import workflow.
    Database persistence and AI reports will be handled separately.
    """

    print(f"Fetching the latest {limit} games for {username}...")

    games = fetch_recent_games(username, limit)

    if not games:
        return []

    results = []

    for index, game_data in enumerate(games, start=1):
        print(f"Processing game {index}/{len(games)}...")

        result = analyse_single_game(
            game_data,
            username,
            depth
        )

        results.append(result)

    return results
