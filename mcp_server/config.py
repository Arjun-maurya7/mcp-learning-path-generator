"""
Centralized configuration loaded from environment variables / .env file.
"""

import os
from pydantic_settings import BaseSettings
from pydantic import Field

# Resolve the project root (the directory this config sits in's parent)
# mcp_server/config.py → project root is one level up
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _abs(relative_path: str) -> str:
    """Convert a relative path to absolute, anchored at the project root."""
    if os.path.isabs(relative_path):
        return relative_path
    return os.path.join(_PROJECT_ROOT, relative_path)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # --- Groq ---
    GROQ_API_KEY: str = Field(
        ..., description="Groq API key for Llama model"
    )

    # --- YouTube (OAuth 2.0) ---
    YOUTUBE_CLIENT_SECRETS_PATH: str = Field(
        default="client_secrets.json",
        description="Path to OAuth 2.0 client secrets JSON for YouTube",
    )
    YOUTUBE_TOKEN_PATH: str = Field(
        default="youtube_token.json",
        description="Path to cached OAuth token for YouTube",
    )

    # --- Google Drive (OAuth 2.0 — same client secrets as YouTube) ---
    DRIVE_TOKEN_PATH: str = Field(
        default="drive_token.json",
        description="Path to cached OAuth token for Google Drive",
    )

    # --- Notion ---
    NOTION_API_KEY: str = Field(
        default="", description="Notion internal integration secret"
    )
    NOTION_PARENT_PAGE_ID: str = Field(
        default="", description="Notion parent page ID to create sub-pages under"
    )

    # --- Server ---
    MCP_SERVER_HOST: str = Field(default="0.0.0.0", description="MCP server host")
    MCP_SERVER_PORT: int = Field(default=8000, description="MCP server port")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def abs_client_secrets_path(self) -> str:
        return _abs(self.YOUTUBE_CLIENT_SECRETS_PATH)

    @property
    def abs_youtube_token_path(self) -> str:
        return _abs(self.YOUTUBE_TOKEN_PATH)

    @property
    def abs_drive_token_path(self) -> str:
        return _abs(self.DRIVE_TOKEN_PATH)


# Singleton instance
settings = Settings()
