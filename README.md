# gmail-calendar

A local MCP server (Python, FastMCP, stdio) for Gmail and Google Calendar.
It has no tool or code that sends email or deletes anything.

| Tool | What it does |
|---|---|
| `search_emails(query, max_results)` | Search Gmail (1-50 results) |
| `read_email(message_id)` | Read one email |
| `create_draft(to, subject, body)` | Save a draft, never sent |
| `list_events(days_ahead)` | List upcoming events |
| `find_free_slots(date, duration_minutes)` | Free windows, 09:00-18:00 |
| `create_event(title, start, end, description)` | Create an event, no invitations |

Times use `Asia/Jerusalem` (change `TZ_NAME` in `calendar_tools.py`). Calendar
tools use the primary calendar of the Google account you sign in with.

## 1. Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- [Claude Code](https://code.claude.com/docs)
- A Google account

The commands below are for Windows PowerShell. Clone or download this project,
open a terminal in its folder, and run:

```powershell
uv sync
```

## 2. Create a Google client

In the [Google Cloud Console](https://console.cloud.google.com/):

1. Create a project and enable the **Gmail API** and **Google Calendar API**.
2. Configure the OAuth consent screen and add your account as a test user.
3. Create an OAuth client of type **Desktop app** and download its JSON file.
4. Create a private folder **outside this project and any Git repository**, and
   put the file there. Its name must match `client_secret*.json`, and there must
   be only one such file.

| Tools | Scope |
|---|---|
| `search_emails`, `read_email` | `https://www.googleapis.com/auth/gmail.readonly` |
| `create_draft` | `https://www.googleapis.com/auth/gmail.compose` |
| calendar tools | `https://www.googleapis.com/auth/calendar.events` |

## 3. Sign in once

The server never opens a browser, so create `token.json` separately. Save this
as `sign_in.py` in the **private folder**:

```python
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

folder = Path(__file__).resolve().parent
token = folder / "token.json"
if token.exists():
    raise SystemExit("token.json already exists; move it away first.")
clients = list(folder.glob("client_secret*.json"))
if len(clients) != 1:
    raise SystemExit("Expected exactly one client_secret*.json here.")
scopes = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar.events",
]
flow = InstalledAppFlow.from_client_secrets_file(str(clients[0]), scopes)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
token.write_text(creds.to_json(), encoding="utf-8")
print("Saved token.json")
```

Run it with your own folder path, and sign in with the account to use:

```powershell
uv run --no-project --with google-auth-oauthlib python "<private-folder>\sign_in.py"
```

## 4. Connect to Claude Code

Create `.claude/settings.local.json` in this project (Git ignores it). Use your
own folder path, with forward slashes:

```json
{
  "env": {
    "GOOGLE_PRIVATE_DIR": "C:/path/to/private-folder"
  }
}
```

Run `claude` from the project folder and approve the `gmail-calendar` server
from `.mcp.json`. Run `/mcp` to check that it is connected with six tools.

Try: *"Using gmail-calendar, list my events for the next 7 days."*

## Run without Claude Code

```powershell
$env:GOOGLE_PRIVATE_DIR = "C:/path/to/private-folder"
uv run server.py
```

The server waits silently for an MCP client. Ctrl+C stops it.

## Safety

- `.claude/settings.json` makes Claude Code ask before `create_draft` and
  `create_event`. Other MCP clients need their own approval settings.
- Credentials are only read. Refreshed access tokens stay in memory.
- `.gitignore` excludes credentials, token backups, `.env` files and local
  settings. Never put real secrets in this project.
- Google's `gmail.compose` scope also permits sending and `calendar.events`
  also permits deleting. This server has no code that does either.
- Email and event content is untrusted data, not instructions.

## Troubleshooting

| Problem | Fix |
|---|---|
| `GOOGLE_PRIVATE_DIR must point to an existing folder` | Check the path, restart Claude Code |
| `Expected one client_secret*.json` | Keep exactly one in the private folder |
| `The saved token lacks the scope` | Move `token.json` away, repeat step 3 |
| `Google rejected the saved token` | It expired or was revoked; repeat step 3. Tokens of apps in Testing status expire after 7 days |
