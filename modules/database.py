
import sqlite3
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "chess_intelligence.db"


def get_connection():
    """Create a database connection."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db():
    """Create tables and safely update the existing schema."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_url TEXT UNIQUE NOT NULL,
                username TEXT NOT NULL,
                white TEXT,
                black TEXT,
                result TEXT,
                user_color TEXT,
                opponent TEXT,
                game_date TEXT,
                end_time INTEGER,
                time_class TEXT,
                pgn TEXT,
                summary_json TEXT,
                ai_report TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS move_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_url TEXT NOT NULL,
                ply INTEGER,
                move_number INTEGER,
                player TEXT,
                played_move TEXT,
                played_uci TEXT,
                best_move TEXT,
                best_move_uci TEXT,
                best_line TEXT,
                position_fen TEXT,
                evaluation_before INTEGER,
                evaluation_after INTEGER,
                evaluation_before_text TEXT,
                evaluation_after_text TEXT,
                centipawn_loss INTEGER,
                classification TEXT,
                FOREIGN KEY (game_url)
                    REFERENCES games(game_url)
                    ON DELETE CASCADE,
                UNIQUE(game_url, ply)
            )
        """)

        # Add source to older databases without deleting existing data.
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(games)"
            ).fetchall()
        }

        if "source" not in columns:
            connection.execute("""
                ALTER TABLE games
                ADD COLUMN source TEXT DEFAULT 'chess.com'
            """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_games_username
            ON games(username)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_games_created_at
            ON games(created_at)
        """)


def game_exists(game_url):
    """Check whether a game is already stored."""

    with get_connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM games WHERE game_url = ?",
            (game_url,)
        ).fetchone()

    return row is not None


def save_game_analysis(game_result):
    """Save game details and all move analyses."""

    game_url = game_result.get("game_url")

    if not game_url:
        raise ValueError(
            "A unique game_url is required to save a game. "
            "For local PGNs, generate an internal ID such as pgn:<uuid>."
        )

    username = game_result.get("username", "PGN Import")
    user_color = game_result.get("user_color")

    white = game_result.get("white")
    black = game_result.get("black")

    if user_color == "White":
        opponent = black
    elif user_color == "Black":
        opponent = white
    else:
        opponent = None

    summary = game_result.get("summary", {})

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO games (
                game_url,
                username,
                white,
                black,
                result,
                user_color,
                opponent,
                game_date,
                end_time,
                time_class,
                pgn,
                summary_json,
                source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(game_url) DO UPDATE SET
                username = excluded.username,
                white = excluded.white,
                black = excluded.black,
                result = excluded.result,
                user_color = excluded.user_color,
                opponent = excluded.opponent,
                game_date = excluded.game_date,
                end_time = excluded.end_time,
                time_class = excluded.time_class,
                pgn = excluded.pgn,
                summary_json = excluded.summary_json,
                source = excluded.source
        """, (
            game_url,
            username,
            white,
            black,
            game_result.get("result"),
            user_color,
            opponent,
            game_result.get("date"),
            game_result.get("end_time"),
            game_result.get("time_class"),
            game_result.get("pgn"),
            json.dumps(summary),
            game_result.get("source", "chess.com")
        ))

        # Replace the move records for this game.
        connection.execute(
            "DELETE FROM move_analyses WHERE game_url = ?",
            (game_url,)
        )

        for move in game_result.get("analysis", []):

            connection.execute("""
                INSERT INTO move_analyses (
                    game_url,
                    ply,
                    move_number,
                    player,
                    played_move,
                    played_uci,
                    best_move,
                    best_move_uci,
                    best_line,
                    position_fen,
                    evaluation_before,
                    evaluation_after,
                    evaluation_before_text,
                    evaluation_after_text,
                    centipawn_loss,
                    classification
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                game_url,
                move.get("ply"),
                move.get("move_number"),
                move.get("player"),
                move.get("played_move"),
                move.get("played_uci"),
                move.get("best_move"),
                move.get("best_move_uci"),
                move.get("best_line"),
                move.get("position_fen"),
                move.get("evaluation_before"),
                move.get("evaluation_after"),
                move.get("evaluation_before_text"),
                move.get("evaluation_after_text"),
                move.get("centipawn_loss"),
                move.get("classification")
            ))


def update_ai_report(game_url, report):
    """Save the AI coach's report for a game."""

    with get_connection() as connection:
        connection.execute("""
            UPDATE games
            SET ai_report = ?
            WHERE game_url = ?
        """, (report, game_url))


def get_game(game_url):
    """Retrieve one game and decode its summary."""

    with get_connection() as connection:
        row = connection.execute("""
            SELECT *
            FROM games
            WHERE game_url = ?
        """, (game_url,)).fetchone()

    if not row:
        return None

    game = dict(row)

    try:
        game["summary"] = json.loads(
            game.get("summary_json") or "{}"
        )
    except json.JSONDecodeError:
        game["summary"] = {}

    return game


def get_moves_for_game(game_url):
    """Retrieve all move analyses for one game."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM move_analyses
            WHERE game_url = ?
            ORDER BY ply ASC
        """, (game_url,)).fetchall()

    return [dict(row) for row in rows]


def get_recent_games(username=None, limit=20):
    """Retrieve recent games, optionally filtered by username."""

    with get_connection() as connection:

        if username:
            rows = connection.execute("""
                SELECT *
                FROM games
                WHERE username = ?
                ORDER BY
                    COALESCE(end_time, 0) DESC,
                    created_at DESC
                LIMIT ?
            """, (username, limit)).fetchall()

        else:
            rows = connection.execute("""
                SELECT *
                FROM games
                ORDER BY
                    COALESCE(end_time, 0) DESC,
                    created_at DESC
                LIMIT ?
            """, (limit,)).fetchall()

    games = []

    for row in rows:
        game = dict(row)

        try:
            game["summary"] = json.loads(
                game.get("summary_json") or "{}"
            )
        except json.JSONDecodeError:
            game["summary"] = {}

        games.append(game)

    return games

