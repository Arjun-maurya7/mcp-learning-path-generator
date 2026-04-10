"""
Google Drive MCP tool definitions.

These tools are exposed to the LangGraph agent via the MCP protocol.
"""

import json
from mcp_server.services.drive_service import DriveService
from mcp_server.config import settings

# Initialize the service using OAuth (same client_secrets as YouTube)
_drive_service = DriveService(
    client_secrets_path=settings.abs_client_secrets_path,
    token_path=settings.abs_drive_token_path,
)


async def create_drive_document(title: str, content: str) -> str:
    """
    Create a new Google Docs document with the given content.

    The document is created in your personal Google Drive with public
    read access so anyone with the link can view it.

    Args:
        title: Title of the Google Doc (e.g., "Python Learning Path - 5 Days")
        content: The full text content to write into the document.
                 Supports markdown-like formatting:
                 - Lines starting with '# ' become Heading 1
                 - Lines starting with '## ' become Heading 2
                 - Lines starting with 'Day ' become Heading 3
                 - Other lines become normal text

    Returns:
        JSON string with document_id, title, and url (shareable link)
        of the created document
    """
    result = await _drive_service.create_document(title=title, content=content)
    return json.dumps(result, indent=2)
