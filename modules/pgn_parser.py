
import chess
import chess.pgn
import io


def _parse_game(game):
    """Convert one python-chess PGN game into our application format."""

    if game is None:
        return None

    headers = game.headers
    board = game.board()
    moves = []

    for index, move in enumerate(game.mainline_moves()):
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move found at ply {index + 1}")

        san_move = board.san(move)

        moves.append({
            "move": san_move,
            "uci": move.uci(),
            "fen": board.fen()
        })

        board.push(move)

    return {
        "white": headers.get("White", "Unknown"),
        "black": headers.get("Black", "Unknown"),
        "result": headers.get("Result", "*"),
        "date": headers.get("Date", "Unknown"),
        "event": headers.get("Event", "Unknown"),
        "site": headers.get("Site", "Unknown"),
        "round": headers.get("Round", "Unknown"),
        "total_moves": len(moves),
        "moves": moves,
        "initial_fen": game.board().fen(),
        "final_fen": board.fen()
    }


def parse_pgn(pgn_text):
    """Parse only the first game from PGN text."""

    if not pgn_text or not pgn_text.strip():
        return None

    pgn_file = io.StringIO(pgn_text)
    game = chess.pgn.read_game(pgn_file)

    return _parse_game(game)


def parse_pgn_games(pgn_text):
    """Parse every game contained in a PGN file or text."""

    if not pgn_text or not pgn_text.strip():
        return []

    pgn_file = io.StringIO(pgn_text)
    games = []

    while True:
        game = chess.pgn.read_game(pgn_file)

        if game is None:
            break

        parsed_game = _parse_game(game)

        if parsed_game:
            games.append(parsed_game)

    return games

