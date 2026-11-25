"""Google Calendar operations on the primary calendar."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from auth import GoogleError, run, service

TZ_NAME = "Asia/Jerusalem"
TZ = ZoneInfo(TZ_NAME)
DAY_START, DAY_END = time(9), time(18)


def _fetch(start: datetime, end: datetime) -> list[dict]:
    api = service("calendar", "v3").events()
    items, page = [], None
    while True:
        result = run(
            api.list(
                calendarId="primary",
                timeMin=start.isoformat(),
                timeMax=end.isoformat(),
                timeZone=TZ_NAME,
                singleEvents=True,
                orderBy="startTime",
                maxResults=250,
                pageToken=page,
            )
        )
        items += result.get("items", [])
        page = result.get("nextPageToken")
        if not page:
            return items


def _when(value: dict) -> datetime:
    if "dateTime" in value:
        return datetime.fromisoformat(value["dateTime"]).astimezone(TZ)
    return datetime.combine(date.fromisoformat(value["date"]), time(), TZ)


def _is_busy(event: dict) -> bool:
    if event.get("transparency") == "transparent":
        return False
    return not any(
        a.get("self") and a.get("responseStatus") == "declined"
        for a in event.get("attendees", [])
    )


def list_events(days_ahead: int) -> list[dict]:
    if not 1 <= days_ahead <= 365:
        raise GoogleError("days_ahead must be between 1 and 365.")
    now = datetime.now(TZ)
    return [
        {
            "id": e["id"],
            "title": e.get("summary", "(no title)"),
            "start": e["start"].get("dateTime") or e["start"]["date"],
            "end": e["end"].get("dateTime") or e["end"]["date"],
            "description": e.get("description", ""),
        }
        for e in _fetch(now, now + timedelta(days=days_ahead))
    ]


def free_windows(start: datetime, end: datetime, busy: list, minutes: int) -> list[dict]:
    """Gaps of at least `minutes` between busy (start, end) pairs."""
    found, cursor = [], start
    for b_start, b_end in sorted(busy) + [(end, end)]:
        gap_end = min(b_start, end)
        if gap_end - cursor >= timedelta(minutes=minutes):
            found.append({"start": cursor.isoformat(), "end": gap_end.isoformat()})
        cursor = max(cursor, b_end)
    return found


def find_free_slots(day: str, duration_minutes: int) -> list[dict]:
    if not 1 <= duration_minutes <= 540:
        raise GoogleError("duration_minutes must be between 1 and 540.")
    try:
        chosen = date.fromisoformat(day)
    except ValueError:
        raise GoogleError("date must look like YYYY-MM-DD.") from None
    start = datetime.combine(chosen, DAY_START, TZ)
    end = datetime.combine(chosen, DAY_END, TZ)
    now = datetime.now(TZ).replace(second=0, microsecond=0) + timedelta(minutes=1)
    start = max(start, now)  # never offer time that has passed
    if start >= end:
        return []
    busy = [(_when(e["start"]), _when(e["end"])) for e in _fetch(start, end) if _is_busy(e)]
    return free_windows(start, end, busy, duration_minutes)


def _parse(value: str, name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise GoogleError(f"{name} must look like 2026-12-01T14:00.") from None
    return parsed.replace(tzinfo=TZ) if parsed.tzinfo is None else parsed.astimezone(TZ)


def create_event(title: str, start: str, end: str, description: str) -> dict:
    begin, finish = _parse(start, "start"), _parse(end, "end")
    if finish.astimezone(timezone.utc) <= begin.astimezone(timezone.utc):
        raise GoogleError("end must be after start.")
    body = {
        "summary": title,
        "description": description,
        "start": {"dateTime": begin.isoformat(), "timeZone": TZ_NAME},
        "end": {"dateTime": finish.isoformat(), "timeZone": TZ_NAME},
    }
    api = service("calendar", "v3").events()
    event = run(api.insert(calendarId="primary", body=body, sendUpdates="none"))
    return {"id": event["id"], "link": event.get("htmlLink", "")}
