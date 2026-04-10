from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from prompt import user_goal_prompt
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq
from typing import Optional, Any, Callable
import asyncio
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

cfg = RunnableConfig(recursion_limit=100)

# MCP Server URL (local FastAPI server)
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp/")


def initialize_model() -> ChatGroq:
    """Initialize the Groq model using the API key from environment."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables. Check your .env file.")
    return ChatGroq(
        model_name="llama-3.3-70b-versatile",
        groq_api_key=api_key
    )


async def setup_agent_with_tools(
    progress_callback: Optional[Callable[[str], None]] = None
) -> Any:
    """
    Set up the agent with MCP tools from the local FastAPI server.
    
    All tools (YouTube, Drive, Notion) are served from a single MCP endpoint.
    """
    try:
        if progress_callback:
            progress_callback("Connecting to MCP tool server...")
        
        # Single MCP server configuration — all tools in one place
        tools_config = {
            "learning_path_tools": {
                "url": MCP_SERVER_URL,
                "transport": "streamable_http",
            }
        }

        if progress_callback:
            progress_callback("Initializing MCP client...")
        
        # Initialize MCP client and discover tools
        mcp_client = MultiServerMCPClient(tools_config)
        
        if progress_callback:
            progress_callback("Discovering available tools...")
        
        tools = await mcp_client.get_tools()
        
        if progress_callback:
            tool_names = [t.name for t in tools]
            progress_callback(f"Found {len(tools)} tools: {', '.join(tool_names)}")
        
        if progress_callback:
            progress_callback("Creating AI agent...")
        
        # Create agent with Gemini model
        mcp_orch_model = initialize_model()
        agent = create_react_agent(mcp_orch_model, tools)
        
        if progress_callback:
            progress_callback("Setup complete! Starting to generate learning path...")
        
        return agent
    except Exception as e:
        print(f"Error in setup_agent_with_tools: {str(e)}")
        raise


def run_agent_sync(
    user_goal: str = "",
    secondary_tool: str = "Drive",
    progress_callback: Optional[Callable[[str], None]] = None
) -> dict:
    """
    Synchronous wrapper for running the agent.
    
    Args:
        user_goal: The learning goal entered by the user
        secondary_tool: Which tool to use for document storage ("Drive" or "Notion")
        progress_callback: Optional callback for progress updates
    """
    async def _run():
        try:
            agent = await setup_agent_with_tools(
                progress_callback=progress_callback
            )
            
            # Build the prompt with user goal and tool preference
            tool_instruction = (
                f"\nIMPORTANT: Use Google Drive to create the learning path document."
                if secondary_tool == "Drive"
                else f"\nIMPORTANT: Use Notion to create the learning path page."
            )
            
            learning_path_prompt = (
                "User Goal: " + user_goal + tool_instruction + "\n" + user_goal_prompt
            )
            
            if progress_callback:
                progress_callback("Generating your learning path...")
            
            # Run the agent
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=learning_path_prompt)]},
                config=cfg
            )
            
            if progress_callback:
                progress_callback("Learning path generation complete!")
            
            return result
        except Exception as e:
            print(f"Error in _run: {str(e)}")
            raise

    # Run in new event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_run())
    finally:
        loop.close()
