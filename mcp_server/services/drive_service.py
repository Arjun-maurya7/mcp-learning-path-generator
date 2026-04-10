"""
Google Drive API v3 + Docs API service client (OAuth 2.0 authentication).

Handles document creation, content writing, and permission management.
Uses the same OAuth credentials as YouTube for a unified auth experience.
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

# Scopes needed for Drive file creation and Docs content editing
SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/documents",
]


class DriveService:
    """Client for Google Drive API v3 + Google Docs API operations."""

    def __init__(self, client_secrets_path: str, token_path: str = "drive_token.json"):
        self._client_secrets_path = client_secrets_path
        self._token_path = token_path
        self._drive_service = None
        self._docs_service = None
        self._credentials = None

    def _get_credentials(self):
        """Load or obtain OAuth 2.0 credentials."""
        if self._credentials and self._credentials.valid:
            return self._credentials

        creds = None

        # Load cached token if it exists
        if os.path.exists(self._token_path):
            try:
                creds = Credentials.from_authorized_user_file(self._token_path, SCOPES)
            except Exception as e:
                logger.warning(f"Failed to load cached Drive token: {e}")
                creds = None

        # Refresh or run OAuth flow
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired Drive OAuth token...")
                creds.refresh(Request())
            else:
                raise RuntimeError(
                    "Google Drive OAuth token is missing or expired.\n"
                    f"  Expected token at: {self._token_path}\n"
                    "  Please run this command ONCE to authorize:\n"
                    "    python setup_oauth.py\n"
                    "  Then restart the MCP server."
                )

            # Save refreshed token for future runs
            with open(self._token_path, "w") as token_file:
                token_file.write(creds.to_json())
            logger.info(f"Drive OAuth token refreshed and saved to {self._token_path}")

        self._credentials = creds
        return self._credentials

    def _get_drive_service(self):
        """Build and cache the Drive API service."""
        if self._drive_service is None:
            creds = self._get_credentials()
            self._drive_service = build("drive", "v3", credentials=creds)
        return self._drive_service

    def _get_docs_service(self):
        """Build and cache the Docs API service."""
        if self._docs_service is None:
            creds = self._get_credentials()
            self._docs_service = build("docs", "v1", credentials=creds)
        return self._docs_service

    async def create_document(self, title: str, content: str) -> dict:
        """
        Create a Google Doc with the given title and content.

        Steps:
        1. Create an empty Google Doc via Drive API
        2. Insert content via Docs API (batchUpdate)
        3. Make it publicly readable
        4. Return document metadata

        Returns dict with keys: document_id, title, url
        """
        logger.info(f"Creating Google Doc: '{title}'")

        try:
            drive = self._get_drive_service()
            docs = self._get_docs_service()

            # Step 1: Create empty Google Doc
            file_metadata = {
                "name": title,
                "mimeType": "application/vnd.google-apps.document",
            }
            file = drive.files().create(body=file_metadata, fields="id").execute()
            document_id = file.get("id")
            logger.info(f"Created empty doc with ID: {document_id}")

            # Step 2: Insert content using Docs API batchUpdate
            if content:
                requests = self._build_docs_requests(content)
                if requests:
                    docs.documents().batchUpdate(
                        documentId=document_id, body={"requests": requests}
                    ).execute()
                    logger.info("Content written to document")

            # Step 3: Make document publicly readable
            self._make_public(document_id)

            result = {
                "document_id": document_id,
                "title": title,
                "url": f"https://docs.google.com/document/d/{document_id}/edit",
            }

            logger.info(f"Document created: {result['url']}")
            return result

        except HttpError as e:
            logger.error(f"Drive document creation failed: {e}")
            raise RuntimeError(
                f"Failed to create Google Doc: {e.reason}"
            ) from e

    def _build_docs_requests(self, content: str) -> list:
        """
        Convert plain text content into Google Docs API batchUpdate requests.

        Processes the content line by line:
        - Lines starting with '# ' become HEADING_1
        - Lines starting with '## ' become HEADING_2
        - Lines starting with 'Day ' become HEADING_3
        - All other lines are NORMAL_TEXT
        """
        lines = content.split("\n")
        requests = []
        # Docs API inserts text at an index; we start at index 1 (beginning of doc)
        current_index = 1

        for line in lines:
            text_to_insert = line + "\n"
            insert_length = len(text_to_insert)

            # Insert the text
            requests.append(
                {
                    "insertText": {
                        "location": {"index": current_index},
                        "text": text_to_insert,
                    }
                }
            )

            # Determine style
            style = "NORMAL_TEXT"
            if line.startswith("# "):
                style = "HEADING_1"
            elif line.startswith("## "):
                style = "HEADING_2"
            elif line.lower().startswith("day "):
                style = "HEADING_3"

            # Apply paragraph style
            if style != "NORMAL_TEXT":
                requests.append(
                    {
                        "updateParagraphStyle": {
                            "range": {
                                "startIndex": current_index,
                                "endIndex": current_index + insert_length,
                            },
                            "paragraphStyle": {"namedStyleType": style},
                            "fields": "namedStyleType",
                        }
                    }
                )

            current_index += insert_length

        return requests

    def _make_public(self, file_id: str):
        """Make a file publicly readable via a link."""
        try:
            drive = self._get_drive_service()
            drive.permissions().create(
                fileId=file_id,
                body={"type": "anyone", "role": "reader"},
                fields="id",
            ).execute()
            logger.info(f"Document {file_id} set to public read access")
        except HttpError as e:
            # Non-fatal — document is still created, just not public
            logger.warning(f"Could not set public permissions: {e}")
