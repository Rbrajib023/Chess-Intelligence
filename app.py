

import uuid
from io import StringIO

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from modules.agent import (
    run_game_analysis,
    analyse_game_by_url,
    analyse_single_game,
    create_summary
)

from modules.chesscom import fetch_recent_games
from modules.pgn_parser import parse_pgn_games
from modules.chess_engine import analyze_game

from modules.ai_module import explain_game_analysis

from modules.database import (
    init_db,
    save_game_analysis,
    update_ai_report,
    get_game,
    get_moves_for_game,
    get_recent_games,
    game_exists
)


app = Flask(__name__)

app.secret_key = "chess-intelligence-dev-key"

# Maximum uploaded PGN size: 5 MB
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

init_db()


# --------------------------------------------------
# HOME DASHBOARD
# --------------------------------------------------

@app.route("/")
def index():

    username = request.args.get("username", "Rbrajib").strip()

    games = get_recent_games(username, limit=20)

    return render_template(
        "index.html",
        games=games,
        username=username
    )


# --------------------------------------------------
# HELPER: SAVE ANALYSIS AND GENERATE AI REPORT
# --------------------------------------------------

def save_with_ai_report(result):

    save_game_analysis(result)

    report = explain_game_analysis(result)

    update_ai_report(
        result["game_url"],
        report
    )


# --------------------------------------------------
# 1. ANALYSE LATEST CHESS.COM GAME
# --------------------------------------------------

@app.route("/analyse", methods=["POST"])
def analyse():

    username = request.form.get("username", "").strip()

    if not username:
        flash("Please enter a Chess.com username.")
        return redirect(url_for("index"))

    try:

        result = run_game_analysis(
            username,
            depth=12
        )

        if not result or "error" in result:
            flash(
                result.get("error", "Unable to analyse game.")
                if result else "Unable to analyse game."
            )
            return redirect(url_for("index"))

        save_with_ai_report(result)

        return redirect(
            url_for(
                "game_detail",
                url=result["game_url"]
            )
        )

    except Exception as error:

        app.logger.exception("Latest game analysis failed")

        flash(f"Analysis failed: {error}")

        return redirect(url_for("index"))


# --------------------------------------------------
# 2. ANALYSE A SPECIFIC CHESS.COM GAME URL
# --------------------------------------------------

@app.route("/analyse-url", methods=["POST"])
def analyse_url():

    username = request.form.get("username", "").strip()
    game_url = request.form.get("game_url", "").strip()

    if not username or not game_url:
        flash("Please provide both username and game URL.")
        return redirect(url_for("index"))

    try:

        result = analyse_game_by_url(
            username,
            game_url,
            depth=12
        )

        if not result or "error" in result:
            flash(
                result.get("error", "Unable to analyse game.")
                if result else "Unable to analyse game."
            )
            return redirect(url_for("index"))

        save_with_ai_report(result)

        return redirect(
            url_for(
                "game_detail",
                url=result["game_url"]
            )
        )

    except Exception as error:

        app.logger.exception("URL analysis failed")

        flash(f"Analysis failed: {error}")

        return redirect(url_for("index"))


# --------------------------------------------------
# 3. IMPORT LATEST CHESS.COM GAMES
# --------------------------------------------------

@app.route("/import-history", methods=["POST"])
def import_history():

    username = request.form.get("username", "").strip()

    if not username:
        flash("Please enter a Chess.com username.")
        return redirect(url_for("index"))

    try:

        print(f"Fetching recent games for {username}...")

        games = fetch_recent_games(
            username,
            limit=50
        )

        if not games:
            flash("No Chess.com games found.")
            return redirect(url_for("index"))

        imported = 0
        skipped = 0
        failed = 0
        latest_saved_url = None

        for index, game_data in enumerate(games, start=1):

            game_url = game_data.get("url")

            print(
                f"Importing game {index}/{len(games)}..."
            )

            if not game_url:
                failed += 1
                continue

            # Avoid repeating expensive Stockfish analysis.
            if game_exists(game_url):
                skipped += 1
                continue

            try:

                result = analyse_single_game(
                    game_data,
                    username,
                    depth=12
                )

                if not result or "error" in result:
                    failed += 1
                    continue

                # Bulk import stores Stockfish analysis.
                # AI reports can be generated individually later.
                save_game_analysis(result)

                imported += 1
                latest_saved_url = game_url

            except Exception:

                app.logger.exception(
                    f"Failed to import game: {game_url}"
                )

                failed += 1

        flash(
            f"Import finished! Imported: {imported}, "
            f"already stored: {skipped}, failed: {failed}."
        )

        if latest_saved_url:
            return redirect(
                url_for(
                    "game_detail",
                    url=latest_saved_url
                )
            )

        return redirect(
            url_for("index", username=username)
        )

    except Exception as error:

        app.logger.exception("History import failed")

        flash(f"History import failed: {error}")

        return redirect(url_for("index"))


# --------------------------------------------------
# 4. ANALYSE PGN TEXT OR UPLOADED PGN FILE
# --------------------------------------------------

@app.route("/analyse-pgn", methods=["POST"])
def analyse_pgn():

    pgn_text = request.form.get("pgn_text", "").strip()

    uploaded_file = request.files.get("pgn_file")

    selected_color = request.form.get(
        "user_color",
        "White"
    )

    if selected_color not in ("White", "Black"):
        flash("Please select White or Black.")
        return redirect(url_for("index"))

    # Prefer uploaded file when one is provided.
    if uploaded_file and uploaded_file.filename:

        if not uploaded_file.filename.lower().endswith(".pgn"):
            flash("Please upload a .pgn file.")
            return redirect(url_for("index"))

        try:
            pgn_text = uploaded_file.read().decode("utf-8-sig")

        except UnicodeDecodeError:
            flash("Could not read the PGN file. Use UTF-8 encoding.")
            return redirect(url_for("index"))

    if not pgn_text:
        flash("Please paste PGN text or upload a PGN file.")
        return redirect(url_for("index"))

    try:

        parsed_games = parse_pgn_games(pgn_text)

        if not parsed_games:
            flash("No valid games were found in the PGN.")
            return redirect(url_for("index"))

        saved = 0
        failed = 0
        first_saved_url = None

        for index, parsed_game in enumerate(parsed_games, start=1):

            print(
                f"Analysing PGN game {index}/{len(parsed_games)}..."
            )

            try:

                analysis = analyze_game(
                    parsed_game,
                    depth=12
                )

                user_moves = [
                    move for move in analysis
                    if move["player"] == selected_color
                ]

                game_id = f"pgn:{uuid.uuid4()}"

                result = {
                    "username": "PGN Import",
                    "white": parsed_game["white"],
                    "black": parsed_game["black"],
                    "result": parsed_game["result"],
                    "date": parsed_game["date"],
                    "end_time": None,
                    "time_class": None,
                    "pgn": pgn_text,
                    "user_color": selected_color,
                    "game_url": game_id,
                    "source": "pgn",
                    "summary": create_summary(
                        analysis,
                        selected_color
                    ),
                    "analysis": analysis,
                    "user_moves": user_moves
                }

                # Save Stockfish analysis first.
                save_game_analysis(result)

                saved += 1

                if first_saved_url is None:
                    first_saved_url = game_id

            except Exception:

                app.logger.exception(
                    f"PGN game {index} failed"
                )

                failed += 1

        flash(
            f"PGN processing finished! Saved: {saved}, "
            f"failed: {failed}."
        )

        if first_saved_url:
            return redirect(
                url_for(
                    "game_detail",
                    url=first_saved_url
                )
            )

        return redirect(url_for("index"))

    except Exception as error:

        app.logger.exception("PGN processing failed")

        flash(f"PGN analysis failed: {error}")

        return redirect(url_for("index"))


# --------------------------------------------------
# GENERATE / REGENERATE AI COACHING REPORT
# --------------------------------------------------

@app.route("/generate-ai-report", methods=["POST"])
def generate_ai_report():

    game_url = request.form.get("game_url", "").strip()

    if not game_url:
        flash("Game reference is missing.")
        return redirect(url_for("index"))

    try:
        # Retrieve the saved game and Stockfish analysis.
        game = get_game(game_url)

        if not game:
            flash("Game not found in database.")
            return redirect(url_for("index"))

        moves = get_moves_for_game(game_url)

        if not moves:
            flash("No Stockfish analysis found for this game.")
            return redirect(url_for("game_detail", url=game_url))

        # Reconstruct the data expected by the AI module.
        user_color = game.get("user_color")

        game_result = {
            "username": game.get("username", "Unknown player"),
            "white": game.get("white", "Unknown"),
            "black": game.get("black", "Unknown"),
            "result": game.get("result", "Unknown"),
            "user_color": user_color,
            "summary": create_summary(moves, user_color),
            "analysis": moves,
            "user_moves": [
                move for move in moves
                if not user_color or move.get("player") == user_color
            ]
        }

        # Generate the AI coaching report using Groq.
        report = explain_game_analysis(game_result)

        # Save the report in SQLite.
        update_ai_report(game_url, report)

        flash("AI coaching report generated successfully!")

    except Exception as error:

        app.logger.exception("AI report generation failed")

        flash(f"Could not generate AI report: {error}")

    return redirect(
        url_for("game_detail", url=game_url)
    )



# --------------------------------------------------
# GAME DETAIL PAGE
# --------------------------------------------------

@app.route("/game")
def game_detail():

    game_url = request.args.get("url")

    if not game_url:
        flash("Game URL is missing.")
        return redirect(url_for("index"))

    game = get_game(game_url)

    if not game:
        flash("Game not found in database.")
        return redirect(url_for("index"))

    moves = get_moves_for_game(game_url)

    return render_template(
        "game.html",
        game=game,
        moves=moves
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/health")
def health():

    return {
        "status": "running",
        "application": "Chess Intelligence"
    }


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    flash("PGN file is too large. Maximum size is 5 MB.")

    return redirect(url_for("index"))


@app.errorhandler(500)
def internal_error(error):

    app.logger.exception("Internal server error")

    return "An internal server error occurred.", 500


if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
