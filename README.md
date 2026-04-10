# 🎓 MCP Learning Path Generator

An AI-powered learning path generator that creates structured, day-wise study plans with curated YouTube playlists and Google Drive documents — all orchestrated through the **Model Context Protocol (MCP)**.

Built with **LangGraph + Groq (Llama 3.3)** for intelligent planning, and a self-hosted **FastAPI MCP server** for seamless tool integration.

## ✨ What It Does

Enter a learning goal like *"I want to learn data science basics in 10 days"*, and the agent will:

1. **Plan** a day-by-day learning structure tailored to your goal
2. **Search YouTube** for the best video for each day's topic
3. **Create a Google Doc** with the full structured learning path and clickable links
4. **Create a YouTube Playlist** and add all selected videos to it
5. **Return the links** — your personalized doc and playlist, ready to go

## 🏗️ Architecture

```
Streamlit UI (app.py)
    └── LangGraph ReAct Agent (utils.py)  ←  Groq / Llama 3.3
            └── MCP Client (langchain-mcp-adapters)
                    └── FastAPI + FastMCP Server (localhost:8000/mcp)
                            ├── YouTube Data API v3
                            ├── Google Drive API v3 + Docs API
                            └── Notion API (optional)
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Groq API Key** — Free at [console.groq.com](https://console.groq.com/)
- **Google Cloud Project** with these APIs enabled:
  - [YouTube Data API v3](https://console.cloud.google.com/apis/api/youtube.googleapis.com)
  - [Google Drive API](https://console.cloud.google.com/apis/api/drive.googleapis.com)
  - [Google Docs API](https://console.cloud.google.com/apis/api/docs.googleapis.com)
- **OAuth 2.0 Client ID** (Desktop app type) — download as `client_secrets.json`

### 1. Clone & Install

```bash
git clone https://github.com/yourusername/mcp-learning-path-generator.git
cd mcp-learning-path-generator
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
GROQ_API_KEY=gsk_your_groq_api_key_here
MCP_SERVER_URL=http://localhost:8000/mcp/
YOUTUBE_CLIENT_SECRETS_PATH=./client_secrets.json
YOUTUBE_TOKEN_PATH=./youtube_token.json
DRIVE_TOKEN_PATH=./drive_token.json
```

### 3. Setup OAuth (One Time)

Place your `client_secrets.json` in the project root, then run:

```bash
python setup_oauth.py
```

A browser window will open twice — once for YouTube and once for Google Drive. Authorize both. This only needs to be done **once**; the tokens are saved locally.

### 4. Run

Open **two terminals** in the project directory:

**Terminal 1 — MCP Tool Server:**
```bash
uvicorn mcp_server.main:app --port 8000
```

**Terminal 2 — Streamlit UI:**
```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) and start generating!

## 📁 Project Structure

```
├── app.py                      # Streamlit UI with progress tracking
├── utils.py                    # LangGraph agent + MCP client setup
├── prompt.py                   # Agent system prompt & instructions
├── setup_oauth.py              # One-time Google OAuth setup script
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── .gitignore
│
└── mcp_server/
    ├── __init__.py
    ├── main.py                 # FastAPI + FastMCP entry point
    ├── config.py               # Pydantic settings (env vars)
    ├── tools/
    │   ├── youtube.py          # MCP tools: search, playlist, add video
    │   ├── drive.py            # MCP tool: create Google Doc
    │   └── notion.py           # MCP tool: create Notion page
    └── services/
        ├── youtube_service.py  # YouTube Data API v3 client
        ├── drive_service.py    # Google Drive + Docs API client
        └── notion_service.py   # Notion API client
```

## 🔧 Configuration

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | ✅ | API key from [Groq Console](https://console.groq.com/) |
| `MCP_SERVER_URL` | ✅ | MCP server endpoint (default: `http://localhost:8000/mcp/`) |
| `YOUTUBE_CLIENT_SECRETS_PATH` | ✅ | Path to OAuth client secrets JSON |
| `YOUTUBE_TOKEN_PATH` | ✅ | Path where YouTube token is saved |
| `DRIVE_TOKEN_PATH` | ✅ | Path where Drive token is saved |
| `NOTION_API_KEY` | ❌ | Notion integration secret (optional) |
| `NOTION_PARENT_PAGE_ID` | ❌ | Notion parent page ID (optional) |

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **LLM** | Groq — Llama 3.3 70B Versatile |
| **Agent Framework** | LangGraph (ReAct Agent) |
| **Tool Protocol** | Model Context Protocol (MCP) via FastMCP |
| **Backend** | FastAPI + Uvicorn |
| **Frontend** | Streamlit |
| **APIs** | YouTube Data v3, Google Drive, Google Docs, Notion |

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| `GROQ_API_KEY not found` | Add your key to the `.env` file |
| `ModuleNotFoundError: mcp_server` | Run `uvicorn` from the project root directory |
| YouTube `Unauthorized` | Run `python setup_oauth.py` to re-authorize |
| `Playlist not found` | Delete `youtube_token.json` and re-run `setup_oauth.py` |
| Drive document fails | Ensure Google Drive API & Docs API are enabled in Cloud Console |
| Notion page not created | Set `NOTION_API_KEY` and share the parent page with the integration |
| `ConnectionResetError` in uvicorn | Harmless Windows asyncio noise — safe to ignore |

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
