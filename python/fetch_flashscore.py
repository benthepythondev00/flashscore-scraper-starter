#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Flashscore Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_flashscore.py --sports football,tennis --days -1,0,1
    python3 python/fetch_flashscore.py --sports football --days -1 --leagues "premier league" --details --csv matches.csv
    python3 python/fetch_flashscore.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~flashscore-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/flashscore-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"

SPORTS = [
    "football",
    "tennis",
    "basketball",
    "hockey",
    "american-football",
    "baseball",
    "handball",
    "floorball",
    "futsal",
    "volleyball",
    "cricket",
    "darts",
    "badminton",
    "water-polo",
    "table-tennis",
    "esports",
]
STATUSES = ["all", "live", "scheduled", "finished"]
DETAIL_PARTS = ["info", "incidents", "statistics", "lineups"]

CSV_COLUMNS = [
    "id",
    "sport",
    "league",
    "country",
    "startTime",
    "status",
    "stage",
    "home",
    "away",
    "homeScore",
    "awayScore",
    "winner",
    "scrapedAt",
    "url",
]


def split_csv(value: str) -> List[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def parse_days(value: str) -> List[int]:
    days: set[int] = set()
    for part in split_csv(value):
        try:
            day = int(part)
        except ValueError as exc:
            raise ValueError(f"days must be integers between -7 and 7, got {part!r}") from exc
        days.add(max(-7, min(7, day)))
    return sorted(days) or [0]


def build_input(
    sports: Optional[Iterable[str]] = None,
    days: Optional[Iterable[int]] = None,
    status: str = "all",
    leagues: Optional[Iterable[str]] = None,
    include_details: bool = False,
    include_odds: bool = False,
    detail_parts: Optional[Iterable[str]] = None,
    max_items: int = 100,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    normalized_sports = []
    for sport in sports or ["football"]:
        clean = sport.strip().lower().replace(" ", "-").replace("soccer", "football")
        if clean and clean not in normalized_sports:
            normalized_sports.append(clean)
    unknown = [sport for sport in normalized_sports if sport not in SPORTS]
    if unknown:
        raise ValueError(f"unknown sport(s): {', '.join(unknown)}. Supported: {', '.join(SPORTS)}")
    clean_status = (status or "all").strip().lower()
    if clean_status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    clean_days = sorted({max(-7, min(7, int(day))) for day in (days or [0])})
    payload: Dict[str, Any] = {
        "sports": normalized_sports,
        "days": clean_days,
        "status": clean_status,
        "maxItems": max(1, min(100000, int(max_items))),
    }
    clean_leagues = [league.strip() for league in (leagues or []) if league.strip()]
    if clean_leagues:
        payload["leagues"] = clean_leagues
    if include_details:
        payload["includeDetails"] = True
    if include_odds:
        payload["includeOdds"] = True
    if detail_parts:
        parts = [part.strip() for part in detail_parts if part.strip()]
        unknown_parts = [part for part in parts if part not in DETAIL_PARTS]
        if unknown_parts:
            raise ValueError(f"unknown detail part(s): {', '.join(unknown_parts)}. Supported: {', '.join(DETAIL_PARTS)}")
        if parts:
            payload["detailParts"] = parts
    return payload


def build_run_url(
    actor_id: str = ACTOR_ID,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.4f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{actor_id}/run-sync-get-dataset-items{query}"


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    league = row.get("league") or {}
    home = row.get("home") or {}
    away = row.get("away") or {}
    return {
        "id": row.get("id"),
        "sport": row.get("sport"),
        "league": league.get("fullName") or league.get("name"),
        "country": league.get("country"),
        "startTime": row.get("startTime"),
        "status": row.get("status"),
        "stage": row.get("stage"),
        "home": home.get("name"),
        "away": away.get("name"),
        "homeScore": row.get("homeScore"),
        "awayScore": row.get("awayScore"),
        "winner": row.get("winner"),
        "scrapedAt": row.get("scrapedAt"),
        "url": row.get("url"),
    }


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(rows_input: Dict[str, Any], token: str, max_charge_usd: Optional[float] = None, timeout_secs: Optional[int] = None) -> List[Dict[str, Any]]:
    url = build_run_url(max_charge_usd=max_charge_usd, timeout_secs=timeout_secs)
    body = json.dumps(rows_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "flashscore-scraper-starter/1.0",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 matches returned"
    by_status: Dict[str, int] = {}
    leagues: set[str] = set()
    for row in rows:
        status = str(row.get("status") or "unknown")
        by_status[status] = by_status.get(status, 0) + 1
        league = row.get("league") or {}
        name = league.get("fullName") or league.get("name")
        if name:
            leagues.add(name)
    parts = [f"{count} {status}" for status, count in sorted(by_status.items())]
    return f"{len(rows)} matches ({', '.join(parts)}) across {len(leagues)} leagues"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    raw = list(sys.argv[1:] if argv is None else argv)
    # argparse reads "-1,0" as an option; join it to --days so negative day lists work.
    normalized: List[str] = []
    index = 0
    while index < len(raw):
        if raw[index] == "--days" and index + 1 < len(raw) and not raw[index + 1].startswith("--"):
            normalized.append(f"--days={raw[index + 1]}")
            index += 2
        else:
            normalized.append(raw[index])
            index += 1
    parser = argparse.ArgumentParser(
        description="Fetch Flashscore matches with the Flashscore Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument("--sports", default="football", help="Comma-separated sports (default: football)")
    parser.add_argument("--days", default="0", help="Comma-separated day offsets -7..7 (default: 0)")
    parser.add_argument("--status", default="all", choices=STATUSES)
    parser.add_argument("--leagues", default="", help="Comma-separated league words, e.g. 'premier league,laliga'")
    parser.add_argument("--details", action="store_true", help="Include match details (charged per match)")
    parser.add_argument("--odds", action="store_true", help="Include bookmaker odds (charged as match details)")
    parser.add_argument("--detail-parts", default="", help="Comma-separated: info,incidents,statistics,lineups")
    parser.add_argument("--max-items", type=int, default=100, help="Maximum matches to return (default: 100)")
    parser.add_argument("--max-charge", type=float, default=None, help="Apify maxTotalChargeUsd spending cap")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(normalized)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        payload = build_input(
            sports=split_csv(args.sports),
            days=parse_days(args.days),
            status=args.status,
            leagues=split_csv(args.leagues),
            include_details=args.details,
            include_odds=args.odds,
            detail_parts=split_csv(args.detail_parts),
            max_items=args.max_items,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=args.max_charge, timeout_secs=args.timeout)
    if args.dry_run:
        print(json.dumps({"url": url, "input": payload}, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(payload, token, max_charge_usd=args.max_charge, timeout_secs=args.timeout)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(rows, handle, indent=2)
            handle.write("\n")
    if args.csv_path:
        write_csv(rows, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(rows), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
