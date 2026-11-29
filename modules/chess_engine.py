
import os
import chess
import chess.engine


# ----------------------------------
# STOCKFISH CONFIGURATION
# ----------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ENGINE_PATH = os.path.join(
    BASE_DIR,
    "engines",
    "stockfish.exe"  # Change to your actual executable name
)


# ----------------------------------
# ANALYSE A SINGLE POSITION
# ----------------------------------

def analyze_position(fen, depth=15):

    if not os.path.exists(ENGINE_PATH):
        raise FileNotFoundError(
            f"Stockfish not found: {ENGINE_PATH}"
        )

    board = chess.Board(fen)

    engine = chess.engine.SimpleEngine.popen_uci(
        ENGINE_PATH
    )

    try:
        result = engine.analyse(
            board,
            chess.engine.Limit(depth=depth)
        )

        score = result["score"].white()
        best_move = result.get("pv", [None])[0]

        return {
            "evaluation_cp": score.score(),
            "evaluation": str(score),
            "mate_in": score.mate(),
            "best_move_san": (
                board.san(best_move)
                if best_move else None
            ),
            "best_move_uci": (
                best_move.uci()
                if best_move else None
            ),
            "principal_variation": (
                board.variation_san(result["pv"])
                if result.get("pv") else None
            )
        }

    finally:
        engine.quit()


# ----------------------------------
# CLASSIFY A MOVE
# ----------------------------------

def classify_move(before_score, after_score):

    before_mate = before_score.mate()
    after_mate = after_score.mate()

    before_cp = before_score.score()
    after_cp = after_score.score()

    # Player allows a forced checkmate
    if after_mate is not None and after_mate < 0:
        return None, "Blunder - allows forced mate"

    # Player misses a forced mate
    if before_mate is not None and before_mate > 0:
        return None, "Missed forced mate"

    # Incomparable or unavailable centipawn scores
    if before_cp is None or after_cp is None:
        return None, "Mate evaluation - review"

    centipawn_loss = max(0, before_cp - after_cp)

    if centipawn_loss >= 200:
        classification = "Blunder"

    elif centipawn_loss >= 100:
        classification = "Mistake"

    elif centipawn_loss >= 50:
        classification = "Inaccuracy"

    else:
        classification = "Acceptable"

    return centipawn_loss, classification


# ----------------------------------
# ANALYSE AN ENTIRE GAME
# ----------------------------------

def analyze_game(parsed_game, depth=12):

    if not os.path.exists(ENGINE_PATH):
        raise FileNotFoundError(
            f"Stockfish not found: {ENGINE_PATH}"
        )

    results = []

    engine = chess.engine.SimpleEngine.popen_uci(
        ENGINE_PATH
    )

    try:

        for index, move_data in enumerate(
            parsed_game["moves"]
        ):

            # Reconstruct position before the move
            board = chess.Board(move_data["fen"])

            if board.is_game_over():
                continue

            mover = board.turn

            # Evaluate before move
            before = engine.analyse(
                board,
                chess.engine.Limit(depth=depth)
            )

            best_move = before.get("pv", [None])[0]

            best_move_san = (
                board.san(best_move)
                if best_move else None
            )

            best_line = (
                board.variation_san(before["pv"])
                if before.get("pv") else None
            )

            position_fen = board.fen()

            before_score = before["score"].pov(mover)

            # Validate actual move
            played_move = chess.Move.from_uci(
                move_data["uci"]
            )

            if played_move not in board.legal_moves:
                raise ValueError(
                    f"Illegal move in PGN: {move_data['uci']}"
                )

            # Apply actual move
            board.push(played_move)

            # Evaluate after move
            after = engine.analyse(
                board,
                chess.engine.Limit(depth=depth)
            )

            after_score = after["score"].pov(mover)

            # Calculate centipawn loss
            cpl, classification = classify_move(
                before_score,
                after_score
            )

            results.append({

                "move_number": chess.Board(
                    move_data["fen"]
                ).fullmove_number,

                "ply": index + 1,

                "player": (
                    "White"
                    if mover == chess.WHITE
                    else "Black"
                ),

                "played_move": move_data["move"],
                "played_uci": move_data["uci"],

                "best_move": best_move_san,
                "best_move_uci": (
                    best_move.uci()
                    if best_move else None
                ),

                "best_line": best_line,

                "position_fen": position_fen,

                "evaluation_before": before_score.score(),
                "evaluation_after": after_score.score(),

                "evaluation_before_text": str(before_score),
                "evaluation_after_text": str(after_score),

                "centipawn_loss": cpl,
                "classification": classification

            })

    finally:
        engine.quit()

    return results



