"""
One-time OAuth setup script.
Run this BEFORE starting the MCP server to authorize YouTube and Drive APIs.
A browser window will open for each service — sign in and authorize.
Tokens are then cached so this only needs to run once.
"""
import os
import json
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()


def setup_youtube():
    """Authorize YouTube API via OAuth 2.0."""
    print("\n" + "=" * 50)
    print("  Step 1: YouTube OAuth Setup")
    print("=" * 50)

    client_secrets = os.getenv("YOUTUBE_CLIENT_SECRETS_PATH", "client_secrets.json")
    token_path = os.getenv("YOUTUBE_TOKEN_PATH", "youtube_token.json")

    if not os.path.exists(client_secrets):
        print(f"[ERROR] Client secrets not found: {client_secrets}")
        return False

    if os.path.exists(token_path):
        print(f"[SKIP] YouTube token already exists: {token_path}")
        print("  Delete this file to re-authorize.")
        return True

    print("A browser window will open. Sign in with your Google account")
    print("and authorize the YouTube access.\n")

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        SCOPES = ["https://www.googleapis.com/auth/youtube"]
        flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
        creds = flow.run_local_server(port=0)

        with open(token_path, "w") as f:
            f.write(creds.to_json())

        print(f"\n[OK] YouTube authorized! Token saved to {token_path}")
        return True
    except Exception as e:
        print(f"[ERROR] YouTube auth failed: {e}")
        return False


def setup_drive():
    """Authorize Google Drive API via OAuth 2.0."""
    print("\n" + "=" * 50)
    print("  Step 2: Google Drive OAuth Setup")
    print("=" * 50)

    client_secrets = os.getenv("YOUTUBE_CLIENT_SECRETS_PATH", "client_secrets.json")
    token_path = os.getenv("DRIVE_TOKEN_PATH", "drive_token.json")

    if not os.path.exists(client_secrets):
        print(f"[ERROR] Client secrets not found: {client_secrets}")
        return False

    if os.path.exists(token_path):
        print(f"[SKIP] Drive token already exists: {token_path}")
        print("  Delete this file to re-authorize.")
        return True

    print("A browser window will open. Sign in with your Google account")
    print("and authorize the Google Drive access.\n")

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        SCOPES = [
            "https://www.googleapis.com/auth/drive.file",
            "https://www.googleapis.com/auth/documents",
        ]
        flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
        creds = flow.run_local_server(port=0)

        with open(token_path, "w") as f:
            f.write(creds.to_json())

        print(f"\n[OK] Drive authorized! Token saved to {token_path}")
        return True
    except Exception as e:
        print(f"[ERROR] Drive auth failed: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("  OAuth Setup - Learning Path Generator")
    print("  This only needs to run ONCE.")
    print("=" * 50)

    yt_ok = setup_youtube()
    drive_ok = setup_drive()

    print("\n" + "=" * 50)
    print("  Results:")
    print(f"  YouTube:      {'READY' if yt_ok else 'FAILED'}")
    print(f"  Google Drive: {'READY' if drive_ok else 'FAILED'}")
    print("=" * 50)

    if yt_ok and drive_ok:
        print("\nAll set! Now start the servers:")
        print("  Terminal 1: python -m uvicorn mcp_server.main:app --port 8000")
        print("  Terminal 2: streamlit run app.py")
    else:
        print("\nSome services failed. Check the errors above.")
