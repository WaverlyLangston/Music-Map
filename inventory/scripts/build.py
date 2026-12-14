import json, os, sys, re, glob
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify import classify, decide, render_signals, merge, CAL, SELLER

REPO = os.environ.get("MUSICMAP_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
D = f"{REPO}/data/venuesites"
r = pd.read_csv(f"{D}/phase2_rank.csv")
cfg = {os.path.basename(x)[:-5] for x in glob.glob(f"{REPO}/config/venuesites/v_*.yaml")}
r = r[~r.venue_key.isin(cfg)].sort_values("phase2_rank")
R = pd.read_csv(f"{D}/registry.csv")
names_norm = r.venue_name.str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.replace(r"\b(inc|llc|corp|nyc|the)\b", "", regex=True).str.split().str.join(" ")
dupe = names_norm.map(names_norm.value_counts()) > 1
rows = []
for (_, v), dp in zip(r.iterrows(), dupe):
    d = None
    for pd_ in (f"{D}/probes", f"{REPO}/inventory/probe_out/probes"):
        f = f"{pd_}/{v.venue_key}.json"
        if os.path.exists(f):
            d = json.load(open(f))
    rf = f"{REPO}/inventory/render_out/{v.venue_key}.json"
    rd = json.load(open(rf)) if os.path.exists(rf) else None
    c = classify(d or {"pages": []})
    c = merge(c, render_signals(rd) if rd else None)
    plat, coll, need, conf, note = decide(c)
    if plat.startswith("undetermined"):
        ptype = "undetermined"
    elif plat == "no website found":
        ptype = "no website in registry"
    elif plat.startswith("custom site"):
        ptype = "custom site"
    elif plat.endswith("(seller)"):
        ptype = "ticket seller page (own site has no known calendar platform)"
    else:
        ptype = "calendar platform on own site"
    if dp:
        note = (note + "; " if note else "") + "name matches another ranked venue (possible duplicate)"
    own = c.get("own_hosts") or []
    if not own and rd:
        own = sorted({re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*", r"\1", p.get("url") or "")) for p in rd.get("pages") or []})
    rows.append({
        "phase2_rank": v.phase2_rank, "venue_key": v.venue_key, "venue_name": v.venue_name,
        "website": ", ".join(own), "calendar_url": c.get("cal_url") or "",
        "platform": plat, "platform_type": ptype,
        "existing_collector": "yes" if coll else ("n/a" if ptype in ("undetermined", "no website in registry") else "no"),
        "collector": coll, "needs": need, "confidence": conf,
        "other_sellers": "; ".join(c["sellers"].values()),
        "site_builder": ", ".join(c["builders"]),
        "evidence": " | ".join(c["evidence"][s] for s in c["signals"])[:600],
        "note": note,
        "earlier_tag": f"{v.group}:{v.collector}" if isinstance(v.group, str) else "",
        "earlier_probe": "yes" if v.probed else "no (probed 2026-12-14)",
        "rendered": c.get("rendered", ""),
    })
out = pd.DataFrame(rows)
out.to_csv(os.path.join(REPO, "inventory", "venue_platform_inventory.csv"), index=False)
print(len(out)); print(out.platform_type.value_counts().to_string()); print(out.existing_collector.value_counts().to_string())
print(out.platform.value_counts().to_string())
