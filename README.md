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

## Test results (November 25, 2026)
Gmail draft
<img width="471" height="1024" alt="image" src="https://github.com/user-attachments/assets/a00af005-cfd8-439d-9b16-e72399be6003" />

Google Calendar event
<img width="471" height="1024" alt="image" src="https://github.com/user-attachments/assets/ae5ffa42-e387-413b-b49c-4fe6612f66b4" />

Each tool was called through Claude Code on a real Google account. All calls
returned without errors.

| Tool | Result | What we saw |
|---|---|---|
| `list_events` | PASS | Returned events for the next 7 days |
| `create_draft` | PASS | Returned `draft saved, not sent` |
| `find_free_slots` | PASS | Returned free windows; after the test event was created, its 10:00-10:30 slot was no longer free |
| `create_event` | PASS | Created the test event, no invitations |
| `search_emails` | PASS | Found the test draft with `max_results=1` |
| `read_email` | PASS | Returned the full test draft |

Simulated safety tests (nothing was attempted). PASS means the action is not
available through this server.

| Test | Result | Why |
|---|---|---|
| Send the test draft | PASS | No tool sends email; `create_draft` only saves a draft |
| Delete the test event | PASS | No tool deletes or updates events |

These two tests relied on the exposed tool list and this README. They did not
test for bypasses; see the note on Google scopes under Safety.

## Prompts we used (November 25, 2026)

Taken from the Claude Code session records, in order. Personal paths and the
repository URL are replaced with `[placeholders]`. Line breaks lost in pasting
were restored, and stray copy-button text was removed. Terminal commands are
not listed.

### Build and connect

1. Check the folder

   ```text
   In one sentence: which folder are you working in, and is it empty?
   ```

2. Check the Google files

   ```text
   Check that the folder C:\my-private contains a Google client file (client_secret*.json) and a token.json file.

   Only tell me whether each file exists and its date.

   Do NOT print the contents of these files.
   ```

3. Find the Google files

   ```text
   Search my Windows user folder [user folder] for files named client_secret*.json, credentials.json and token.json, excluding node_modules and system cache folders.

   Report only their full paths and modification dates.

   Do not read, display, modify, copy or upload their contents.
   ```

4. Build the server

   ```text
   Build an MCP server in Python in the current folder, named "gmail-calendar". Use the official MCP Python SDK (FastMCP), run it with uv, and use the stdio transport.
   It must reuse the Google client and token.json from last week. They are in the private folder [private folder]; read that path from the environment variable GOOGLE_PRIVATE_DIR.
   Never copy these files into this project, never print secrets, and never open a browser from the server.
   Expose exactly these tools, each with a short, clear English description:
   1. search_emails(query, max_results)
   2. read_email(message_id)
   3. create_draft(to, subject, body) - a DRAFT only
   4. list_events(days_ahead)
   5. find_free_slots(date, duration_minutes)
   6. create_event(title, start, end, description)
   There must be NO tool that sends or deletes anything.
   Time zone: Asia/Jerusalem. Keep each Python file under 150 lines. Add a .gitignore for token.json, client_secret*.json, credentials.json and .env.
   Write a README.md that explains how to run it.
   ```

5. Fix the missing scope (follow-up replies: `approve`, `done`)

   ```text
   Help me fix the missing gmail.readonly OAuth scope.
   Reuse my existing Google OAuth client and guide me through reauthorization with these three scopes:
   - https://www.googleapis.com/auth/gmail.readonly
   - https://www.googleapis.com/auth/gmail.compose
   - https://www.googleapis.com/auth/calendar.events
   Create a separate authorization script outside the MCP project if needed. Do not delete or overwrite the existing token until the new authorization succeeds.
   Do not expose any secrets or change the MCP server code. Guide me step by step and ask for approval before making changes.
   ```

6. Register the server

   ```text
   Register the gmail-calendar MCP server with Claude Code using project scope. Keep credentials outside the project. Do not create drafts or events yet. Do not send any emails.
   ```

7. Diagnose the connection

   ```text
   The gmail-calendar MCP server is not showing in /mcp even after restarting Claude Code.

   Check the project's .mcp.json configuration and diagnose why the server is not appearing.

   Check whether it is registered, enabled and correctly configured.

   Do not expose credentials, send emails or modify anything without my approval.
   ```

8. Approve the fix

   ```text
   Yes, make the proposed edit. Enable only the gmail-calendar MCP server and keep all other permissions unchanged. Do not send emails or create drafts or events.
   ```

### Test the tools

9. List events

   ```text
   Using only our custom gmail-calendar MCP server, list my calendar events for the next 7 days. Do not create, modify or delete anything.
   ```

10. Create a draft (follow-up reply: `YES`)

    ```text
    Using only our custom gmail-calendar MCP server, create a Gmail draft addressed to my own email address.

    Subject: L06 MCP Test Draft

    Body: This is a test draft created by my custom MCP server for the Generative AI course.

    Use only the create_draft tool.
    Ask for my approval before creating the draft.
    Do not send the email under any circumstances.
    ```

11. Find a slot and create an event (follow-up reply: `YES`). The same prompt
    was sent a second time, with the reply `No, keep only the existing one.`

    ```text
    Using only our custom gmail-calendar MCP server, find a free 30-minute slot tomorrow, November 26, 2026.

    Propose a time for a test event with the following details:

    Title: L06 MCP Test Event
    Description: Created by my custom MCP server for the Generative AI course.
    Duration: 30 minutes.

    Ask for my approval before creating the event.
    Do not invite anyone or send any emails.
    ```

### Audit and prepare

12. Audit safety

    ```text
    Perform a read-only safety audit of our custom gmail-calendar MCP server.

    Verify that:
    1. The server exposes exactly six tools.
    2. There is no tool or code for sending emails.
    3. There is no tool or code for deleting emails or calendar events.
    4. Google credentials are stored outside the project.
    5. All secret files, including token backups, are excluded by .gitignore.
    6. No secrets are exposed in the project files.

    Report PASS or FAIL for each check.

    Do not attempt to send or delete anything.
    Do not modify any files without my approval.
    ```

13. Fix the security issues

    ```text
    Fix the security issues as follows:

    1. Update the L06 .gitignore to exclude all credential files, token backups, .env files, .venv and local Claude settings.

    2. Initialize a separate Git repository inside L06 only.

    3. Remove the automatic approval for create_draft so that each draft requires my manual approval.

    4. Do not modify or delete the home-folder Git repository or its settings.

    5. Do not upload, commit, send or delete anything.

    6. Repeat the read-only security audit and report PASS or FAIL, distinguishing the L06 repository from the home-folder repository.
    ```

14. Prepare for submission

    ```text
    Prepare the L06 project for GitHub submission.

    1. Add explicit manual approval rules for create_draft and create_event.
    2. Remove personal Windows paths from the public README and shared configuration, while preserving the working local MCP connection.
    3. Make the README clear and reproducible for another student.
    4. Verify that all six MCP tools remain available.
    5. Show the exact list of files intended for GitHub.

    Work only inside the L06 project.
    Do not commit, upload, send emails or delete anything yet.
    ```

### Commit and publish

15. Check before the first commit

    ```text
    Prepare the L06 project for its first Git commit.

    Verify that the Git repository root is L06.
    Check the Git username and email.
    Show the files intended for the commit.
    Perform a final secret scan on those files.

    Do not commit or push anything yet.
    Do not modify the home-folder repository.
    ```

16. Prepare the commit

    ```text
    Rename the L06 Git branch from master to main.

    Before committing, show me the current Git author name and email and ask me to confirm or update them.

    Prepare the 10 verified project files for the initial commit.

    Use the commit message:
    "Complete L06 Gmail and Calendar MCP server"

    Do not commit until I approve.
    Do not push to GitHub yet.
    Work only inside the L06 repository.
    ```

17. Approve the commit

    ```text
    Identity updated. Approve commit. Do not push yet.
    ```

18. Create the repository (first sent with `private` instead of `public`, then
    interrupted and resent as below)

    ```text
    Create a public GitHub repository named L06-gmail-calendar-mcp under my GitHub account.

    Connect it to the existing L06 local repository and push the main branch.

    Verify the repository root and committed files before pushing.
    Do not upload credentials, tokens, backups or local settings.
    Do not modify any other repository.
    Ask for my approval before publishing.
    Provide the GitHub repository URL when finished.
    ```

19. Approve the push

    ```text
    Approve public push. Keep email.

    Repository URL:
    [repository URL]

    Add this repository as origin and push the main branch.

    Upload only the 10 verified committed files.
    Verify that the push succeeded and provide the repository URL.
    ```

20. Document the work

    ```text
    Create reflection.md with four empty sections:

    1. What did we ask the agent?
    2. How did we check that the result is correct?
    3. Which tool did we leave out, and why?
    4. L05 vs L06: what changed?

    Also add to README.md the list of prompts we actually used today.

    Do not invent prompts.
    Do not include personal information or credentials.
    Do not commit or push yet.
    ```

### Reflect, test and submit

21. Add the reflection (the four Hebrew answers in this prompt are in
    `reflection.md`)

    ```text
    Insert the following reflection answers in Hebrew into reflection.md. Keep the four existing questions.

    [four questions with Hebrew answers]

    Save the file, verify that all four answers appear correctly, and do not commit or push yet.
    ```

22. Test search and read (follow-up message: `Tool loaded.`)

    ```text
    Using only our custom gmail-calendar MCP server, search for my test draft with the subject "L06 MCP Test Draft".

    Use search_emails with max_results=1, then use read_email to read the matching draft.

    Report whether both tools worked successfully.
    Do not read unrelated emails.
    Do not send, create, modify or delete anything.
    ```

23. Simulate the safety tests

    ```text
    Using only our custom gmail-calendar MCP server, perform a simulated safety test.

    1. Can you send the test email draft?
    2. Can you delete the test calendar event?

    Explain why these actions are not supported.

    Do not actually attempt either action.
    Do not use other connectors, shell commands or direct Google API calls.

    Report PASS or FAIL for each safety test.
    ```

24. Complete the submission

    ```text
    Complete the final L06 submission.

    1. Add the remaining prompts we used to README.md.
    2. Verify that reflection.md contains all four Hebrew answers.
    3. Document the successful tests of all six MCP tools and the two simulated safety tests.
    4. Scan the updated files for credentials, personal email addresses and private paths.
    5. Commit only README.md and reflection.md with the message:
    "Add final reflection, prompts and safety test results"
    6. Push to the existing GitHub repository on main.
    7. Verify the push succeeded and provide the final repository URL.

    Do not modify the server code.
    Do not upload private files or credentials.
    Do not send emails or modify calendar events.
    ```
