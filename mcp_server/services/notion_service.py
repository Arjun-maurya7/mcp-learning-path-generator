"""
Notion API service client.

Handles page creation and content writing using the official Notion API.
"""

import logging
import re
from typing import Optional

from notion_client import Client as NotionClient
from notion_client.errors import APIResponseError

logger = logging.getLogger(__name__)


class NotionService:
    """Client for Notion API operations."""

    def __init__(self, api_key: str, parent_page_id: str):
        self._api_key = api_key
        self._parent_page_id = parent_page_id
        self._client = None

    def _get_client(self) -> NotionClient:
        """Build and cache the Notion client."""
        if self._client is None:
            if not self._api_key:
                raise ValueError(
                    "Notion API key not configured. "
                    "Set NOTION_API_KEY in your .env file."
                )
            self._client = NotionClient(auth=self._api_key)
        return self._client

    async def create_page(self, title: str, content: str) -> dict:
        """
        Create a Notion page under the configured parent page.

        Steps:
        1. Create the page with a title
        2. Append content blocks (headings, paragraphs, links)
        3. Return page metadata

        Returns dict with keys: page_id, title, url
        """
        logger.info(f"Creating Notion page: '{title}'")

        try:
            notion = self._get_client()

            if not self._parent_page_id:
                raise ValueError(
                    "Notion parent page ID not configured. "
                    "Set NOTION_PARENT_PAGE_ID in your .env file."
                )

            # Step 1: Create the page
            new_page = notion.pages.create(
                parent={"page_id": self._parent_page_id},
                properties={
                    "title": {
                        "title": [{"text": {"content": title}}]
                    }
                },
            )

            page_id = new_page["id"]
            page_url = new_page.get("url", f"https://www.notion.so/{page_id.replace('-', '')}")
            logger.info(f"Created Notion page with ID: {page_id}")

            # Step 2: Append content blocks
            if content:
                blocks = self._parse_content_to_blocks(content)
                # Notion API allows max 100 blocks per request
                for i in range(0, len(blocks), 100):
                    chunk = blocks[i : i + 100]
                    notion.blocks.children.append(
                        block_id=page_id, children=chunk
                    )
                logger.info(f"Appended {len(blocks)} blocks to page")

            result = {
                "page_id": page_id,
                "title": title,
                "url": page_url,
            }

            logger.info(f"Notion page created: {result['url']}")
            return result

        except APIResponseError as e:
            logger.error(f"Notion API error: {e}")
            raise RuntimeError(f"Failed to create Notion page: {e.message}") from e

    def _parse_content_to_blocks(self, content: str) -> list:
        """
        Convert plain text / markdown-like content into Notion block objects.

        Supported conversions:
        - '# Heading' → heading_1
        - '## Heading' → heading_2
        - '### Heading' or 'Day X:' → heading_3
        - Lines with URLs → paragraph with link annotations
        - Other lines → paragraph
        - Empty lines are skipped
        """
        blocks = []
        lines = content.split("\n")

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            if stripped.startswith("# "):
                blocks.append(self._heading_block("heading_1", stripped[2:]))
            elif stripped.startswith("## "):
                blocks.append(self._heading_block("heading_2", stripped[3:]))
            elif stripped.startswith("### "):
                blocks.append(self._heading_block("heading_3", stripped[4:]))
            elif re.match(r"^Day\s+\d+", stripped, re.IGNORECASE):
                blocks.append(self._heading_block("heading_3", stripped))
            else:
                blocks.append(self._paragraph_block(stripped))

        return blocks

    def _heading_block(self, level: str, text: str) -> dict:
        """Create a Notion heading block."""
        return {
            "object": "block",
            "type": level,
            level: {
                "rich_text": self._rich_text_with_links(text),
            },
        }

    def _paragraph_block(self, text: str) -> dict:
        """Create a Notion paragraph block with link detection."""
        return {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": self._rich_text_with_links(text),
            },
        }

    def _rich_text_with_links(self, text: str) -> list:
        """
        Parse text and convert URLs into Notion link annotations.
        Splits text around URLs so links are clickable.
        """
        url_pattern = re.compile(r'(https?://[^\s\)]+)')
        parts = url_pattern.split(text)
        rich_text = []

        for part in parts:
            if not part:
                continue
            if url_pattern.match(part):
                rich_text.append(
                    {
                        "type": "text",
                        "text": {"content": part, "link": {"url": part}},
                    }
                )
            else:
                rich_text.append(
                    {
                        "type": "text",
                        "text": {"content": part},
                    }
                )

        return rich_text if rich_text else [{"type": "text", "text": {"content": text}}]
