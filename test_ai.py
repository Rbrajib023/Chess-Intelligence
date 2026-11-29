
from modules.agent import run_game_analysis
from modules.ai_module import explain_game_analysis

from modules.database import (
    init_db,
    save_game_analysis,
    update_ai_report,
    get_recent_games,
    get_game,
    get_moves_for_game
)


print("Starting Chess Intelligence...")

# 1. Initialize database
init_db()

# 2. Fetch and analyse game
result = run_game_analysis("Rbrajib", depth=12)

if "error" in result:
    print(result["error"])

else:
    # 3. Save game and Stockfish analysis
    save_game_analysis(result)

    print("\nGame URL:", result["game_url"])

    # 4. Generate AI report
    print("\nGenerating AI chess coach report...")

    explanation = explain_game_analysis(result)

    # 5. Save AI report
    update_ai_report(result["game_url"], explanation)

    print("\n========== AI CHESS COACH ==========\n")
    print(explanation)

    # 6. Verify database
    print("\n========== DATABASE VERIFICATION ==========")

    saved_game = get_game(result["game_url"])
    saved_moves = get_moves_for_game(result["game_url"])

    print("Saved game:", saved_game["white"], "vs", saved_game["black"])
    print("Result:", saved_game["result"])
    print("Opponent:", saved_game["opponent"])
    print("Stored move analyses:", len(saved_moves))
    print("AI report saved:", bool(saved_game["ai_report"]))

    # 7. Show recent game history
    print("\n========== RECENT GAMES ==========")

    history = get_recent_games("Rbrajib")

    for game in history:
        print(
            game["game_date"],
            game["white"],
            "vs",
            game["black"],
            "|",
            game["result"]
        )


