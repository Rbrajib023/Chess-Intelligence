

import requests
from urllib.parse import quote


BASE_URL = "https://api.chess.com/pub/player"

HEADERS = {
    "User-Agent": "ChessIntelligenceAgent/0.2"
}


def get_archives(username):
    """Get all monthly archive URLs for a Chess.com player."""

    username = quote(username.strip())

    url = f"{BASE_URL}/{username}/games/archives"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=20
    )

    response.raise_for_status()

    return response.json().get("archives", [])


def get_games_from_archive(archive_url):
    """Download all games from one monthly archive."""

    response = requests.get(
        archive_url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    return response.json().get("games", [])


def fetch_latest_games(username):
    """Download games from the latest available month."""

    archives = get_archives(username)

    if not archives:
        return []

    return get_games_from_archive(archives[-1])


def fetch_all_games(username):
    """Download games from all available monthly archives."""

    archives = get_archives(username)

    all_games = []

    for archive_url in reversed(archives):
        games = get_games_from_archive(archive_url)
        all_games.extend(games)

    return sorted(
        all_games,
        key=lambda game: game.get("end_time", 0),
        reverse=True
    )


def fetch_recent_games(username, limit=50):
    """
    Fetch the most recent N games.

    Archives are searched newest first.
    Stops downloading once enough games are collected.
    """

    if limit < 1:
        raise ValueError("Limit must be at least 1.")

    archives = get_archives(username)

    if not archives:
        return []

    recent_games = []
    seen_urls = set()

    for archive_url in reversed(archives):

        games = get_games_from_archive(archive_url)

        for game in games:

            game_url = game.get("url")

            if not game_url or game_url in seen_urls:
                continue

            seen_urls.add(game_url)
            recent_games.append(game)

        # Stop once enough games have been collected
        if len(recent_games) >= limit:
            break

    recent_games.sort(
        key=lambda game: game.get("end_time", 0),
        reverse=True
    )

    return recent_games[:limit]


def fetch_game_by_url(username, game_url):
    """
    Find a specific Chess.com game using its URL.

    Searches monthly archives until the game is found.
    """

    archives = get_archives(username)

    for archive_url in reversed(archives):

        games = get_games_from_archive(archive_url)

        for game in games:

            if game.get("url") == game_url:
                return game

    return None
