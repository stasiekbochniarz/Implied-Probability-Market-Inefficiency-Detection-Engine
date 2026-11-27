import requests
import csv
from datetime import datetime, timezone
from pathlib import Path


# Hide it before committing to GitHub, or use an environment variable or config file
API_KEY = "API_KEY_HERE"


def get_odds(SPORT: str = "soccer_epl", regions: str = "eu", markets: str = "h2h", odds_format: str = "decimal"):

    # Make a request to the Odds API
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{SPORT}/odds/",
        params={
            "apiKey": API_KEY,
            "regions": regions,
            "markets": markets,
            "oddsFormat": odds_format,
        },
    )
    # Check for errors
    r.raise_for_status()



    # output directory: bookmaking/events_scraped
    OUTPUT_DIR = Path(__file__).parent / "events_scraped"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    filename = OUTPUT_DIR / f"{SPORT}.csv"

    # Write the odds data to a CSV file
    # Headers for the CSV file:
    FIELDS = [
    "scraped_at", "sport", "event_id", "commence_time",
    "home_team", "away_team",
    "bookmaker_key", "bookmaker", "market", "outcome", "price",
    ]


    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()

        for event in r.json():
            for bookmaker in event["bookmakers"]:
                for market in bookmaker["markets"]:
                    for outcome in market["outcomes"]:
                        writer.writerow({
                        "scraped_at": now.isoformat(),
                        "sport": SPORT,
                        "event_id": event["id"],
                        "commence_time": event["commence_time"],
                        "home_team": event["home_team"],
                        "away_team": event["away_team"],
                        "bookmaker_key": bookmaker["key"],
                        "bookmaker": bookmaker["title"],
                        "market": market["key"],
                        "outcome": outcome["name"],
                        "price": outcome["price"],
                        })

    print("Saved as:", filename)