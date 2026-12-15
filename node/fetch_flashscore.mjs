#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Flashscore Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_flashscore.mjs --sports football,tennis --days -1,0,1
//   node node/fetch_flashscore.mjs --sports football --days -1 --leagues "premier league" --details --csv matches.csv

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~flashscore-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/flashscore-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";

export const SPORTS = [
  "football", "tennis", "basketball", "hockey", "american-football", "baseball",
  "handball", "floorball", "futsal", "volleyball", "cricket", "darts",
  "badminton", "water-polo", "table-tennis", "esports",
];
const STATUSES = ["all", "live", "scheduled", "finished"];
const DETAIL_PARTS = ["info", "incidents", "statistics", "lineups"];
const CSV_COLUMNS = [
  "id", "sport", "league", "country", "startTime", "status", "stage", "home",
  "away", "homeScore", "awayScore", "winner", "scrapedAt", "url",
];

export function splitCsv(value) {
  return String(value || "").split(",").map((part) => part.trim()).filter(Boolean);
}

export function parseDays(value) {
  const days = new Set();
  for (const part of splitCsv(value)) {
    if (!/^-?\d+$/.test(part)) throw new Error(`days must be integers between -7 and 7, got ${JSON.stringify(part)}`);
    days.add(Math.max(-7, Math.min(7, Number(part))));
  }
  return [...days].sort((a, b) => a - b).length ? [...days].sort((a, b) => a - b) : [0];
}

export function buildInput({
  sports = ["football"],
  days = [0],
  status = "all",
  leagues = [],
  includeDetails = false,
  includeOdds = false,
  detailParts = [],
  maxItems = 100,
} = {}) {
  const normalizedSports = [];
  for (const raw of sports) {
    const clean = String(raw).trim().toLowerCase().replaceAll(" ", "-").replaceAll("soccer", "football");
    if (clean && !normalizedSports.includes(clean)) normalizedSports.push(clean);
  }
  const unknownSports = normalizedSports.filter((sport) => !SPORTS.includes(sport));
  if (unknownSports.length) {
    throw new Error(`unknown sport(s): ${unknownSports.join(", ")}. Supported: ${SPORTS.join(", ")}`);
  }
  const cleanStatus = String(status || "all").trim().toLowerCase();
  if (!STATUSES.includes(cleanStatus)) throw new Error(`status must be one of ${STATUSES.join(", ")}`);
  const payload = {
    sports: normalizedSports.length ? normalizedSports : ["football"],
    days: [...new Set(days.map((day) => Math.max(-7, Math.min(7, Number(day)))))].sort((a, b) => a - b),
    status: cleanStatus,
    maxItems: Math.max(1, Math.min(100000, Number(maxItems))),
  };
  const cleanLeagues = leagues.map((league) => String(league).trim()).filter(Boolean);
  if (cleanLeagues.length) payload.leagues = cleanLeagues;
  if (includeDetails) payload.includeDetails = true;
  if (includeOdds) payload.includeOdds = true;
  if (detailParts.length) {
    const unknownParts = detailParts.filter((part) => !DETAIL_PARTS.includes(part));
    if (unknownParts.length) {
      throw new Error(`unknown detail part(s): ${unknownParts.join(", ")}. Supported: ${DETAIL_PARTS.join(", ")}`);
    }
    payload.detailParts = detailParts;
  }
  return payload;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(4));
  if (timeoutSecs !== null && timeoutSecs !== undefined) params.set("timeout", String(Math.trunc(timeoutSecs)));
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

export function flattenRow(row) {
  const league = row.league || {};
  const home = row.home || {};
  const away = row.away || {};
  return {
    id: row.id ?? null,
    sport: row.sport ?? null,
    league: league.fullName || league.name || null,
    country: league.country ?? null,
    startTime: row.startTime ?? null,
    status: row.status ?? null,
    stage: row.stage ?? null,
    home: home.name ?? null,
    away: away.name ?? null,
    homeScore: row.homeScore ?? null,
    awayScore: row.awayScore ?? null,
    winner: row.winner ?? null,
    scrapedAt: row.scrapedAt ?? null,
    url: row.url ?? null,
  };
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export function parseArgs(argv) {
  const options = {
    sports: "football", days: "0", status: "all", leagues: "", details: false,
    odds: false, detailParts: "", maxItems: 100, maxCharge: null, timeout: null,
    token: null, output: null, csvPath: null, dryRun: false, help: false,
  };
  const valueFlags = {
    "--sports": "sports", "--days": "days", "--status": "status", "--leagues": "leagues",
    "--detail-parts": "detailParts", "--max-items": "maxItems", "--max-charge": "maxCharge",
    "--timeout": "timeout", "--token": "token", "--output": "output", "--csv": "csvPath",
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--details") options.details = true;
    else if (arg === "--odds") options.odds = true;
    else if (arg === "--dry-run") options.dryRun = true;
    else if (arg === "--help" || arg === "-h") options.help = true;
    else if (valueFlags[arg]) {
      if (i + 1 >= argv.length) throw new Error(`${arg} needs a value`);
      options[valueFlags[arg]] = argv[++i];
    } else {
      throw new Error(`unknown argument: ${arg}`);
    }
  }
  return options;
}

function summarize(rows) {
  if (!rows.length) return "0 matches returned";
  const byStatus = {};
  const leagues = new Set();
  for (const row of rows) {
    const status = String(row.status || "unknown");
    byStatus[status] = (byStatus[status] || 0) + 1;
    const league = row.league || {};
    const name = league.fullName || league.name;
    if (name) leagues.add(name);
  }
  const parts = Object.keys(byStatus).sort().map((status) => `${byStatus[status]} ${status}`);
  return `${rows.length} matches (${parts.join(", ")}) across ${leagues.size} leagues`;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log(`Fetch Flashscore matches with the Flashscore Scraper Apify Actor.

Options:
  --sports football,tennis       Comma-separated sports (default: football)
  --days -1,0,1                  Day offsets -7..7 (default: 0)
  --status all|live|scheduled|finished
  --leagues "premier league,laliga"
  --details                      Include match details (charged per match)
  --odds                         Include bookmaker odds (charged as match details)
  --detail-parts info,incidents,statistics,lineups
  --max-items 100                Maximum matches to return
  --max-charge 0.50              Apify maxTotalChargeUsd spending cap
  --timeout 300                  Apify run timeout in seconds
  --output rows.json             Write full JSON rows
  --csv rows.csv                 Write a flat CSV
  --dry-run                      Print the request without calling Apify

Actor page: ${PRODUCT_URL}`);
    return;
  }
  let payload;
  try {
    payload = buildInput({
      sports: splitCsv(args.sports),
      days: parseDays(args.days),
      status: args.status,
      leagues: splitCsv(args.leagues),
      includeDetails: args.details,
      includeOdds: args.odds,
      detailParts: splitCsv(args.detailParts),
      maxItems: Number(args.maxItems),
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    process.exitCode = 2;
    return;
  }
  const url = buildRunUrl({
    maxChargeUsd: args.maxCharge === null ? null : Number(args.maxCharge),
    timeoutSecs: args.timeout === null ? null : Number(args.timeout),
  });
  if (args.dryRun) {
    console.log(JSON.stringify({ url, input: payload }, null, 2));
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    process.exitCode = 2;
    return;
  }
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "flashscore-scraper-starter/1.0",
      },
      body: JSON.stringify(payload),
    });
  } catch (error) {
    console.error(`Could not reach the Apify API: ${error.message}`);
    process.exitCode = 1;
    return;
  }
  const text = await response.text();
  if (!response.ok) {
    console.error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
    process.exitCode = 1;
    return;
  }
  let rows;
  try {
    rows = JSON.parse(text);
  } catch {
    console.error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
    process.exitCode = 1;
    return;
  }
  if (!Array.isArray(rows)) {
    console.error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
    process.exitCode = 1;
    return;
  }
  if (args.output) await writeFile(args.output, `${JSON.stringify(rows, null, 2)}\n`, "utf8");
  if (args.csvPath) await writeFile(args.csvPath, toCsv(rows), "utf8");
  if (args.output || args.csvPath) {
    console.error(summarize(rows));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(rows, null, 2));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
