# YouTube Uploader with Templates

A Python toolkit for uploading videos to YouTube with reusable metadata templates and account switching.

## Features

- **Resumable uploads** with chunk-based progress tracking
- **Metadata templates** to avoid re-entering the same info
- **Multi-account support** with easy credential switching
- **Template extraction** from existing videos for quick duplication
- **OAuth2 authentication** with cached credentials

## Setup

### 1. Install Dependencies

```bash
pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### 2. Get OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the YouTube Data API v3
4. Create an OAuth 2.0 Desktop Client ID
5. Download the JSON credentials
6. Rename it to `client_secrets.json` and place it in this directory

First run will open a browser for authorization. Your token is cached in `token.json` for future uploads.

---

## Scripts

### `upload.py` - Upload Videos to YouTube

**Basic usage:**
```bash
python upload.py video.mp4
```

**With a template:**
```bash
python upload.py --template my_template.json video.mp4
```

**Switch to a different account:**
```bash
python upload.py --reauth
python upload.py video.mp4  # Now logs in with new account
```

#### Command-line Options

| Option | Description |
|--------|-------------|
| `video` | Path to the video file (required) |
| `--template FILE` | Load metadata defaults from JSON template |
| `--reauth` | Clear cached token and force new account login |

#### Workflow

1. Run the script with a video file
2. First-time users: Browser opens for Google OAuth (one-time setup)
3. Enter per-video metadata:
   - **Title** (required)
   - **Opening description** (appears before boilerplate)
   - **Extra tags** (comma-separated, added to defaults)
   - **Privacy level** (public/unlisted/private, can override default)
4. Review the preview
5. Confirm upload with `y`
6. Watch progress as chunks upload

#### Default Template

The script includes built-in defaults in `upload.py`:

```python
DEFAULT_TEMPLATE = {
    "description_template": "...",  # Boilerplate with {per_video_description} placeholder
    "default_tags": ["analysis", "markets", "finance"],
    "category_id": "25",  # News & Politics
    "privacy_status": "private",
    "default_language": "en",
}
```

Edit these in the script or create JSON template files (see below).

---

### `fetch_metadata.py` - Extract Video Metadata

Extract metadata from an already-uploaded video and save as a template for future uploads.

**Basic usage:**
```bash
python fetch_metadata.py <video_id>
```

**Save to file:**
```bash
python fetch_metadata.py dQw4w9WgXcQ -o my_template.json
```

**Switch to a different account:**
```bash
python fetch_metadata.py --reauth
python fetch_metadata.py <video_id> -o my_template.json
```

#### Command-line Options

| Option | Description |
|--------|-------------|
| `video_id` | YouTube video ID (from URL: youtube.com/watch?v=**VIDEO_ID**) |
| `-o, --output FILE` | Save metadata to JSON file (default: print to stdout) |
| `--reauth` | Clear cached token and force new account login |

#### Output Format

```json
{
  "title": "My Video Title",
  "description": "Full description with all formatting",
  "tags": ["tag1", "tag2", "tag3"],
  "categoryId": "25",
  "defaultLanguage": "en",
  "privacyStatus": "private"
}
```

---

## Working with Templates

### Creating a Template from an Existing Video

1. Find the video ID from its YouTube URL (e.g., `dQw4w9WgXcQ`)
2. Extract metadata:
   ```bash
   python fetch_metadata.py dQw4w9WgXcQ -o my_template.json
   ```
3. Edit `my_template.json` to keep only fields you want to reuse
4. Use it for future uploads:
   ```bash
   python upload.py --template my_template.json new_video.mp4
   ```

### Example Template File

`template_example.json` (included):

```json
{
  "description_template": "{per_video_description}\n\n────────────────────────────────\n\n📌 Subscribe\n🐦 Twitter: https://twitter.com/yourhandle\n💬 Discord: https://discord.gg/yourserver\n\n────────────────────────────────\n#analysis #finance #markets",
  "default_tags": [
    "analysis",
    "markets",
    "finance"
  ],
  "category_id": "25",
  "privacy_status": "private",
  "default_language": "en"
}
```

### Minimal Template

For a stripped-down template with just the essentials:

```json
{
  "description_template": "{per_video_description}\n\n#myhashtag",
  "default_tags": ["mytag"],
  "category_id": "22",
  "privacy_status": "unlisted",
  "default_language": "en"
}
```

---

## Multi-Account Workflow

### Upload with Account A (default)

```bash
python upload.py video1.mp4
# Logs in with Account A (cached in token.json)
```

### Switch to Account B

```bash
python upload.py --reauth
# Clears token.json
python upload.py video2.mp4
# Browser opens for Account B login
# New token saved for Account B
```

### Back to Account A

```bash
python upload.py --reauth
# Clears token.json
python upload.py video3.mp4
# Browser opens for Account A login again
```

**Note:** To manage multiple accounts simultaneously, rename your token files:
- `token_account_a.json`
- `token_account_b.json`

Then modify the scripts to use different `TOKEN_FILE` variables.

---

## YouTube Category IDs

Common category IDs for videos:

| ID | Category |
|----|----------|
| 1 | Film & Animation |
| 22 | People & Blogs |
| 24 | Entertainment |
| 25 | News & Politics |
| 26 | Howto & Style |
| 27 | Education |
| 28 | Science & Technology |

See [full list](https://developers.google.com/youtube/v3/docs/videoCategories).

---

## Privacy Statuses

| Status | Description |
|--------|-------------|
| `private` | Only you can see it |
| `unlisted` | Anyone with the link can watch |
| `public` | Visible to everyone, searchable |

---

## Troubleshooting

### "client_secrets.json not found"
Download OAuth credentials from Google Cloud Console and rename the file.

### "Video stuck at 0%"
The script now includes chunk progress tracking. You'll see:
```
Uploading…
  Uploading chunk 1...
  5%
  Uploading chunk 2...
  15%
```

If it truly stalls, check your internet connection and file size.

### "Template file not found"
Make sure the template JSON file exists and the path is correct.

### "Invalid JSON in template file"
Check that your template file is valid JSON (use a JSON validator).

### Need to re-authenticate
Run `python upload.py --reauth` to clear cached credentials.

---

## Files

- **upload.py** - Main upload script
- **fetch_metadata.py** - Metadata extraction tool
- **token.json** - OAuth token (created automatically, do not edit)
- **client_secrets.json** - OAuth credentials (download from Google Cloud)
- **template_example.json** - Example template to copy and customize
- **README.md** - This file

---

## Example Workflow

```bash
# 1. Initial setup: upload your first video
python upload.py my_first_video.mp4
# Browser opens for OAuth, you log in, video uploads

# 2. Extract its metadata as a template
python fetch_metadata.py dQw4w9WgXcQ -o my_template.json

# 3. Edit the template to remove fields you don't need
# (or leave as-is for full copy-paste)

# 4. Upload more videos with the same metadata
python upload.py --template my_template.json video2.mp4
python upload.py --template my_template.json video3.mp4
# Now you only enter title, description, and extra tags

# 5. Switch to a different account
python upload.py --reauth
python upload.py --template my_template.json video_different_account.mp4
```

---

## Notes

- Credentials are cached in `token.json` for automatic re-use
- Uploads resume from chunk failures automatically
- Templates are plain JSON—edit with any text editor
- The placeholder `{per_video_description}` in templates is replaced at upload time
- All settings are optional—defaults are applied when fields are missing from templates
