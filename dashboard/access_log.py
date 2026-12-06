"""Read timestamped events from the broker's actual log file."""

import re
from datetime import datetime, timezone

TIMESTAMP = re.compile(r"^(\d{9,11}):\s+(.+)$")
EVENTS = {
    "rejected": (
        "denied publish", "denied subscribe", "not authorised", "not authorized",
        "openssl error", "certificate verify failed", "did not return a certificate",
        "tls error", "authentication failed", "bad user name or password",
    ),
    "accepted": ("new client connected from",),
    "disconnect": ("disconnected", "has exceeded timeout", "closed its connection"),
}


def parse_event(line):
    match = TIMESTAMP.fullmatch(line.rstrip("\r\n"))
    if not match:
        return None
    timestamp, description = match.groups()
    for category, markers in EVENTS.items():
        if any(marker in description.lower() for marker in markers):
            return {
                "timestamp": datetime.fromtimestamp(int(timestamp), timezone.utc).isoformat(),
                "category": category,
                "description": description[:500],
            }
    return None


def recent_events(path, category="all"):
    if path is None:
        return {"available": False, "events": []}
    try:
        with path.open("rb") as stream:
            end = stream.seek(0, 2)
            start = max(0, end - 131072)
            stream.seek(start)
            lines = stream.read(end - start).decode("utf-8", errors="replace").splitlines()
    except OSError:
        return {"available": False, "events": []}

    if start:
        lines = lines[1:]
    events = []
    for line in reversed(lines):
        event = parse_event(line)
        if event and category in ("all", event["category"]):
            events.append(event)
            if len(events) == 40:
                break
    return {"available": True, "events": events}
