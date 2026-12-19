from pathlib import Path
import pandas as pd
import requests

from data_cleaning import clean_data
import optimal_bets as ob
from requesting_script import API_KEY, get_odds
import strategies as st

SPORTS_API_URL = "https://api.the-odds-api.com/v4/sports/"
DEFAULT_SPORT = "soccer_epl"
DEFAULT_DATA_PATH = Path("events_scraped") / f"{DEFAULT_SPORT}.csv"
DEFAULT_BANKROLL = 1000.0

DISPLAY_COLS = [
    "home_team",
    "away_team",
    "bookmaker_key",
    "outcome",
    "soft_odds",
    "true_prob",
    "ev",
    "kelly_pct",
    "stake",
]


def configure_display() -> None:
    """Configure pandas console output for readable tables."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)


def check_quota(api_key: str = API_KEY) -> None:
    """Fetch and print remaining/used Odds API request quota."""
    response = requests.get(SPORTS_API_URL, params={"apiKey": api_key}, timeout=15)
    response.raise_for_status()

    remaining = response.headers.get("x-requests-remaining")
    used = response.headers.get("x-requests-used")
    print(f"API quota: {remaining} remaining, {used} used")


def print_arbitrage(df: pd.DataFrame, limit: int = 20) -> None:
    """Print detected arbitrage opportunities if any exist."""
    print("\n=== ARBITRAGE ===")
    arbs = st.detect_arbitrage(df)
    if arbs.empty:
        print("No arbitrage opportunities found.")
        return

    cols = ["home_team", "away_team", "S", "arb_roi_pct", "bookmakers", "odds", "stake_weights"]
    print(arbs[cols].head(limit).to_string(index=False))


def print_positive_ev(df: pd.DataFrame, limit: int = 20) -> pd.DataFrame:
    """Detect and print +EV bets."""
    print("\n=== POSITIVE EV BETS ===")
    ev_bets = st.detect_positive_ev(df)
    print(f"+EV bets found: {len(ev_bets)}")

    if ev_bets.empty:
        print("No +EV bets found.")
    else:
        print(ev_bets.head(limit).to_string(index=False))

    return ev_bets


def print_kelly_stakes(ev_bets: pd.DataFrame, bankroll: float = DEFAULT_BANKROLL) -> None:
    """Compute and display fractional Kelly stake recommendations."""
    print("\n=== OPTIMAL STAKES (KELLY) ===")
    kelly_bets = ob.fraction_kelly_ev(ev_bets)

    if kelly_bets is None or kelly_bets.empty:
        print("No bets to place.")
        return

    kelly_bets = kelly_bets.copy()
    kelly_bets["kelly_pct"] = (kelly_bets["kelly_frac"] * 100).round(2)
    kelly_bets["stake"] = (kelly_bets["kelly_frac"] * bankroll).round(2)

    print(kelly_bets[DISPLAY_COLS].to_string(index=False))

    total_pct = kelly_bets["kelly_frac"].sum() * 100
    total_stake = kelly_bets["stake"].sum()
    print(f"\nBets count: {len(kelly_bets)}")
    print(f"Total exposure: {total_pct:.2f}% ({total_stake:.2f} / {bankroll:.2f})")


def main(
    sport: str = DEFAULT_SPORT,
    data_path: Path = DEFAULT_DATA_PATH,
    bankroll: float = DEFAULT_BANKROLL,
    fetch_odds: bool = False,
    run_cleaning: bool = False,
) -> None:
    """Run quota check, optional scraping/cleaning, and strategy evaluation."""
    configure_display()
    check_quota()

    # Keep scraping and cleaning opt-in to protect free API quota.
    if fetch_odds:
        get_odds(sport)
    if run_cleaning:
        clean_data(sport)

    if not data_path.exists():
        raise FileNotFoundError(f"Odds file not found: {data_path}")

    df = pd.read_csv(data_path)

    # print_arbitrage(df)
    ev_bets = print_positive_ev(df)
    print_kelly_stakes(ev_bets, bankroll=bankroll)


if __name__ == "__main__":
    main()