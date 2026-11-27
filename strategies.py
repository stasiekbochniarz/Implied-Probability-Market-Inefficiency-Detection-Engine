import numpy as np
import pandas as pd
import devigging as dv

def detect_arbitrage(df: pd.DataFrame) -> pd.DataFrame:
    # Exclude betting exchanges (e.g., Betfair, Matchbook) from arbitrage execution:
    # API snapshots capture top-of-book outlier orders (e.g., odds of 100.0–1000.0) with negligible
    # matching liquidity ("ghost liquidity") and omit exchange commission, creating phantom surebets.
    exchanges = ['betfair_ex_eu', 'matchbook', 'smarkets']
    df_books = df[~df['bookmaker_key'].isin(exchanges)].copy()

    # 1. Extract the highest available decimal odds for each of the 3 outcomes per event
    idx_max = df_books.groupby(['event_id', 'outcome'])['price'].idxmax()
    best_odds = df_books.loc[idx_max].copy()
    best_odds['inv_prob'] = 1.0 / best_odds['price']

    # 2. Aggregate outcomes per event and compute the sum of inverse best odds (S)
    arbs = best_odds.groupby(['event_id', 'home_team', 'away_team']).agg(
        S=('inv_prob', 'sum'),
        legs=('outcome', list),
        bookmakers=('bookmaker_key', list),
        odds=('price', list)
    ).reset_index()

    # 3. Filter for arbitrage opportunities (S < 1) and compute guaranteed ROI and stake weights
    arbs = arbs[arbs['S'] < 1.0].copy()
    arbs['arb_roi_pct'] = ((1.0 / arbs['S']) - 1.0) * 100.0
    arbs['stake_weights'] = arbs.apply(
        lambda row: [round((1.0 / o) / row['S'], 4) for o in row['odds']],
        axis=1
    )
    arbs = arbs.sort_values(by='arb_roi_pct', ascending=False).reset_index(drop=True)

    # 4. Print summary report
    """
    if arbs.empty:
        print("No arbitrage opportunities found in the dataset.")
    else:
        print(f"Arbitrage opportunities found: {len(arbs)}\n")
        for _, row in arbs.iterrows():
            print(f"MATCH: {row['home_team']} vs {row['away_team']} | S = {row['S']:.4f} | ROI = +{row['arb_roi_pct']:.2f}%")
            for outcome, bookie, price, weight in zip(row['legs'], row['bookmakers'], row['odds'], row['stake_weights']):
                print(f"  -> {outcome:<20} | Bookmaker: {bookie:<16} | Odds: {price:<6.2f} | Weight: {weight*100:.2f}%")
            print("-" * 75)
    """

    return arbs



# helping function to prepare ordered vectors of outcomes and odds for devigging
# require_valid_overround is just to filter out potential invalid markets for shins method
def prepare_ordered_vectors(df: pd.DataFrame, require_valid_overround: bool = True) -> pd.DataFrame:
    """
    Deduplicates odds, enforces strict [home, draw, away] ordering,
    and aggregates outcomes and prices into 3-element lists per (event_id, bookmaker_key).
    """
    # 1. Remove duplicate snapshots per bookmaker & outcome
    clean_df = df.drop_duplicates(subset=['event_id', 'bookmaker_key', 'outcome'], keep='last').copy()

    # 2. Enforce strict [home, draw, away] order (0 = home, 1 = draw, 2 = away)
    clean_df['_order'] = np.select(
        [
            clean_df['outcome'] == clean_df['home_team'],
            clean_df['outcome'].str.lower() == 'draw',
            clean_df['outcome'] == clean_df['away_team']
        ],
        [0, 1, 2],
        default=99
    )
    clean_df = clean_df[clean_df['_order'] != 99].sort_values(['event_id', 'bookmaker_key', '_order'])

    # 3. Group into ordered 3-element vectors
    grouped_df = clean_df.groupby(['event_id', 'bookmaker_key'], as_index=False).agg(
        home_team=('home_team', 'first'),
        away_team=('away_team', 'first'),
        outcomes=('outcome', list),
        odds=('price', list)
    )

    # 4. Keep only complete 3-way markets
    grouped_df = grouped_df[grouped_df['odds'].str.len() == 3].copy()

    # Optional sanity check (used for sharp benchmarks before Shin devigging)
    if require_valid_overround:
        grouped_df = grouped_df[
            grouped_df['odds'].apply(lambda x: 1.0 < sum(1.0 / o for o in x) <= 1.05)
        ].copy()

    return grouped_df


# min_ev is the minimum expected value threshold we acceptfor +EV bets (e.g., 0.015 = 1.5% edge)
def detect_positive_ev(df: pd.DataFrame, min_ev: float = 0.015) -> pd.DataFrame:

    sharp_books = ['pinnacle', 'betfair_ex_eu', 'betfair_ex_us']
    exchanges = ['betfair_ex_eu', 'betfair_ex_us', 'matchbook', 'smarkets']  

    # 1. Prepare ordered [home, draw, away] vectors for both sharp and soft books
    sharp_raw = df[df['bookmaker_key'].isin(sharp_books)]
    soft_raw = df[~df['bookmaker_key'].isin(sharp_books + exchanges)]

    sharp_df = prepare_ordered_vectors(sharp_raw, require_valid_overround=True)
    soft_df = prepare_ordered_vectors(soft_raw, require_valid_overround=False)

    if sharp_df.empty or soft_df.empty:
        return pd.DataFrame()

    # 2. Compute fair (no-vig) probablities for sharp books using Shin's method
    sharp_df['true_probabilities'] = sharp_df['odds'].apply(
    lambda x: dv.shins_method(np.asarray(x, dtype=float))
    )

    # The last column of the dataframe is the fair probabilities for each outcome 
    # ordered by hometeam win, draw and away team win.


    # 3. Set an order for sharp books pinnaccle, betfair_ex_eu, betfair_ex_us
    sharp_df['bookmaker_key'] = pd.Categorical(
    sharp_df['bookmaker_key'],
    categories=sharp_books,  # ['pinnacle', 'betfair_ex_eu', 'betfair_ex_us']
    ordered=True
    )

    best_sharp_df = (
    sharp_df.sort_values('bookmaker_key')
    .drop_duplicates(subset='event_id', keep='first'))

    # 4. Create a clean dataframe with only the best sharp book for each event
    sharp_clean = best_sharp_df[['event_id', 'bookmaker_key', 'true_probabilities']].rename(
        columns={'bookmaker_key': 'sharp_book'}
    )

    # 5. Merge the soft book dataframe with the clean sharp book dataframe to create a combined dataframe
    ev_table = pd.merge(
        soft_df[['event_id', 'home_team', 'away_team', 'bookmaker_key', 'outcomes', 'odds']],
        sharp_clean,
        on='event_id',
        how='inner'
    )


    # 6. Compute the expected value (EV) for each outcome in the soft book using the fair probabilities from the sharp book
    ev_table['ev'] = ev_table.apply(
        lambda row: [round((row['true_probabilities'][i] * row['odds'][i]) - 1.0, 4) for i in range(3)],
        axis=1
    )

    # 7. Explode vectors into individual bets, filter +EV opportunities, and return clean results
    bets_df = ev_table.explode(['outcomes', 'odds', 'true_probabilities', 'ev']).rename(
        columns={
            'outcomes': 'outcome',
            'odds': 'soft_odds',
            'true_probabilities': 'true_prob'
        }
    )

    # Ensure numeric types after explode()
    bets_df['soft_odds'] = bets_df['soft_odds'].astype(float)
    bets_df['true_prob'] = bets_df['true_prob'].astype(float)
    bets_df['ev'] = bets_df['ev'].astype(float)

    # Filter only +EV bets (O * p > 1+epsilon, i.e., ev > min_ev) and sort from highest edge
    positive_ev_df = (
        bets_df[bets_df['ev'] >= min_ev]
        .sort_values(by='ev', ascending=False)
        .reset_index(drop=True)
    )

    # Select and order final output columns
    output_cols = [
        'event_id',
        'home_team',
        'away_team',
        'bookmaker_key',
        'sharp_book',
        'outcome',
        'soft_odds',
        'true_prob',
        'ev'
    ]

    return positive_ev_df[output_cols]
