"""
Notion MCP tool definitions.

These tools are exposed to the LangGraph agent via the MCP protocol.
"""

import json
from mcp_server.services.notion_service import NotionService
from mcp_server.config import settings

# Initialize the service (singleton per server process)
_notion_service = NotionService(
    api_key=settings.NOTION_API_KEY,
    parent_page_id=settings.NOTION_PARENT_PAGE_ID,
)


async def create_notion_page(title: str, content: str) -> str:
    """
    Create a new Notion page with the given content.

    The page is created under a pre-configured parent page in your
    Notion workspace.

    Args:
        title: Title of the Notion page (e.g., "Python Learning Path - 5 Days")
        content: The full text content for the page.
                 Supports markdown-like formatting:
                 - Lines starting with '# ' become Heading 1
                 - Lines starting with '## ' become Heading 2
                 - Lines starting with '### ' or 'Day X:' become Heading 3
                 - URLs are automatically converted to clickable links
                 - Other lines become paragraphs

    Returns:
        JSON string with page_id, title, and url of the created Notion page
    """
    result = await _notion_service.create_page(title=title, content=content)
    return json.dumps(result, indent=2)
