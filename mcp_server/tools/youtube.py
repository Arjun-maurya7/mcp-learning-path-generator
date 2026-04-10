"""
YouTube MCP tool definitions.

These tools are exposed to the LangGraph agent via the MCP protocol.
"""

import json
from mcp_server.services.youtube_service import YouTubeService
from mcp_server.config import settings

# Initialize the service (singleton per server process)
_youtube_service = YouTubeService(
    client_secrets_path=settings.abs_client_secrets_path,
    token_path=settings.abs_youtube_token_path,
)


async def search_youtube_videos(query: str, max_results: int = 10) -> str:
    """
    Search YouTube for videos matching a keyword or topic.

    Args:
        query: The search query string (e.g., "python basics tutorial")
        max_results: Maximum number of results to return (1-50, default 10)

    Returns:
        JSON string with a list of videos, each containing:
        video_id, title, description, channel_title, and url
    """
    results = await _youtube_service.search_videos(query, max_results)
    return json.dumps(results, indent=2)


async def create_youtube_playlist(title: str, description: str = "") -> str:
    """
    Create a new public YouTube playlist.

    Args:
        title: Title for the new playlist (e.g., "Learn Python in 5 Days")
        description: Optional description for the playlist

    Returns:
        JSON string with playlist_id, title, and url of the created playlist
    """
    result = await _youtube_service.create_playlist(
        title=title, description=description, privacy_status="public"
    )
    return json.dumps(result, indent=2)


async def add_video_to_youtube_playlist(playlist_id: str, video_id: str) -> str:
    """
    Add a YouTube video to an existing playlist.

    Args:
        playlist_id: The ID of the target playlist
        video_id: The ID of the YouTube video to add

    Returns:
        JSON string confirming the video was added, with playlist_item_id,
        video_id, and playlist_id
    """
    result = await _youtube_service.add_video_to_playlist(playlist_id, video_id)
    return json.dumps(result, indent=2)
