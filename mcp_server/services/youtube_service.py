"""
YouTube Data API v3 service client.

Handles OAuth 2.0 authentication, video search, playlist creation,
and adding videos to playlists.
"""

import json
import logging
import os
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# YouTube API requires full OAuth scope for playlist management
SCOPES = ["https://www.googleapis.com/auth/youtube"]


class YouTubeService:
    """Client for YouTube Data API v3 operations."""

    def __init__(self, client_secrets_path: str, token_path: str):
        self._client_secrets_path = client_secrets_path
        self._token_path = token_path
        self._service = None

    def _get_service(self):
        """Build and cache the YouTube API service with OAuth credentials."""
        if self._service is not None:
            return self._service

        creds = None

        # Load cached token if it exists
        if os.path.exists(self._token_path):
            try:
                creds = Credentials.from_authorized_user_file(self._token_path, SCOPES)
            except Exception as e:
                logger.warning(f"Failed to load cached token: {e}")
                creds = None

        # Refresh or run OAuth flow
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired YouTube OAuth token...")
                creds.refresh(Request())
            else:
                raise RuntimeError(
                    "YouTube OAuth token is missing or expired.\n"
                    f"  Expected token at: {self._token_path}\n"
                    "  Please run this command ONCE to authorize:\n"
                    "    python setup_oauth.py\n"
                    "  Then restart the MCP server."
                )

            # Save refreshed token for future runs
            with open(self._token_path, "w") as token_file:
                token_file.write(creds.to_json())
            logger.info(f"YouTube OAuth token refreshed and saved to {self._token_path}")

        self._service = build("youtube", "v3", credentials=creds)
        return self._service

    async def search_videos(self, query: str, max_results: int = 10) -> list[dict]:
        """
        Search YouTube for videos matching a query.

        Returns a list of dicts with keys: video_id, title, description, channel_title, url
        """
        logger.info(f"Searching YouTube for: '{query}' (max {max_results} results)")

        try:
            youtube = self._get_service()
            request = youtube.search().list(
                q=query,
                part="snippet",
                type="video",
                maxResults=min(max_results, 50),
                relevanceLanguage="en",
            )
            response = request.execute()

            results = []
            for item in response.get("items", []):
                video_id = item["id"]["videoId"]
                snippet = item["snippet"]
                results.append(
                    {
                        "video_id": video_id,
                        "title": snippet.get("title", ""),
                        "description": snippet.get("description", ""),
                        "channel_title": snippet.get("channelTitle", ""),
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                    }
                )

            logger.info(f"Found {len(results)} videos for query: '{query}'")
            return results

        except HttpError as e:
            logger.error(f"YouTube search failed: {e}")
            raise RuntimeError(f"YouTube search failed: {e.reason}") from e

    async def create_playlist(
        self,
        title: str,
        description: str = "",
        privacy_status: str = "public",
    ) -> dict:
        """
        Create a new YouTube playlist.

        Returns dict with keys: playlist_id, title, url
        """
        logger.info(f"Creating YouTube playlist: '{title}'")

        try:
            youtube = self._get_service()
            request = youtube.playlists().insert(
                part="snippet,status",
                body={
                    "snippet": {
                        "title": title,
                        "description": description,
                    },
                    "status": {"privacyStatus": privacy_status},
                },
            )
            response = request.execute()
            playlist_id = response["id"]

            result = {
                "playlist_id": playlist_id,
                "title": response["snippet"]["title"],
                "url": f"https://www.youtube.com/playlist?list={playlist_id}",
            }

            logger.info(f"Created playlist: {result['url']}")
            return result

        except HttpError as e:
            logger.error(f"Playlist creation failed: {e}")
            raise RuntimeError(f"Failed to create YouTube playlist: {e.reason}") from e

    async def add_video_to_playlist(self, playlist_id: str, video_id: str) -> dict:
        """
        Add a video to an existing YouTube playlist.

        Returns dict with keys: playlist_item_id, video_id, playlist_id
        """
        logger.info(f"Adding video {video_id} to playlist {playlist_id}")

        try:
            youtube = self._get_service()
            request = youtube.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {
                            "kind": "youtube#video",
                            "videoId": video_id,
                        },
                    }
                },
            )
            response = request.execute()

            result = {
                "playlist_item_id": response["id"],
                "video_id": video_id,
                "playlist_id": playlist_id,
            }

            logger.info(f"Added video {video_id} to playlist {playlist_id}")
            return result

        except HttpError as e:
            logger.error(f"Failed to add video to playlist: {e}")
            raise RuntimeError(
                f"Failed to add video {video_id} to playlist: {e.reason}"
            ) from e
