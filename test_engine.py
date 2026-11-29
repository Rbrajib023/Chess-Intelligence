
from modules.chess_engine import analyze_position

# Standard starting chess position
fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

result = analyze_position(fen, depth=15)

print("Stockfish Analysis")
print("----------------------")

print("Evaluation:", result["evaluation"])
print("Evaluation CP:", result["evaluation_cp"])
print("Mate in:", result["mate_in"])
print("Best move:", result["best_move_san"])
print("Best move UCI:", result["best_move_uci"])
print("Suggested continuation:", result["principal_variation"])
