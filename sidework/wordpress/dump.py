"""Print the in-window shows a collect run produced, one line each, for a quick check against the live page."""
import sys

import pandas as pd

for vid in sys.argv[1:]:
    try:
        df = pd.read_parquet(f"data/venuesites/observations/{vid}.parquet")
    except Exception as e:  # noqa: BLE001
        print(vid, "no output", e)
        continue
    df = df[df.in_window == True].sort_values(["date", "start_local"])  # noqa: E712
    print(f"== {vid}: {len(df)} in window")
    for _, r in df.iterrows():
        print(" | ".join(str(r.get(k)) for k in ("date", "start_local", "event_name", "performers", "price_min",
                                                 "price_max", "free", "ticket_url", "event_url")))
