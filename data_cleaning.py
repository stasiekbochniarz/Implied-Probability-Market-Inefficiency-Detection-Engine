import pandas as pd

def clean_data(SPORT: str = "soccer_epl"):
    path = f"events_scraped/{SPORT}.csv"
    df = pd.read_csv(path)

    df["commence_time"] = pd.to_datetime(df["commence_time"], utc=True)
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], utc=True)

    # filter out rows where the commence_time is earlier than the scraped_at time
    df_clean = df[df["commence_time"] > df["scraped_at"]]

    print(f"Deleted {len(df) - len(df_clean)} rows, {len(df_clean)} remaining")
    df_clean.to_csv(path, index=False)


print("Cleaning soccer_epl data")