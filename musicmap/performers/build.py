"""Step 5-7: reviewed proposals -> the performer dataset (all output tables), DuckDB views.

  python -m musicmap.performers.build

Only proposals Claude judged `correct` (review/performer_labels.csv) are admitted; `wrong` / `unsure` and every
gate failure go to performer_candidates. Event links: displayable events only; anchor / tied-ID / seller-lineup
billing is linked (and must not be judged wrong in review/event_labels.csv); name-only billing is logged as
possible_event in performer_evidence, never linked. Bios: pointers, hashes, lengths, scores only.
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone

import duckdb
import pandas as pd

from .. import window
from .common import DISPLAY, OUT, WORK
from .names import fold

FETCH = OUT / "fetch"
REV = OUT / "review"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
LINKED = ("anchor_link", "platform_id", "supporting_id", "seller_lineup")
STREAM_RANK = {"spotify": 0, "bandcamp": 1, "apple_music": 1, "soundcloud": 2, "youtube": 3, "tidal": 2, "deezer": 2,
               "audiomack": 2, "website": 4, "instagram": 5}


def _read(p, cols):
    return pd.read_csv(p) if p.exists() else pd.DataFrame(columns=cols)


def new_id(used: set) -> str:
    while True:
        i = "pf_" + secrets.token_hex(6)
        if i not in used:
            used.add(i)
            return i


def carry_over(tables: dict, label: str, root=None) -> dict:
    """Add the performers confirmed in earlier windows (confirmed/<window>/): the dataset grows, a new window never
    drops anyone. This window's values win; earlier names, links and events a performer still lacks are added."""
    root = root or OUT / "confirmed"
    keys = {"performers": ["performer_id"], "performer_names": ["performer_id", "name"],
            "performer_links": ["performer_id", "url_norm"], "performer_descriptions": ["performer_id", "hash"],
            "performer_events": ["performer_id", "event_id"]}
    old = [d for d in sorted(root.glob("*"), reverse=True) if d.is_dir() and d.name != label]
    for t, k in keys.items():
        frames = [tables[t]] + [pd.read_parquet(d / f"{t}.parquet") for d in old]
        tables[t] = pd.concat([f for f in frames if len(f)], ignore_index=True).drop_duplicates(k, keep="first")
    P, ev = tables["performers"], tables["performer_events"].groupby("performer_id")
    P["n_events"] = P.performer_id.map(ev.event_id.nunique()).fillna(0).astype(int)
    P["first_seen"], P["last_seen"] = P.performer_id.map(ev.date.min()), P.performer_id.map(ev.date.max())
    D = tables["performer_descriptions"]   # one best and one second-best bio per performer: this window's
    seen = D.duplicated(["performer_id", "reason"]) & D.reason.isin(["best", "second_best"])
    D.loc[seen, "reason"] = "other"
    return tables


def build():
    G = pd.read_parquet(WORK / "gate.parquet")
    G["checks"] = G.checks_json.apply(json.loads)
    eb = pd.read_parquet(WORK / "event_basis.parquet")
    lab = _read(REV / "performer_labels.csv", ["performer_key", "verdict", "display_name", "act_type", "act_basis",
                                               "note", "batch", "reject_links"])
    elab = _read(REV / "event_labels.csv", ["performer_key", "event_id", "verdict", "note", "batch"])
    lab = lab.drop_duplicates("performer_key", keep="last").set_index("performer_key")
    reg_p = OUT / "performer_registry.parquet"
    reg = pd.read_parquet(reg_p) if reg_p.exists() else pd.DataFrame(columns=["performer_key", "url_norm",
                                                                                "performer_id", "first_registered"])
    used = set(reg.performer_id)
    by_url = dict(zip(reg.url_norm, reg.performer_id))
    bf = pd.read_parquet(FETCH / "bio_features.parquet") if (FETCH / "bio_features.parquet").exists() else None
    po_bio = duckdb.connect().execute(
        "select perf_obs_id, source, bio_len, bio_hash from read_parquet('data/events/observations/performers/*.parquet',"
        " union_by_name=true) where bio_hash is not null").df()

    perf, names, links, descs, pev, evid, cands, regrows = [], [], [], [], [], [], [], []
    for r in G.itertuples():
        L = lab.loc[r.performer_key] if r.performer_key in lab.index else None
        verdict = L["verdict"] if L is not None else None
        admitted = bool(r.proposed) and verdict == "correct"
        # every check -> evidence
        for c in r.checks:
            evid.append({"performer_key": r.performer_key, "check": "identity_link", "subject": c["url_norm"],
                         "result": bool(c["identity_ok"]), "detail": json.dumps(
                             {"families": c["families"], "sources": c["sources"],
                              "reciprocal": c["reciprocal_partners"]}), "source": "+".join(c["sources"])})
            evid.append({"performer_key": r.performer_key, "check": "name_on_page", "subject": c["url_norm"],
                         "result": bool(c["name_ok"]), "detail": json.dumps(
                             {"name_on_page": c["name_on_page"], "field": c["name_field"],
                              "page_main_name": c["page_main_name"], "fetch": c["fetch_status"],
                              "parked": c["parked"]}), "source": "fetch"})
        for f in r.failed_checks:
            evid.append({"performer_key": r.performer_key, "check": "gate_fail", "subject": f, "result": False,
                         "detail": None, "source": "gate"})
        if L is not None:
            evid.append({"performer_key": r.performer_key, "check": "claude_review", "subject": verdict,
                         "result": verdict == "correct", "detail": str(L.get("note", ""))[:300],
                         "source": f"claude:{L.get('batch', '')}"})
        if not admitted:
            reason = (f"review:{verdict}: {L.get('note', '')}" if L is not None and r.proposed else
                      "; ".join(r.failed_checks) or "not reviewed")
            cands.append({"performer_key": r.performer_key, "names": json.dumps(list(r.names)),
                          "links_found": json.dumps([{"url_norm": c["url_norm"], "type": c["link_type"],
                                                      "fetch": c["fetch_status"], "name": c["name_match"],
                                                      "families": c["n_families"], "reciprocal": c["reciprocal"]}
                                                     for c in r.checks]),
                          "failed_checks": json.dumps(list(r.failed_checks) + ([f"review_{verdict}"] if L is not None
                                                                               and r.proposed else [])),
                          "closest_to_admission": r.closest_to_admission, "reason": str(reason)[:300]})
            continue
        reject = set(str(L.get("reject_links") or "").split("|")) - {"", "nan"}
        good = [c for c in r.checks if c["url_norm"] in set(r.good_links) and c["url_norm"] not in reject]
        anchors = [c for c in r.checks if c["url_norm"] not in reject and c["fetch_status"] in ("live", "redirected")
                   and c["name_ok"] and not c["shared_with_names"] and not c["parked"]]
        pid = next((by_url[c["url_norm"]] for c in good if c["url_norm"] in by_url), None) or new_id(used)
        # display name: Claude's reviewed styling, else the best streaming / website styling
        styl = sorted(good, key=lambda c: STREAM_RANK.get(c["link_type"], 9))
        dname = L.get("display_name") if isinstance(L.get("display_name"), str) and L.get("display_name") else \
            styl[0]["name_on_page"]
        n_recip = sum(c["reciprocal"] for c in good)
        n_fam2 = sum(c["n_families"] >= 2 for c in good)
        conf = 0.995 if (n_fam2 and n_recip) else (0.99 if n_recip >= 2 or n_fam2 else 0.98)
        e = eb[(eb.performer_key == r.performer_key)]
        # variants stay separate: an observation billed under another name ("X Trio", "X and IGS 7") is not linked
        okn = {fold(c["name_on_page"]) for c in good if c["name_on_page"]} | {fold(dname)}
        e = e.assign(basis=[b if fold(n) in okn else "variant_name" for b, n in zip(e.basis, e.name_raw)])
        el = elab[elab.performer_key == r.performer_key]
        bad_ev = set(el[el.verdict != "correct"].event_id)
        linked = e[e.basis.isin(LINKED) & ~e.event_id.isin(bad_ev)]
        srcs = sorted(set(s for c in good for s in c["sources"]) | set(linked.source))
        home = next((c["home_base"] for c in good if c.get("home_base")), None)
        perf.append({"performer_id": pid, "display_name": dname, "name_norm": fold(dname),
                     "act_type": L.get("act_type"), "act_type_basis": L.get("act_basis"),
                     "home_base": home, "home_base_source": "bandcamp profile" if home else None,
                     "tier": "verified_auto", "confidence": conf, "admitted_at": NOW, "reviewed_by": "claude",
                     "review_note": str(L.get("note", ""))[:200],
                     "first_seen": linked.date.min() if len(linked) else None,
                     "last_seen": linked.date.max() if len(linked) else None,
                     "n_events": int(linked.event_id.nunique()), "n_sources": len(srcs),
                     "performer_key": r.performer_key,
                     "verified_by": "source_agreement" if n_fam2 else "reciprocity",
                     "field_provenance": json.dumps({"display_name": {"tier": "verified_auto",
                                                                      "source": styl[0]["url_norm"]},
                                                     "act_type": {"tier": "verified_auto", "source": "claude_review"},
                                                     "home_base": {"tier": "verified_auto",
                                                                   "source": "bandcamp" if home else None}})})
        seen_names = {dname}
        names.append({"performer_id": pid, "name": dname, "name_norm": fold(dname), "kind": "display",
                      "sources": json.dumps([styl[0]["url_norm"]]), "tier": "verified_auto"})
        for c in good:
            n = c["name_on_page"]
            if n and n not in seen_names:
                seen_names.add(n)
                names.append({"performer_id": pid, "name": n, "name_norm": fold(n), "kind": "stylisation",
                              "sources": json.dumps([c["url_norm"]]), "tier": "verified_auto"})
        for n in r.names:
            if n not in seen_names and fold(n) == fold(dname):
                seen_names.add(n)
                names.append({"performer_id": pid, "name": n, "name_norm": fold(n), "kind": "variant",
                              "sources": json.dumps(sorted(set(e[e.basis.isin(LINKED)].source))),
                              "tier": "verified_auto"})
        for c in anchors:
            is_good = c in good
            links.append({"performer_id": pid, "link_type": c["link_type"], "url": c["final_url"],
                          "url_norm": c["url_norm"], "role": "anchor", "sources": json.dumps(c["sources"]),
                          "n_sources": c["n_families"], "reciprocal": bool(c["reciprocal"]),
                          "fetch_status": c["fetch_status"], "name_on_page": c["name_on_page"],
                          "last_checked": NOW[:10],
                          "verified_by": ("source_agreement" if c["n_families"] >= 2 else
                                          "reciprocity" if c["reciprocal"] else "claude") if is_good else "claude",
                          "tier": "verified_auto"})
            for p_ in c["reciprocal_partners"]:
                if p_["kind"] == "mutual" and p_["type"] != "website" and \
                        p_["link"] not in {x["url_norm"] for x in anchors}:
                    links.append({"performer_id": pid, "link_type": p_["type"], "url": None, "url_norm": p_["link"],
                                  "role": "anchor", "sources": json.dumps(["fetch:" + c["url_norm"]]),
                                  "n_sources": 0, "reciprocal": True, "fetch_status": p_["status"],
                                  "name_on_page": p_["name_on_page"], "last_checked": NOW[:10],
                                  "verified_by": "reciprocity", "tier": "verified_auto"})
            regrows.append({"performer_key": r.performer_key, "url_norm": c["url_norm"], "performer_id": pid,
                            "first_registered": NOW})
        for s in sorted(set(",".join(e.tied_ids.dropna()).split(",")) - {""}):
            links.append({"performer_id": pid, "link_type": s.split(":")[0], "url": None, "url_norm": s,
                          "role": "supporting", "sources": None, "n_sources": None, "reciprocal": False,
                          "fetch_status": None, "name_on_page": None, "last_checked": NOW[:10],
                          "verified_by": "co_occurrence", "tier": "verified_auto"})
        for ev in linked.sort_values(["date", "basis"]).drop_duplicates("event_id").itertuples():
            role = "headliner" if ev.display_position == 0 or ev.role == "headliner" else (
                "support" if ev.role in ("support", "opener") or (ev.display_position or 0) > 0 else "other")
            pev.append({"performer_id": pid, "event_id": ev.event_id, "role": role,
                        "billing_order": None if pd.isna(ev.display_position) else int(ev.display_position),
                        "sources": json.dumps(sorted(set(linked[linked.event_id == ev.event_id].source))),
                        "basis": ev.basis, "date": ev.date})
        for ev in e[~e.basis.isin(LINKED)].drop_duplicates("event_id").itertuples():
            if ev.event_id not in set(linked.event_id):
                evid.append({"performer_key": r.performer_key, "check": "possible_event", "subject": ev.event_id,
                             "result": None, "detail": f"{ev.basis} via {ev.source}", "source": ev.source})
        for ev in e[e.event_id.isin(bad_ev)].drop_duplicates("event_id").itertuples():
            evid.append({"performer_key": r.performer_key, "check": "event_link_rejected", "subject": ev.event_id,
                         "result": False, "detail": "claude event review", "source": "claude"})
        # bios: own site > streaming bio > platform artist page > listing text
        cand_d = []
        if bf is not None:
            for c in anchors:
                for b in bf[(bf.origin == "fetched") & (bf.key == c["url_norm"])].itertuples():
                    trust = 1.0 if c["link_type"] == "website" else 0.85
                    cand_d.append((b, trust, c["url_norm"]))
            pk_obs = set(e.perf_obs_id.str.split("#").str[0])
            for b in bf[(bf.origin == "listing") & bf.key.isin(pk_obs)].itertuples():
                cand_d.append((b, 0.5, b.key))
        scored = []
        for b, trust, ref in cand_d:
            q = 0.35 * trust + 0.25 * min(b.length / 800, 1) + 0.15 * b.mentions_name + 0.1 * b.first_person_or_bio \
                - 0.25 * b.cookie_or_nav - 0.15 * b.truncated - 0.2 * (b.repeat_keys > 2) - 0.3 * (b.length < 80)
            scored.append((round(q, 3), b, ref))
        scored.sort(key=lambda x: -x[0])
        picked, hashes = [], set()
        for q, b, ref in scored:
            if b.hash in hashes:
                continue
            hashes.add(b.hash)
            picked.append((q, b, ref))
        for i, (q, b, ref) in enumerate(picked):
            descs.append({"performer_id": pid, "source": b.source, "obs_id": b.key if b.origin == "listing" else None,
                          "url": ref if b.origin == "fetched" else None, "field": b.field, "length": int(b.length),
                          "hash": b.hash, "quality_score": q,
                          "reason": "best" if i == 0 else ("second_best" if i == 1 else "other"),
                          "private_path": "Music-Map-private/" + ("events/bios" if b.origin == "listing" else
                                                                  "performers/bios")})
        if not picked:
            for b in po_bio[po_bio.perf_obs_id.isin(set(e.perf_obs_id))].drop_duplicates("bio_hash").itertuples():
                descs.append({"performer_id": pid, "source": b.source, "obs_id": b.perf_obs_id, "url": None,
                              "field": "listing_bio", "length": int(b.bio_len), "hash": b.bio_hash,
                              "quality_score": None, "reason": "unscored listing bio",
                              "private_path": "Music-Map-private/events/bios"})
    OUT.mkdir(parents=True, exist_ok=True)
    P = pd.DataFrame(perf)
    out = {"performers": P, "performer_names": pd.DataFrame(names), "performer_links": pd.DataFrame(links),
           "performer_descriptions": pd.DataFrame(descs), "performer_events": pd.DataFrame(pev),
           "performer_evidence": pd.DataFrame(evid), "performer_candidates": pd.DataFrame(cands)}
    R = pd.concat([reg, pd.DataFrame(regrows)]).drop_duplicates(["url_norm", "performer_key"], keep="first") \
        if regrows else reg
    out["performer_registry"] = R
    snap = OUT / "confirmed" / window.label()
    snap.mkdir(parents=True, exist_ok=True)
    for k in ("performers", "performer_names", "performer_links", "performer_descriptions", "performer_events"):
        out[k].to_parquet(snap / f"{k}.parquet", index=False)
    print(f"confirmed in {window.label()}: {len(P)}")
    out = carry_over(out, window.label())
    for k, v in out.items():
        v.to_parquet(OUT / f"{k}.parquet", index=False)
        print(f"{k}: {len(v)}")
    db()
    return out


def db():
    p = OUT / "performers.duckdb"
    if p.exists():
        p.unlink()
    c = duckdb.connect(str(p))
    for t in ("performers", "performer_names", "performer_links", "performer_descriptions", "performer_events",
              "performer_evidence", "performer_candidates", "performer_registry"):
        c.execute(f"create table {t} as select * from '{OUT}/{t}.parquet'")
    c.execute(f"create table event_display as select * from '{DISPLAY}/event_display.parquet' where displayable")
    c.execute("""create view performer_profile as
        select p.performer_id, p.display_name, p.act_type, p.home_base, p.tier, p.confidence, p.n_events,
               p.first_seen, p.last_seen,
               (select string_agg(n.name, ' | ') from performer_names n where n.performer_id = p.performer_id) names,
               (select string_agg(l.link_type || ':' || l.url_norm, ' | ') from performer_links l
                 where l.performer_id = p.performer_id and l.role = 'anchor') anchor_links,
               (select count(*) from performer_events e where e.performer_id = p.performer_id
                  and cast(e.date as date) < current_date) past_events,
               (select count(*) from performer_events e where e.performer_id = p.performer_id
                  and cast(e.date as date) >= current_date) upcoming_events
        from performers p""")
    c.execute("""create view performer_schedule as
        select e.performer_id, p.display_name, e.event_id, cast(e.date as date) as date, e.role, e.billing_order,
               d.name event_name, d.venue_name, d.start, d.ticket_url,
               case when cast(e.date as date) < current_date then 'past' else 'upcoming' end as when_
        from performer_events e join performers p using(performer_id) join event_display d using(event_id)""")
    c.close()


if __name__ == "__main__":
    build()
