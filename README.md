# Flashscore Scraper Starter: Python and Node.js CLI for Live Scores, Results and Match Stats

This open-core starter runs the [Flashscore Scraper Apify Actor](https://apify.com/benthepythondev/flashscore-scraper) from a terminal with zero third-party dependencies. It returns one structured row per match for 16 sports: teams, score, status, league and kick-off time, plus optional period scores, goals, cards, substitutions, statistics such as xG, lineups and bookmaker odds. Python 3.9+ and Node.js 18+ clients share the same flags.

The Actor reads the public data feed Flashscore's own pages load. No browser is launched, so a full day of football takes seconds. The starter handles the Apify API request, input validation, a spending cap, JSON output and flat CSV export.

## What is included

| File | Purpose |
|---|---|
| `python/fetch_flashscore.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output |
| `node/fetch_flashscore.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/premier-league-details.json` | Ready input with details and odds for a finished Premier League matchday |
| `tests/test_starter.py` | Unit tests for input building, URL caps, CSV flattening and both CLIs in dry-run mode |
| `llms.txt` | Short machine-readable map for coding agents |

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch today's football matches with Python:

```bash
python3 python/fetch_flashscore.py --sports football --days 0 --max-items 10
```

4. Or use Node.js 18+:

```bash
node node/fetch_flashscore.mjs --sports football --days 0 --max-items 10
```

Both commands print a JSON array of match rows. Add `--csv matches.csv` for a flat spreadsheet file, or `--output matches.json` to save the full rows including details and odds.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~flashscore-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.10" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"sports":["football"],"days":[0],"maxItems":5}'
```

## CLI options

| Option | Python | Node.js | Description |
|---|---|---|---|
| Sports | `--sports football,tennis` | `--sports football,tennis` | 16 sports: football, tennis, basketball, hockey, american-football, baseball, handball, floorball, futsal, volleyball, cricket, darts, badminton, water-polo, table-tennis, esports |
| Days | `--days -1,0,1` | `--days -1,0,1` | Day offsets from today, -7 to 7. Values outside the range are clamped |
| Status | `--status all` | `--status all` | `all`, `live`, `scheduled` or `finished` |
| League filter | `--leagues "premier league,laliga"` | `--leagues "premier league,laliga"` | Keep leagues whose name or URL contains one of the words |
| Details | `--details` | `--details` | Adds info, incidents, statistics and lineups. Charged per match |
| Odds | `--odds` | `--odds` | Adds bookmaker, market, selection, opening and latest decimal price. Charged as match details |
| Detail parts | `--detail-parts info,statistics` | `--detail-parts info,statistics` | Any of `info`, `incidents`, `statistics`, `lineups` |
| Max matches | `--max-items 100` | `--max-items 100` | Maximum rows returned |
| Spending cap | `--max-charge 0.50` | `--max-charge 0.50` | Sent as Apify `maxTotalChargeUsd` |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds |
| JSON file | `--output rows.json` | `--output rows.json` | Write full rows to a file |
| CSV file | `--csv rows.csv` | `--csv rows.csv` | Write the flat match table |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request and input without calling Apify |

Examples:

```bash
# Yesterday's finished Premier League matches with stats, lineups and odds
python3 python/fetch_flashscore.py --sports football --days -1 \
  --leagues "england: premier league" --status finished \
  --details --odds --max-items 20 --max-charge 0.10 --csv premier-league.csv

# Live tennis and basketball right now
node node/fetch_flashscore.mjs --sports tennis,basketball --status live --max-items 50

# Seven-day football fixture list
python3 python/fetch_flashscore.py --sports football --days -7,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7 --max-items 500 --output fixtures.json
```

## Real output

This is an actual row returned by the live Actor on December 15, 2026 with details and odds enabled:

```json
{
  "id": "x2AeYM1m",
  "url": "https://www.flashscore.com/match/football/flamurtari-GSOlR98g/besa-kavaje-KISc88wJ/?mid=x2AeYM1m",
  "sport": "football",
  "league": {
    "name": "Kategoria e Parë",
    "country": "Albania",
    "fullName": "ALBANIA: Kategoria e Parë",
    "url": "https://www.flashscore.com/football/albania/kategoria-e-pare/"
  },
  "startTime": "2026-12-15T15:00:00Z",
  "status": "finished",
  "stage": "finished",
  "home": { "id": "GSOlR98g", "name": "Flamurtari", "shortName": "FLA" },
  "away": { "id": "KISc88wJ", "name": "Besa Kavaje", "shortName": "BES" },
  "homeScore": 2,
  "awayScore": 3,
  "winner": "away",
  "scrapedAt": "2026-12-15T20:25:41.551274+00:00"
}
```

With `--details`, each row gains `details.info` (periods, referee, venue, attendance), `details.incidents` (goals, cards, substitutions), `details.statistics` (possession, shots, xG and more) and `details.lineups` (formation, starters, substitutes, ratings). With `--odds`, each row gains an `odds` list with bookmaker, market, selection, opening and latest decimal price.

The CSV output keeps the core match table: `id, sport, league, country, startTime, status, stage, home, away, homeScore, awayScore, winner, scrapedAt, url`.

## Pricing and limits

- One saved match costs $0.0005 on the Free Apify plan ($0.00044 from Gold up). That is $0.50 per 1,000 matches.
- Match details cost $0.001 per match on Free ($0.00085 from Gold up). Odds use the same `match-details` event and are charged once per match.
- Each run starts with a $0.00005 charge. Pass `--max-charge` to stop before the run cost reaches your cap.
- Day offsets are limited to -7 through 7, matching Flashscore's day list.
- Detail availability depends on the league. Top leagues carry statistics, xG and lineups. Smaller competitions may return empty detail arrays.
- Live scores are a snapshot of the moment the run reads them. Schedule the Actor or rerun the CLI for fresh values.

## FAQ

**Is there a free Flashscore API?**

There is no official public Flashscore developer API. The Flashscore Scraper Actor reads the same public feed the website uses. The Apify Free plan includes $5 of monthly usage credit, enough for about 10,000 base match rows at $0.0005 per row, and the Actor starts with no credentials or browser setup.

**How do I get football xG, possession and lineups?**

Pass `--details --detail-parts statistics,lineups`. The row then contains `details.statistics` with entries such as Expected goals (xG), Ball possession and Total shots with home and away values, plus `details.lineups` with formation, starters, substitutes, coaches and player ratings.

**How do I get bookmaker odds from Flashscore?**

Pass `--odds`. Each match gets an `odds` array with bookmaker, market, scope, selection, line, opening and latest decimal price. A match with no published odds returns an empty list. Odds are billed once per match as the `match-details` event, even when combined with `--details`.

**Which sports does it cover?**

Football, tennis, basketball, hockey, American football, baseball, handball, floorball, futsal, volleyball, cricket, darts, badminton, water polo, table tennis and esports. Tennis rows include the tour category (ATP, WTA, Challenger, ITF) and player nationality.

**Can I filter to one league?**

Yes. Pass `--leagues "england: premier league"` or any words from the league name or Flashscore URL. Filtering is case-insensitive and matches partial text.

**What happens when no matches are found?**

Both CLIs exit successfully with `[]` and a stderr summary of `0 matches returned`. Check the sport name, day offset and league words. Unknown sport names fail before any API call with exit code 2.

**Is it legal to scrape Flashscore?**

The Actor reads data Flashscore shows every visitor, but you remain responsible for Flashscore's terms and for competition or data rights when you redistribute or commercialize the output.

## Related links

- [Flashscore Scraper on Apify Store](https://apify.com/benthepythondev/flashscore-scraper)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/flashscore-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN` and `--dry-run` never reads it. MIT licensed.
