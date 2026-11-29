
from modules.agent import run_game_analysis

result = run_game_analysis("Rbrajib", depth=12)

if "error" in result:
    print(result["error"])

else:

    print("\n========== CHESS INTELLIGENCE ==========")

    print("Player:", result["username"])
    print("Opponent:", (
        result["black"]
        if result["user_color"] == "White"
        else result["white"]
    ))

    print("Your colour:", result["user_color"])
    print("Result:", result["result"])

    print("\n========== YOUR PERFORMANCE ==========")

    for key, value in result["summary"].items():
        print(key, ":", value)

    print("\n========== YOUR MISTAKES ==========")

    for move in result["user_moves"]:

        if move["classification"] != "Acceptable":

            print("------------------------")
            print("Move:", move["move_number"])
            print("Played:", move["played_move"])
            print("Best move:", move["best_move"])
            print("Classification:", move["classification"])
            print("Centipawn loss:", move["centipawn_loss"])
