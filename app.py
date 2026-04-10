import streamlit as st
from utils import run_agent_sync
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

st.set_page_config(page_title="MCP Learning Path Generator", page_icon="🤖", layout="wide")

st.title("Model Context Protocol(MCP) - Learning Path Generator")

# Initialize session state for progress
if 'current_step' not in st.session_state:
    st.session_state.current_step = ""
if 'progress' not in st.session_state:
    st.session_state.progress = 0
if 'last_section' not in st.session_state:
    st.session_state.last_section = ""
if 'is_generating' not in st.session_state:
    st.session_state.is_generating = False

# Sidebar for configuration
st.sidebar.header("Configuration")

# Check if API keys are configured
groq_api_key = os.getenv("GROQ_API_KEY", "")
mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")

# Show configuration status
st.sidebar.subheader("Status")
if groq_api_key:
    st.sidebar.success("✅ Groq API Key configured")
else:
    st.sidebar.error("❌ Groq API Key not found in .env")

st.sidebar.info(f"🔗 MCP Server: {mcp_server_url}")

# Secondary tool selection
secondary_tool = st.sidebar.radio(
    "Select Document Tool:",
    ["Drive", "Notion"],
    help="Choose where to save the learning path document"
)

# Show tool-specific status
if secondary_tool == "Drive":
    client_secrets_path = os.getenv("YOUTUBE_CLIENT_SECRETS_PATH", "client_secrets.json")
    if os.path.exists(client_secrets_path):
        st.sidebar.success("✅ Google Drive OAuth configured")
    else:
        st.sidebar.warning(f"⚠️ Client secrets not found: {client_secrets_path}")
else:
    notion_key = os.getenv("NOTION_API_KEY", "")
    if notion_key:
        st.sidebar.success("✅ Notion API key configured")
    else:
        st.sidebar.warning("⚠️ NOTION_API_KEY not found in .env")

# Quick guide
with st.expander("📖 View Quick Guide"):
    st.info("""
    1. Configure your API keys in the `.env` file
    2. Start the MCP tool server: `uvicorn mcp_server.main:app --port 8000`
    3. Select your preferred document tool (Drive or Notion)
    4. Enter a clear learning goal, for example:
        - "I want to learn python basics in 3 days"
        - "I want to learn data science basics in 10 days"
    """)

# Main content area
st.header("Enter Your Goal")
user_goal = st.text_input("Enter your learning goal:",
                        help="Describe what you want to learn, and we'll generate a structured path using YouTube content and your selected tool.")

# Progress area
progress_container = st.container()
progress_bar = st.empty()

def update_progress(message: str):
    """Update progress in the Streamlit UI"""
    st.session_state.current_step = message
    
    # Determine section and update progress
    if "Connecting to MCP" in message:
        section = "Setup"
        st.session_state.progress = 0.1
    elif "Initializing MCP client" in message:
        section = "Setup"
        st.session_state.progress = 0.15
    elif "Discovering available tools" in message:
        section = "Discovery"
        st.session_state.progress = 0.2
    elif "Found" in message and "tools" in message:
        section = "Discovery"
        st.session_state.progress = 0.25
    elif "Creating AI agent" in message:
        section = "Setup"
        st.session_state.progress = 0.3
    elif "Setup complete" in message:
        section = "Setup"
        st.session_state.progress = 0.4
    elif "Generating your learning path" in message:
        section = "Generation"
        st.session_state.progress = 0.5
    elif "Learning path generation complete" in message:
        section = "Complete"
        st.session_state.progress = 1.0
        st.session_state.is_generating = False
    else:
        section = st.session_state.last_section or "Progress"
    
    st.session_state.last_section = section
    
    # Show progress bar
    progress_bar.progress(st.session_state.progress)
    
    # Update progress container with current status
    with progress_container:
        if section != st.session_state.last_section and section != "Complete":
            st.write(f"**{section}**")
        
        if message == "Learning path generation complete!":
            st.success("All steps completed! 🎉")
        else:
            prefix = "→"
            st.write(f"{prefix} {message}")

# Generate Learning Path button
if st.button("Generate Learning Path", type="primary", disabled=st.session_state.is_generating):
    if not groq_api_key:
        st.error("Groq API key not configured. Please add GROQ_API_KEY to your .env file.")
    elif not user_goal:
        st.warning("Please enter your learning goal.")
    else:
        try:
            # Set generating flag
            st.session_state.is_generating = True
            
            # Reset progress
            st.session_state.current_step = ""
            st.session_state.progress = 0
            st.session_state.last_section = ""
            
            # Clear previous results from UI
            progress_container.empty()
            
            result = run_agent_sync(
                user_goal=user_goal,
                secondary_tool=secondary_tool,
                progress_callback=update_progress
            )
            
            # Display results
            if result and "messages" in result:
                # Find the last AI response
                final_response = ""
                reasoning_steps = []
                
                # First pass: find final response and collect reasoning
                for msg in result["messages"]:
                    content = msg.content
                    if not content or not isinstance(content, str):
                        continue
                    
                    # Skip the initial prompt (it's too long/technical)
                    if "You are a day-wise learning path generator" in content:
                        continue
                        
                    if "Here is your" in content or "document link" in content:
                        final_response = content
                    else:
                        # Clean up text: remove anything that looks like tool call JSON or technical logs
                        if not content.strip().startswith("[{") and not content.strip().startswith("{"):
                            reasoning_steps.append(content)
                
                # Fallback to last message if search fails
                if not final_response:
                    final_response = result["messages"][-1].content
                
                # Display reasoning in an expander
                if reasoning_steps:
                    with st.expander("🤔 View Thinking Process"):
                        for step in reasoning_steps:
                            # Trim very long reasoning if it repeats the prompt
                            st.write(step)
                
                st.success("### 🎉 Success! Your Learning Path is Ready")
                st.markdown(final_response)
            else:
                st.error("No results were generated. Please try again.")
                st.session_state.is_generating = False
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
            st.error("Please check that the MCP server is running and your API keys are configured correctly.")
            st.session_state.is_generating = False
