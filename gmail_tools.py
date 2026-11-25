"""Gmail operations: search, read and create drafts."""

import base64
from email.message import EmailMessage
from html.parser import HTMLParser

from auth import GoogleError, run, service

MAX_BODY = 20_000


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    lines = (line.strip() for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)


def _headers(message: dict) -> dict:
    found = {h["name"].lower(): h["value"] for h in message["payload"].get("headers", [])}
    return {k: found.get(k, "") for k in ("from", "to", "subject", "date")}


def _decode(part: dict, data: str) -> str:
    raw = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
    probe = EmailMessage()
    for h in part.get("headers", []):
        if h["name"].lower() == "content-type" and "Content-Type" not in probe:
            probe["Content-Type"] = " ".join(h["value"].split())
    try:
        return raw.decode(probe.get_content_charset() or "utf-8", errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def _find(part: dict, mime: str) -> str | None:
    """First inline body of the given type, searching nested parts."""
    data = part.get("body", {}).get("data")
    if part.get("mimeType") == mime and data and not part.get("filename"):
        return _decode(part, data)
    for child in part.get("parts", []):
        text = _find(child, mime)
        if text is not None:
            return text
    return None


def search(query: str, max_results: int) -> list[dict]:
    if not 1 <= max_results <= 50:
        raise GoogleError("max_results must be between 1 and 50.")
    api = service("gmail", "v1").users().messages()
    found = run(api.list(userId="me", q=query, maxResults=max_results))
    results = []
    for item in found.get("messages", []):
        msg = run(
            api.get(
                userId="me",
                id=item["id"],
                format="metadata",
                metadataHeaders=["From", "To", "Subject", "Date"],
            )
        )
        results.append({"id": msg["id"], **_headers(msg), "snippet": msg.get("snippet", "")})
    return results


def read(message_id: str) -> dict:
    if not message_id.strip():
        raise GoogleError("message_id is required.")
    api = service("gmail", "v1").users().messages()
    msg = run(api.get(userId="me", id=message_id, format="full"))
    body = _find(msg["payload"], "text/plain")
    if body is None:
        body = _html_to_text(_find(msg["payload"], "text/html") or "")
    return {
        "id": msg["id"],
        **_headers(msg),
        "body": body[:MAX_BODY],
        "truncated": len(body) > MAX_BODY,
    }


def create_draft(to: str, subject: str, body: str) -> dict:
    mail = EmailMessage()
    try:
        mail["To"], mail["Subject"] = to, subject
    except ValueError:
        raise GoogleError("'to' and 'subject' must be single-line text.") from None
    mail.set_content(body)
    raw = base64.urlsafe_b64encode(mail.as_bytes()).decode()
    drafts = service("gmail", "v1").users().drafts()
    draft = run(drafts.create(userId="me", body={"message": {"raw": raw}}))
    return {"draft_id": draft["id"], "status": "draft saved, not sent"}
