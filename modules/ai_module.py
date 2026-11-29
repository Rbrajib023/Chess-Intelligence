
import os
import json

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

MODEL = "openai/gpt-oss-120b"


def get_client():
    """Create the Groq client when an AI explanation is requested."""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found. Add it to your .env file."
        )

    return OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )


def get_important_moves(game_result, limit=5):
    """Select the most significant non-acceptable moves."""

    # Prefer the selected player's moves when available.
    moves = game_result.get("user_moves")

    # For games without a selected player, analyse both sides.
    if moves is None:
        moves = game_result.get("analysis", [])

    important_moves = [
        move for move in moves
        if move.get("classification") != "Acceptable"
    ]

    important_moves.sort(
        key=lambda move: (
            move.get("centipawn_loss")
            if move.get("centipawn_loss") is not None
            else -1
        ),
        reverse=True
    )

    return important_moves[:limit]


def explain_game_analysis(game_result):
    """Generate an AI coaching report from Stockfish analysis."""

    important_moves = get_important_moves(game_result)

    username = game_result.get("username", "Unknown player")
    white = game_result.get("white", "Unknown")
    black = game_result.get("black", "Unknown")
    user_color = game_result.get("user_color")
    result = game_result.get("result", "Unknown")

    if not game_result.get("analysis"):
        return "No Stockfish move analysis is available for this game."

    if not important_moves:
        return (
            "## Excellent performance!\n\n"
            "Stockfish did not identify any inaccuracies, mistakes, "
            "or blunders in the selected moves at the analysis depth "
            "used. This does not guarantee perfect play, but it is "
            "a promising result."
        )

    move_details = []

    for move in important_moves:
        move_details.append({
            "move_number": move.get("move_number"),
            "player": move.get("player"),
            "played_move": move.get("played_move"),
            "best_move": move.get("best_move"),
            "classification": move.get("classification"),
            "centipawn_loss": move.get("centipawn_loss"),
            "evaluation_before": move.get("evaluation_before_text"),
            "evaluation_after": move.get("evaluation_after_text"),
            "position_fen": move.get("position_fen"),
            "stockfish_best_line": move.get("best_line")
        })

    system_prompt = """
You are an experienced chess coach explaining computer-generated
chess analysis to an improving club-level player.

IMPORTANT RULES:

1. Stockfish is the source of all engine evaluations and suggested moves.
2. Never invent a move, square, piece, tactical idea, or variation.
3. Use the supplied FEN and principal variation as evidence.
4. Do not claim that a suggested move wins material unless the supplied
   information supports that conclusion.
5. Explain the difference between the played move and Stockfish's
   preferred move.
6. If the supplied information does not establish why a move is better,
   explicitly say that further board analysis is needed.
7. Do not treat every non-best move as a serious mistake.
8. Do not invent recurring weaknesses from a single game.
9. Keep the language accessible and constructive.
10. Do not manufacture additional engine evaluations.

Your job is to interpret the supplied analysis, not to replace Stockfish.
"""

    user_prompt = f"""
Analyse this completed chess game.

GAME INFORMATION
White: {white}
Black: {black}
Player being coached: {username}
Player's colour: {user_color or "Both players"}
Result: {result}

PERFORMANCE SUMMARY
{json.dumps(game_result.get("summary", {}), indent=2)}

IMPORTANT MOVES FROM STOCKFISH
{json.dumps(move_details, indent=2)}

Write a coaching report with these sections:

## 1. Game Overview
Briefly describe the overall performance using only the supplied data.

## 2. Critical Moves
Explain each supplied move:
- What the player played.
- What Stockfish preferred.
- The supplied evaluation loss and classification.
- Why the alternative may be better, using the supplied principal variation.
- What the player can learn from the position.

Do not invent tactical explanations if the supplied data is insufficient.

## 3. Improvement Areas
Identify tentative lessons from this game only. Do not claim a recurring
weakness without evidence.

## 4. Practical Recommendations
Give three specific and actionable chess-training recommendations.

## 5. Final Assessment
Give a balanced assessment of the game.

Use clear language, headings, and concise explanations.
"""

    client = get_client()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.2
    )

    report = response.choices[0].message.content

    if not report:
        raise ValueError("The AI returned an empty coaching report.")

    return report


