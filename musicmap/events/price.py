"""Price text -> numbers, and the price comparison rule (rules register: P1-P3, docs/rules.md).

Sources often give prices only as text ("$45-55", "$20 adv / $25 door", "Free", "$15+"). The text is turned into
numbers once, at collection (`schema.build`), so later stages compare numbers with numbers and nothing is lost.

- `parse("$45-55")` -> {"min": 45.0, "max": 55.0}; a hyphen or dash between two amounts is a range (inclusive).
- `parse("$15+")` -> {"min": 15.0, "max": None, "plus": True}.
- `parse("Free")`, "no cover", "$0" -> {"min": 0.0, "max": 0.0, "free": True}.
- adv/door wording is kept as extra keys ("adv", "door"); min/max still cover both.
- `covers(a, b)`: two prices agree when they are equal (within $1) or one is a range that includes the other
  (inclusive); the agreed display is the wider one.
"""
from __future__ import annotations

import re

NUM = r"(\d{1,4}(?:\.\d\d?(?!\d))?)"
AMOUNT_RX = re.compile(r"\$\s?" + NUM + r"|(?<![\d.])" + NUM + r"(?=\s*(?:usd|dollars|adv|advance|door|dos)\b)", re.I)
RANGE_RX = re.compile(r"\$?\s?" + NUM + r"\s*(?:-|–|—|to)\s*\$?\s?" + NUM, re.I)
FREE_RX = re.compile(r"\bfree\b|\bno cover\b|\bno charge\b", re.I)


def _f(x):
    return float(x) if x is not None else None


def parse(text) -> dict | None:
    """Price text -> {"min", "max", "free"?, "plus"?, "adv"?, "door"?} or None when no price is stated."""
    if not isinstance(text, str) or not text.strip():
        return None
    s = re.sub(r"(?<=\$)(\d)o(?=\D|$)", r"\g<1>0", text.strip().lower())       # "$2O suggested": a letter O typed for zero (Barbès)
    amounts = [float(a or b) for a, b in AMOUNT_RX.findall(s)]
    rng = RANGE_RX.search(s)
    if rng and (s.lstrip().startswith("$") or "$" in s[:rng.end()]):
        lo, hi = sorted((float(rng.group(1)), float(rng.group(2))))
        amounts += [lo, hi]
    if re.fullmatch(r"\$?\s?" + NUM + r"\s*-\s*" + NUM, s):   # "45-55" without $
        a, b = re.findall(NUM, s)
        amounts += sorted((float(a), float(b)))
    out: dict = {}
    if FREE_RX.search(s) and not [a for a in amounts if a > 0]:
        return {"min": 0.0, "max": 0.0, "free": True}
    if not amounts:
        if re.fullmatch(r"\d{1,4}(\.\d\d)?", s):   # bare number
            v = float(s)
            return {"min": 0.0, "max": 0.0, "free": True} if v == 0 else {"min": v, "max": v}
        return None
    adv = re.search(r"\$?\s?" + NUM + r"\s*(?:adv|advance|pre-?sale|online)", s)
    if not adv:     # 'early bird' is the advance price only when no price is labelled advance/online
        adv = re.search(r"\$?\s?" + NUM + r"\s*early[- ]bird", s)
    door = re.search(r"\$?\s?" + NUM + r"\s*(?:door|dos|at (?:the )?door)", s)
    if adv:
        out["adv"] = float(adv.group(1))
    if door:
        out["door"] = float(door.group(1))
    out["min"], out["max"] = min(amounts), max(amounts)
    if re.search(r"\d\s*\+(?!\s*\d)", s) and len(set(amounts)) == 1 and not re.search(r"\b(18|21)\s*\+", s):
        out["plus"], out["max"] = True, None
    if out["min"] == 0 and (out["max"] or 0) == 0:
        out["free"] = True
    if FREE_RX.search(s) and out["min"] > 0:
        out["min"] = 0.0    # "free before 10, $10 after"
    return out


def fill(min_, max_, free, text, source=None):
    """Numeric fields from the text when the source gave none. Returns (min, max, free)."""
    def have(x):
        try:
            return x is not None and bool(x == x)
        except TypeError:   # pd.NA
            return False
    free_ = free if have(free) else None
    if have(min_) or have(max_) or free_:
        return min_, max_, free_
    p = parse(text)
    if p and source == "resident_advisor" and not p.get("max") and not FREE_RX.search(str(text)):
        p = None    # RA's "0" / "$0" means the price is not set, not free
    if not p:
        return min_, max_, free_
    return p.get("min"), p.get("max"), bool(p.get("free")) or None


def covers(a: tuple, b: tuple, tol: float = 1.0) -> tuple | None:
    """a, b = (min, max). Equal within tol, or one range includes the other (inclusive) -> the wider (min, max);
    otherwise None (a disagreement)."""
    a0, a1 = a[0], (a[1] if a[1] is not None else a[0])
    b0, b1 = b[0], (b[1] if b[1] is not None else b[0])
    if abs(a0 - b0) <= tol and abs(a1 - b1) <= tol:
        return (a0, a1)
    if a0 - tol <= b0 and b1 <= a1 + tol:
        return (a0, a1)
    if b0 - tol <= a0 and a1 <= b1 + tol:
        return (b0, b1)
    return None


def money(x: float) -> str:
    return f"${x:.0f}" if abs(x - round(x)) < 0.005 else f"${x:.2f}"


def display(mn: float, mx: float | None, free: bool = False, plus: bool = False) -> str:
    if free or (mn == 0 and (mx or 0) == 0):
        return "Free"
    if plus or mx is None:
        return money(mn) + ("+" if plus else "")
    if abs(mn - mx) < 0.5:
        return money(mn)
    lo = "Free" if mn == 0 else money(mn)
    return f"{lo}–{money(mx).lstrip('$')}" if mn > 0 else f"{lo}–{money(mx)}"


def backfill(obs_dir=None) -> dict:
    """Apply `fill` to event observations already on disk (idempotent). Returns {file: rows filled}."""
    from pathlib import Path

    import pandas as pd
    d = Path(obs_dir) if obs_dir else Path(__file__).resolve().parents[2] / "data/events/observations/events"
    out = {}
    for f in sorted(d.glob("*.parquet")):
        df = pd.read_parquet(f)
        if "price_text" not in df.columns or not len(df):
            continue
        before = df["price_min"].notna() | df["price_max"].notna() | df["free"].fillna(False).astype(bool)
        res = [fill(a, b, c, t, src) for a, b, c, t, src in zip(df["price_min"], df["price_max"], df["free"], df["price_text"],
                                                          df["source"])]
        df["price_min"] = pd.array([r[0] for r in res], dtype="Float64").astype("float64")
        df["price_max"] = pd.array([r[1] for r in res], dtype="Float64").astype("float64")
        df["free"] = pd.array([None if r[2] is None else bool(r[2]) for r in res], dtype="boolean")
        if "currency" in df.columns:
            df.loc[df["price_min"].notna() & df["currency"].isna(), "currency"] = "USD"
        after = df["price_min"].notna() | df["price_max"].notna() | df["free"].fillna(False).astype(bool)
        n = int((after & ~before).sum())
        if n:
            df.to_parquet(f, index=False)
            out[f.name] = n
    return out


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["backfill"]:
        print(backfill())
