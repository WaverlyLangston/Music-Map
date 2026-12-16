"""Print every in-window show in a folder of side observations (latest run per venue), one line each."""
import sys
from pathlib import Path

import pandas as pd

for p in sorted(Path(sys.argv[1]).glob("v_*.parquet")):
    df = pd.read_parquet(p)
    if df.empty:
        print(f"== {p.stem}: no rows")
        continue
    df = df[df.run_id == df.sort_values("fetched_at").run_id.iloc[-1]]
    w = df[df.in_window == True].sort_values(["date", "start_local"])  # noqa: E712
    print(f"== {p.stem}: {len(w)} in window of {len(df)} (dates {str(df.date.min())[:10]}..{str(df.date.max())[:10]})")
    for _, r in w.iterrows():
        print(" | ".join(str(r.get(k)) for k in ("date", "start_local", "event_name", "performers", "price_min",
                                                 "price_max", "free", "ticket_url", "event_url", "status")))
