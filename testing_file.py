from requesting_script import get_odds
from data_cleaning import clean_data
import pandas as pd
import strategies as st

# get_odds uses limited free API calls
# get_odds("soccer_epl")


# clean_data("soccer_epl")


import requests
from requesting_script import API_KEY  # żeby nie powielać klucza w kolejnym pliku


def check_quota():
    r = requests.get(
        "https://api.the-odds-api.com/v4/sports/",
        params={"apiKey": API_KEY},
    )
    r.raise_for_status()

    remaining = r.headers.get("x-requests-remaining")
    used = r.headers.get("x-requests-used")
    print(f"Limit API: zostało {remaining}, zużyte {used}")


if __name__ == "__main__":
    # Wklej tutaj ścieżkę (prefiks r"" chroni przed ukośnikami na Windowsie)
    file_path = r"events_scraped/soccer_epl.csv"  # lub .parquet / .json

    # Wybierz odpowiednią funkcję wczytywania:
    df = pd.read_csv(file_path)
    # df = pd.read_parquet(file_path)
    # df = pd.read_json(file_path)

    result = st.detect_positive_ev(df)  # <-- wpisz nazwę swojej funkcji

    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    print(f"\nZnaleziono zakładów +EV: {len(result)}")
    print(result.head(20))