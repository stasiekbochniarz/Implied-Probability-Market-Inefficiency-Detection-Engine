import pandas as pd

def fraction_kelly_ev(df: pd.DataFrame, alpha = 0.5, f_max = 0.05) -> pd.DataFrame:
    # check if there are any +ev bets
    if df is None or df.empty:
        return pd.DataFrame()


    
    # assume df is an output of detect_positive_ev function
    # a to not violate the independence of bets assumption we need to make sure that 
    # we only bet on one outcome per event and make sure that it's the most profitable one
    # we have to check different bookmakers and see which one gives us the best odds for a given bet

    
    cols = [
            'event_id',
            'home_team',
            'away_team',
            'bookmaker_key',
            'outcome',
            'soft_odds',
            'true_prob',
            'ev'
        ]
    ret_df = df[cols].copy()

    def compute_frac(p, odd):
        EV = p * odd - 1
        M = max(0, EV / (odd - 1))
        return alpha * min(f_max, M)

    ret_df['kelly_frac'] = [
        compute_frac(pr, o) for pr, o in zip(ret_df['true_prob'], ret_df['soft_odds'])
    ]


    ret_df = ret_df.sort_values("ev", ascending=False).drop_duplicates(subset=["event_id"], keep="first").reset_index(drop=True)
    return ret_df