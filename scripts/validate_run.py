#!/usr/bin/env python3
"""Validate weekday research records and check the deployed snapshot."""

import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


MOSCOW = ZoneInfo("Europe/Moscow")
PAGES = "https://aterentievfiles.github.io/Exchange-Sector-Monitor/data.json"
CORE = (
    "backlog", "calendar_outcomes", "issuers_and_regulators", "venue_technology",
    "clearing_and_settlement", "monthly_volumes", "least_covered_companies", "moex",
)
MAINTENANCE = ("weekly_fx", "weekly_market_cap", "weekly_calendar", "annual_wfe")


def checkpoint(snapshot):
    value = snapshot["status"]["last_run"]
    return datetime.strptime(value, "%Y-%m-%d %H:%M MSK").replace(tzinfo=MOSCOW)


def run_time(run, field):
    value = datetime.fromisoformat(run[field])
    if value.utcoffset() is None:
        raise ValueError(f"{field} needs a timezone offset")
    return value.astimezone(MOSCOW)


def evidence(row):
    sources = row["sources"]
    return (
        isinstance(row["detail"], str) and bool(row["detail"].strip())
        and isinstance(sources, list)
        and all(isinstance(url, str) and url.startswith(("https://", "http://")) for url in sources)
    )


def validate_run(snapshot, previous):
    status = snapshot["status"]
    run = status["run"]
    start, end, started = (run_time(run, key) for key in ("window_start", "window_end", "started_at"))
    old, new = checkpoint(previous), checkpoint(snapshot)
    checks = run["checks"]
    if not start <= old - timedelta(days=1) or not old <= end <= started:
        raise ValueError("research dates must cover the prior cutoff with a one-day overlap")
    if not old <= new <= end:
        raise ValueError("research checkpoint is outside the reviewed window")
    if date.fromisoformat(snapshot["exported_at"]) < started.date():
        raise ValueError("exported_at predates the run")
    if not status["note"].strip():
        raise ValueError("status.note is empty")
    for name in CORE + MAINTENANCE:
        check = checks[name]
        allowed = {"checked", "blocked"} if name in CORE else {"checked", "blocked", "not_due"}
        if check["state"] not in allowed or not evidence(check):
            raise ValueError(f"invalid coverage entry for {name}")
    if any(checks[name]["state"] == "blocked" for name in CORE) and new != old:
        raise ValueError("a blocked core check cannot advance the research checkpoint")
    if any(checks[name]["state"] == "blocked" for name in CORE) and not status["open_items"]:
        raise ValueError("record blockers in status.open_items")
    if status["items_added"] != len(snapshot["news"].keys() - previous["news"].keys()):
        raise ValueError("status.items_added differs from new news IDs")

    saved = status["maintenance"]
    prior_saved = previous["status"].get("maintenance", {})
    week_start = started.date() - timedelta(days=started.weekday())
    for name in MAINTENANCE:
        state = checks[name]["state"]
        latest = date.fromisoformat(saved[name]) if name in saved else None
        prior = date.fromisoformat(prior_saved[name]) if name in prior_saved else None
        if latest and latest > started.date() or prior and (not latest or latest < prior):
            raise ValueError(f"invalid maintenance date for {name}")
        if state == "checked" and latest != started.date():
            raise ValueError(f"record today's completion date for {name}")
        if state != "checked" and prior != latest:
            raise ValueError(f"keep the previous completion date for {name}")
        if name.startswith("weekly_") and state == "not_due" and (not prior or prior < week_start):
            raise ValueError(f"{name} is due this week")
    items = status["open_items"]
    if len({item["id"] for item in items}) != len(items) or any(not item["id"] or not evidence(item) for item in items):
        raise ValueError("open items need unique IDs and evidence")
    print(f"OK: research record, cutoff {status['last_run']}, open items {len(items)}")


def verify_pages(snapshot):
    request = Request(f"{PAGES}?verify={int(datetime.now().timestamp())}", headers={"Cache-Control": "no-cache"})
    with urlopen(request, timeout=25) as response:
        live = json.load(response)
    if live != snapshot:
        raise ValueError(f"Pages serves a different snapshot (exported {live.get('exported_at')})")
    print(f"OK: live Pages snapshot matches the {snapshot['exported_at']} snapshot")


def check_freshness(snapshot):
    today = datetime.now(MOSCOW).date()
    if today.weekday() >= 5:
        print("No weekday publication is due today")
        return
    if date.fromisoformat(snapshot["exported_at"]) != today:
        raise ValueError(f"no snapshot for {today}; latest export is {snapshot['exported_at']}")
    if checkpoint(snapshot).date() != today:
        raise ValueError(f"research still ends at {snapshot['status']['last_run']}")
    if run_time(snapshot["status"]["run"], "started_at").date() != today:
        raise ValueError(f"no research record for {today}")
    verify_pages(snapshot)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prev", type=Path)
    mode.add_argument("--pages", action="store_true")
    mode.add_argument("--freshness", action="store_true")
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if args.prev:
            validate_run(snapshot, json.loads(args.prev.read_text(encoding="utf-8")))
        elif args.pages:
            verify_pages(snapshot)
        else:
            check_freshness(snapshot)
    except (KeyError, TypeError, ValueError, OSError, URLError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
