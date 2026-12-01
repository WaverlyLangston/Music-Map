"""Optional third stage: LLM adjudication of borderline venue pairs (needs ANTHROPIC_API_KEY).

Only pairs that the rules did not accept and Splink scored 0.50-0.95 (or Splink-accepted but
failing the name-evidence rule) are sent. Each verdict is cached in data/llm_verdicts.jsonl so a
pair is never asked twice, and verdicts are vetted like any other match method.
"""
from __future__ import annotations

import json
import os

import pandas as pd
import requests

from .. import config

MODEL = os.environ.get("MUSICMAP_LLM_MODEL", "claude-sonnet-5-5")
CACHE = config.DATA / "llm_verdicts.jsonl"
PROMPT = """You decide whether two records describe the same physical venue (a place that hosts events) in New York City.
Different businesses often share one building (same address, different names) -- that is NOT a match.
DBA vs legal-entity names (e.g. "MERCURY EAST INC" vs "Mercury Lounge") at the same address usually ARE a match.

Record A: {a}
Record B: {b}

Answer with JSON only: {{"same_place": true|false, "confidence": 0-1, "reason": "<= 20 words"}}"""


def _cached() -> dict:
    if not CACHE.exists():
        return {}
    return {json.loads(l)["key"]: json.loads(l) for l in CACHE.read_text().splitlines() if l.strip()}


def adjudicate(P: pd.DataFrame, R: pd.DataFrame, max_calls: int = 200) -> pd.DataFrame:
    """Returns P with llm_same / llm_conf for borderline rows (others untouched)."""
    if not config.LLM_API_KEY:
        return P.assign(llm_same=pd.Series(index=P.index, dtype=object), llm_conf=float("nan"))
    cache = _cached()
    Rx = R.set_index("unique_id")
    fields = ["source", "name", "alt_name", "address", "phone", "website", "category"]
    todo = P[P["borderline"]].copy()
    calls = 0
    out = {}
    for r in todo.itertuples():
        key = f"{r.uid_l}||{r.uid_r}"
        if key not in cache and calls < max_calls:
            a = {k: Rx.at[r.uid_l, k] for k in fields if pd.notna(Rx.at[r.uid_l, k])}
            b = {k: Rx.at[r.uid_r, k] for k in fields if pd.notna(Rx.at[r.uid_r, k])}
            resp = requests.post("https://api.anthropic.com/v1/messages", timeout=60, headers={
                "x-api-key": config.LLM_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": MODEL, "max_tokens": 150,
                      "messages": [{"role": "user", "content": PROMPT.format(a=json.dumps(a, default=str), b=json.dumps(b, default=str))}]})
            calls += 1
            try:
                txt = resp.json()["content"][0]["text"]
                v = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
            except Exception as e:  # keep going; record the failure
                v = {"same_place": None, "confidence": None, "reason": f"error: {e}"}
            v["key"] = key
            cache[key] = v
            with open(CACHE, "a") as f:
                f.write(json.dumps(v) + "\n")
        v = cache.get(key)
        if v:
            out[r.Index] = (v.get("same_place"), v.get("confidence"))
    P["llm_same"] = pd.Series({i: x[0] for i, x in out.items()}, dtype=object)
    P["llm_conf"] = pd.Series({i: x[1] for i, x in out.items()}, dtype=float)
    return P
