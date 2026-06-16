"""
Fetch metadata from an uploaded YouTube video and save as a template.
Usage: python fetch_metadata.py <video_id>
"""

import argparse
import json
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]
CLIENT_SECRETS_FILE = "client_secrets.json"
TOKEN_FILE = "token.json"


def get_credentials():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS_FILE):
                sys.exit(
                    f"ERROR: {CLIENT_SECRETS_FILE} not found."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return creds


def fetch_video_metadata(video_id: str) -> dict:
    """Fetch full metadata for a video by ID."""
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    request = youtube.videos().list(
        part="snippet,status",
        id=video_id,
    )

    response = request.execute()

    if not response.get("items"):
        sys.exit(f"ERROR: Video not found: {video_id}")

    video = response["items"][0]

    return {
        "title": video["snippet"]["title"],
        "description": video["snippet"]["description"],
        "tags": video["snippet"].get("tags", []),
        "categoryId": video["snippet"]["categoryId"],
        "defaultLanguage": video["snippet"].get("defaultLanguage", "en"),
        "privacyStatus": video["status"]["privacyStatus"],
    }


def main():
    parser = argparse.ArgumentParser(description="Fetch YouTube video metadata as JSON template.")
    parser.add_argument("video_id", help="YouTube video ID", nargs="?")
    parser.add_argument(
        "-o",
        "--output",
        help="Save to file (default: print to stdout)",
        default=None,
    )
    parser.add_argument(
        "--reauth",
        help="Clear cached credentials and force re-authentication with a different account",
        action="store_true",
    )
    args = parser.parse_args()

    # Handle re-authentication
    if args.reauth:
        if os.path.exists(TOKEN_FILE):
            os.remove(TOKEN_FILE)
            print(f"✓ Cleared cached credentials from {TOKEN_FILE}")
        print("✓ Next command will prompt for new account login")
        return

    if not args.video_id:
        parser.print_help()
        sys.exit(1)

    try:
        metadata = fetch_video_metadata(args.video_id)
        output = json.dumps(metadata, indent=2)

        if args.output:
            with open(args.output, "w") as f:
                f.write(output)
            print(f"✓ Metadata saved to: {args.output}")
        else:
            print(output)

    except HttpError as e:
        sys.exit(f"YouTube API error: {e}")


if __name__ == "__main__":
    main()
