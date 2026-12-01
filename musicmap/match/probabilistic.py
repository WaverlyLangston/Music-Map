"""Approach B: Splink (Fellegi-Sunter) probabilistic linkage on the same records."""
from __future__ import annotations

import pandas as pd
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on


def settings() -> SettingsCreator:
    return SettingsCreator(
        link_type="dedupe_only",
        unique_id_column_name="unique_id",
        comparisons=[
            cl.JaroWinklerAtThresholds("name_norm", [0.95, 0.88, 0.75]),
            cl.ExactMatch("bin"),
            cl.ExactMatch("house"),
            cl.JaroWinklerAtThresholds("street_norm", [0.92]),
            cl.ExactMatch("phone"),
            cl.ExactMatch("domain"),
            cl.DistanceInKMAtThresholds("lat", "lon", [0.03, 0.1, 0.3]),
        ],
        blocking_rules_to_generate_predictions=[
            block_on("bin"), block_on("phone"), block_on("domain"),
            block_on("zcta", "name_prefix"),
            block_on("h3_9"),
        ],
        probability_two_random_records_match=0.0005,
        retain_intermediate_calculation_columns=True,
    )


def predict(R: pd.DataFrame, threshold: float = 0.3) -> pd.DataFrame:
    import h3
    df = R.copy()
    df["name_prefix"] = df["name_key"].str[:3]
    df["h3_9"] = [h3.latlng_to_cell(a, b, 9) if pd.notna(a) else None for a, b in zip(df["lat"], df["lon"])]
    for c in ("bin", "phone", "domain", "house"):
        df[c] = df[c].replace("", None)
    keep = ["unique_id", "kind", "source", "name_norm", "bin", "house", "street_norm", "phone", "domain",
            "lat", "lon", "zcta", "name_prefix", "h3_9"]
    db = DuckDBAPI()
    linker = Linker(db.register(df[keep]), settings())
    linker.training.estimate_u_using_random_sampling(max_pairs=2e6)
    for br in (block_on("bin"), block_on("zcta", "name_prefix")):
        linker.training.estimate_parameters_using_expectation_maximisation(br, fix_u_probabilities=True)
    P = linker.inference.predict(threshold_match_probability=threshold).as_pandas_dataframe()
    kinds = dict(zip(df["unique_id"], df["kind"]))
    P = P[[kinds[l] == "lead" or kinds[r] == "lead" for l, r in zip(P["unique_id_l"], P["unique_id_r"])]]
    return P.rename(columns={"unique_id_l": "uid_l", "unique_id_r": "uid_r"})[
        ["uid_l", "uid_r", "match_probability", "match_weight"]]
