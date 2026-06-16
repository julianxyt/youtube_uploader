"""
YouTube uploader with metadata template.
Usage: python upload.py my_video.mp4

First run: opens browser for Google OAuth. Token is cached in token.json.
Edit TEMPLATE below to set your static channel defaults.
You'll be prompted for per-video fields each run.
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
from googleapiclient.http import MediaFileUpload

# ─── STATIC TEMPLATE ───────────────────────────────────────────────────────────
# Edit these once to match your channel defaults. They apply to every upload.
# To create a template from an existing video:
#   1. Run: python fetch_metadata.py <video_id> -o my_template.json
#   2. Edit the JSON file with your desired defaults
#   3. Run upload with: python upload.py --template my_template.json video.mp4

DEFAULT_TEMPLATE = {
    # Description boilerplate — use {per_video_description} as a placeholder
    # for whatever you type in at runtime.
    "description_template": """{per_video_description}

────────────────────────────────

📌 Subscribe for more:  https://www.youtube.com/@yourchannel
🐦 Twitter/X:           https://twitter.com/yourhandle
💬 Discord:             https://discord.gg/yourserver

────────────────────────────────
#analysis #finance #markets
""",

    # Tags that appear on every video. Per-video tags are added on top.
    "default_tags": [
        "analysis",
        "markets",
        "finance",
    ],

    # YouTube category ID. 22 = People & Blogs, 25 = News & Politics,
    # 28 = Science & Technology, 27 = Education.
    # Full list: https://developers.google.com/youtube/v3/docs/videoCategories
    "category_id": "25",

    # "public" | "unlisted" | "private"
    "privacy_status": "private",

    # Language of the video (BCP-47 code)
    "default_language": "en",
}

TEMPLATE = DEFAULT_TEMPLATE

# ─── OAUTH SCOPES ──────────────────────────────────────────────────────────────

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS_FILE = "client_secrets.json"
TOKEN_FILE = "token.json"


# ─── AUTH ──────────────────────────────────────────────────────────────────────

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
                    f"ERROR: {CLIENT_SECRETS_FILE} not found.\n"
                    "Download it from Google Cloud Console:\n"
                    "  APIs & Services → Credentials → OAuth 2.0 Client IDs → Download JSON\n"
                    "Rename the downloaded file to client_secrets.json and place it here."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return creds


# ─── PROMPT FOR PER-VIDEO FIELDS ───────────────────────────────────────────────

def get_video_metadata():
    print("\n── Per-video metadata ──────────────────────────────────────────")
    print("(Press Enter to use the shown default where applicable)\n")

    title = ""
    while not title.strip():
        title = input("Title: ").strip()
        if not title:
            print("  Title is required.")

    per_video_description = input(
        "Opening description (shown before the boilerplate, or leave blank): "
    ).strip()

    extra_tags_raw = input(
        "Extra tags (comma-separated, or leave blank): "
    ).strip()
    extra_tags = [t.strip() for t in extra_tags_raw.split(",") if t.strip()]

    print(f"\n  Privacy default: {TEMPLATE['privacy_status']}")
    privacy_input = input("  Override privacy [public/unlisted/private] (Enter to keep default): ").strip().lower()
    privacy = privacy_input if privacy_input in ("public", "unlisted", "private") else TEMPLATE["privacy_status"]

    return {
        "title": title,
        "per_video_description": per_video_description,
        "extra_tags": extra_tags,
        "privacy_status": privacy,
    }


# ─── BUILD FINAL METADATA ──────────────────────────────────────────────────────

def build_metadata(video_meta: dict) -> dict:
    description = TEMPLATE["description_template"].format(
        per_video_description=video_meta["per_video_description"]
    )

    tags = list(TEMPLATE["default_tags"]) + video_meta["extra_tags"]

    return {
        "snippet": {
            "title": video_meta["title"],
            "description": description,
            "tags": tags,
            "categoryId": TEMPLATE["category_id"],
            "defaultLanguage": TEMPLATE["default_language"],
        },
        "status": {
            "privacyStatus": video_meta["privacy_status"],
            "selfDeclaredMadeForKids": False,
        },
    }


# ─── UPLOAD ────────────────────────────────────────────────────────────────────

def upload_video(video_path: str, metadata: dict):
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    media = MediaFileUpload(
        video_path,
        chunksize=256 * 1024,  # 256 KB chunks
        resumable=True,
        mimetype="video/*",
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body=metadata,
        media_body=media,
    )

    print("\nUploading…")
    response = None
    chunk_count = 0
    try:
        while response is None:
            chunk_count += 1
            print(f"  Uploading chunk {chunk_count}...", flush=True)
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"  {pct}%", end="\r", flush=True)
    except Exception as e:
        print(f"\n✗ Upload failed: {e}")
        raise

    print(f"\n✓ Upload complete!")
    print(f"  Video ID : {response['id']}")
    print(f"  URL      : https://www.youtube.com/watch?v={response['id']}")
    print(f"  Privacy  : {response['status']['privacyStatus']}")
    return response


# ─── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Upload a video to YouTube.")
    parser.add_argument("video", help="Path to the local video file", nargs="?")
    parser.add_argument(
        "--template",
        help="Optional JSON template file with metadata defaults",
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
        print("✓ Next upload will prompt for new account login")
        return

    if not args.video:
        parser.print_help()
        sys.exit(1)

    # Load template if provided
    global TEMPLATE
    if args.template:
        if not os.path.isfile(args.template):
            sys.exit(f"ERROR: Template file not found: {args.template}")
        try:
            with open(args.template, "r") as f:
                TEMPLATE = json.load(f)
            print(f"✓ Loaded template: {args.template}")
        except json.JSONDecodeError as e:
            sys.exit(f"ERROR: Invalid JSON in template file: {e}")

    if not os.path.isfile(args.video):
        sys.exit(f"ERROR: File not found: {args.video}")

    video_meta = get_video_metadata()
    metadata = build_metadata(video_meta)

    print("\n── Preview ─────────────────────────────────────────────────────")
    print(f"  Title   : {metadata['snippet']['title']}")
    print(f"  Privacy : {metadata['status']['privacyStatus']}")
    print(f"  Tags    : {', '.join(metadata['snippet']['tags'])}")
    print(f"  File    : {args.video}")

    confirm = input("\nUpload now? [y/N] ").strip().lower()
    if confirm != "y":
        print("Aborted.")
        sys.exit(0)

    try:
        upload_video(args.video, metadata)
    except HttpError as e:
        sys.exit(f"YouTube API error: {e}")


if __name__ == "__main__":
    main()
