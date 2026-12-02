"""Stage 5: blocking + Fellegi-Sunter scoring with Splink (DuckDB backend).

Training: u by random sampling, m seeded from deterministic key links (pairwise labels), then EM on
two blocking passes. Prediction keeps pairs with match_probability >= 0.01 for the rules stage.
Stop-listed phones/sites (shared keys) are blanked so they neither block nor score.
"""
from __future__ import annotations

import json

import jellyfish
import pandas as pd
import splink.comparison_library as cl
import splink.comparison_level_library as cll
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

from .keys import load_places
from .prep import WORK


def _phon(s):
    s = (s or "").replace(" ", "")
    return jellyfish.metaphone(s)[:6] if s else None


def build_input() -> pd.DataFrame:
    p = load_places()
    stop = set(pd.read_csv(WORK / "stop_keys.csv", header=None)[0]) if (WORK / "stop_keys.csv").exists() else set()
    df = pd.DataFrame({
        "unique_id": p["obs_id"],
        "source": p["source"],
        "name_n": p["name_n"].replace("", None),
        "core": p["core"].replace("", None),
        "first_tok": p["first_tok"],
        "name_ph": p["core"].map(_phon),
        "cat4": p["name_n"].fillna("").str.replace(" ", "").str[:4].replace("", None),
        "bin": p["bin_n"], "bbl": p["bbl_n"],
        "addr_key": p["addr_key"], "hn": p["hn"].replace("", None), "street": p["street_n"].replace("", None),
        "lat": p["lat_n"], "lon": p["lon_n"], "gh7": p["gh7"], "gh6": p["gh6"],
        "phone": p["phone_n"].where(~("phone:" + p["phone_n"].fillna("")).isin(stop)),
        "site": p["site"].where(~("site:" + p["site"].fillna("")).isin(stop)),
        "zip": p["zip_n"],
    })
    df = df[df["name_n"].notna()].reset_index(drop=True)
    return df


DIST = "(6371000*2*asin(sqrt(pow(sin(radians(lat_r-lat_l)/2),2)+cos(radians(lat_l))*cos(radians(lat_r))*pow(sin(radians(lon_r-lon_l)/2),2))))"


def settings():
    name = cl.CustomComparison(
        comparison_description="name",
        comparison_levels=[
            cll.NullLevel("name_n"),
            cll.ExactMatchLevel("name_n").configure(tf_adjustment_column="name_n", tf_adjustment_weight=1.0),
            cll.ExactMatchLevel("core").configure(tf_adjustment_column="core", tf_adjustment_weight=1.0),
            cll.CustomLevel("jaro_winkler_similarity(core_l, core_r) >= 0.93", "core JW>=.93"),
            cll.CustomLevel("(length(core_l)>=4 and length(core_r)>=4 and (contains(core_r, core_l) or "
                            "contains(core_l, core_r))) or jaro_winkler_similarity(name_n_l, name_n_r) >= 0.9",
                            "containment / name JW>=.9"),
            cll.CustomLevel("jaro_winkler_similarity(name_n_l, name_n_r) >= 0.78", "name JW>=.78"),
            cll.ElseLevel(),
        ])
    # one ordinal location comparison (BIN, address, BBL, distance, ZIP) so that correlated
    # location evidence is counted once (Fellegi-Sunter assumes independent comparisons)
    loc = cl.CustomComparison(
        comparison_description="location",
        comparison_levels=[
            cll.CustomLevel("(lat_l is null or lat_r is null) and (bin_l is null or bin_r is null) and "
                            "(addr_key_l is null or addr_key_r is null) and (zip_l is null or zip_r is null)",
                            "null").configure(is_null_level=True),
            cll.CustomLevel("bin_l = bin_r or addr_key_l = addr_key_r", "same BIN or address"),
            cll.CustomLevel(f"bbl_l = bbl_r or {DIST} < 30 or (hn_l = hn_r and "
                            "jaro_winkler_similarity(street_l, street_r) >= 0.88)", "same BBL / <30m / addr~"),
            cll.CustomLevel(f"{DIST} < 100", "<100m"),
            cll.CustomLevel(f"{DIST} < 300", "<300m"),
            cll.CustomLevel(f"{DIST} < 1500 or (lat_l is null or lat_r is null) and zip_l = zip_r",
                            "<1.5km or same ZIP (no coords)"),
            cll.ElseLevel(),
        ])
    return SettingsCreator(
        link_type="dedupe_only",
        unique_id_column_name="unique_id",
        probability_two_random_records_match=1 / 20000,
        comparisons=[
            name, loc,
            cl.ExactMatch("phone").configure(term_frequency_adjustments=True),
            cl.ExactMatch("site").configure(term_frequency_adjustments=True),
        ],
        blocking_rules_to_generate_predictions=[
            block_on("bin"),
            block_on("bbl"),
            block_on("gh7", "first_tok"),
            block_on("gh6", "name_ph"),
            block_on("phone"),
            block_on("site"),
            block_on("zip", "name_ph"),
            block_on("addr_key"),
            block_on("gh7", "cat4"),
        ],
        retain_intermediate_calculation_columns=False,
        additional_columns_to_retain=["source"],
    )


def run(threshold: float = 0.01):
    df = build_input()
    print("splink input", len(df))
    db = DuckDBAPI()
    sdf = db.register(df, table_name="recs_input")
    linker = Linker(sdf, settings())
    linker.training.estimate_u_using_random_sampling(max_pairs=4e6, seed=7)
    # seed m from deterministic links (pairwise labels)
    e = pd.read_parquet(WORK / "key_edges.parquet")
    ids = set(df["unique_id"])
    lab = e[e["l"].isin(ids) & e["r"].isin(ids)].rename(columns={"l": "unique_id_l", "r": "unique_id_r"})
    lab = lab[["unique_id_l", "unique_id_r"]].assign(source_dataset_l="__splink__input_table_0",
                                                     source_dataset_r="__splink__input_table_0")
    try:
        lt = db.register(lab, table_name="labels")
        linker.training.estimate_m_from_pairwise_labels(lt)
        print("m seeded from", len(lab), "key links")
    except Exception as ex:                         # fall back to EM only
        print("pairwise-label seeding failed:", ex)
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("bin"), fix_u_probabilities=True)
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("gh7", "first_tok"),
                                                                       fix_u_probabilities=True)
    linker.misc.save_model_to_json(str(WORK / "splink_model.json"), overwrite=True)
    pred = linker.inference.predict(threshold_match_probability=threshold)
    out = pred.as_pandas_dataframe()
    keep = [c for c in out.columns if c in ("unique_id_l", "unique_id_r", "match_weight", "match_probability",
                                           "source_l", "source_r") or c.startswith("gamma_")]
    out = out[keep]
    out.to_parquet(WORK / "splink_pairs.parquet", index=False)
    print("predicted pairs >=", threshold, len(out))
    print(out["match_probability"].describe().to_string())
    return out


if __name__ == "__main__":
    run()
