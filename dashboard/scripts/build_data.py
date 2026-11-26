#!/usr/bin/env python3
"""Regenerate the dashboard's aggregated data from the cleaned listings.

Run from the repo root:

    python dashboard/scripts/build_data.py

Reads data/processed/cleaned_pf.csv (and the September 2026 comparison
dataset for the drift section) and writes:

    dashboard/js/data.js        window.DASHBOARD_DATA = {...}
    dashboard/data/dashboard.json

Author: Abdlmonem Gad (@men3eeem)
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

DRIFT_URL = (
    "https://huggingface.co/datasets/"
    "elsiddik/egypt-real-estate-prices-compounds-2026/resolve/main/"
    "data/egypt_real_estate_listings_1000.csv"
)

TOP_N_CITIES = 8
TOP_N_PTYPES = 6
MIN_LISTINGS_TOP_COMPOUND = 30
MIN_LISTINGS_EXPLORER = 20
EXPLORER_ROWS = 100
MIN_LISTINGS_ESTIMATE = 15
MIN_DRIFT_THEN = 20
MIN_DRIFT_NOW = 5


def i(x):
    """Round to a plain int for clean JSON."""
    return int(round(float(x)))


def compound_city(frame):
    """Most common city per compound."""
    return (
        frame.dropna(subset=["compound"])
        .groupby("compound")["city"]
        .agg(lambda s: s.mode().iloc[0])
    )


def build(csv_path, drift_path):
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=["price_egp", "area_sqm", "price_per_sqm"])

    out = {
        "n": int(len(df)),
        "median_price": i(df.price_egp.median()),
        "median_ppsm": i(df.price_per_sqm.median()),
        "median_area": i(df.area_sqm.median()),
        "n_compounds": int(df.compound.nunique()),
    }

    # Payment method split
    pm = df.dropna(subset=["payment_method_clean"]).groupby("payment_method_clean")
    out["pm_ppsm"] = {
        k: {"count": int(g.price_per_sqm.count()), "median": i(g.price_per_sqm.median())}
        for k, g in pm
    }

    # Property type share (percent)
    share = df.property_type.value_counts(normalize=True) * 100
    top_ptypes = list(share.head(TOP_N_PTYPES).index)
    out["ptype_share"] = {k: round(float(share[k]), 1) for k in top_ptypes}
    out["ptype_other_share"] = round(float(share.iloc[TOP_N_PTYPES:].sum()), 1)
    out["ptypes"] = top_ptypes

    # Cities: top N by listing count, skipping the catch-all "Other" bucket
    city_counts = df.city.value_counts()
    city_counts = city_counts[city_counts.index != "Other"]
    top_cities = list(city_counts.head(TOP_N_CITIES).index)
    out["top_cities"] = top_cities
    city_stats = {}
    for c in top_cities:
        g = df[df.city == c]
        city_stats[c] = {
            "count": int(len(g)),
            "ppsm": i(g.price_per_sqm.median()),
            "price": i(g.price_egp.median()),
        }
    out["city_stats"] = city_stats

    # Compounds
    comp = df.dropna(subset=["compound"])
    cities_of = compound_city(df)
    grouped = comp.groupby("compound")

    # Most expensive addresses
    rows = []
    for name, g in grouped:
        if len(g) >= MIN_LISTINGS_TOP_COMPOUND:
            rows.append({
                "name": name,
                "city": cities_of[name],
                "count": int(len(g)),
                "ppsm": i(g.price_per_sqm.median()),
            })
    rows.sort(key=lambda r: -r["ppsm"])
    out["top_compounds_ppsm"] = rows[:12]

    # Compound explorer
    rows = []
    for name, g in grouped:
        if len(g) >= MIN_LISTINGS_EXPLORER:
            rows.append({
                "name": name,
                "city": cities_of[name],
                "count": int(len(g)),
                "ppsm": i(g.price_per_sqm.median()),
                "price": float(i(g.price_egp.median())),
            })
    rows.sort(key=lambda r: (-r["count"], r["name"]))
    out["explorer"] = rows[:EXPLORER_ROWS]

    # Filter cube: city x property type x payment method
    cube = {}
    cities = ["ALL"] + top_cities
    ptypes = ["ALL"] + top_ptypes
    pms = ["ALL", "Cash", "Installments"]
    for c in cities:
        for t in ptypes:
            for p in pms:
                g = df
                if c != "ALL":
                    g = g[g.city == c]
                if t != "ALL":
                    g = g[g.property_type == t]
                if p != "ALL":
                    g = g[g.payment_method_clean == p]
                if len(g) == 0:
                    continue
                cube[f"{c}|{t}|{p}"] = {
                    "count": int(len(g)),
                    "price": i(g.price_egp.median()),
                    "ppsm": i(g.price_per_sqm.median()),
                    "area": i(g.area_sqm.median()),
                    "p25": i(g.price_per_sqm.quantile(0.25)),
                    "p75": i(g.price_per_sqm.quantile(0.75)),
                }
    out["cube"] = cube

    # Estimator segments
    est = {}
    for c in top_cities:
        for t in top_ptypes:
            g = df[(df.city == c) & (df.property_type == t)]
            if len(g) < MIN_LISTINGS_ESTIMATE:
                continue
            est[f"{c}|{t}"] = {
                "p25": i(g.price_per_sqm.quantile(0.25)),
                "ppsm": i(g.price_per_sqm.median()),
                "p75": i(g.price_per_sqm.quantile(0.75)),
                "count": int(len(g)),
            }
    out["est"] = est

    # Drift vs the September 2026 comparison dataset.
    # Compound names are matched case-insensitively with whitespace collapsed,
    # because the two datasets spell the same compound slightly differently.
    drift = []
    if drift_path:
        def norm(x):
            return re.sub(r"\s+", " ", str(x)).strip().lower()

        dfn = df.dropna(subset=["compound"]).copy()
        dfn["cn"] = dfn.compound.map(norm)
        now = pd.read_csv(drift_path)
        now = now.dropna(subset=["compoundName", "pricePerSqmEgp"]).copy()
        now["cn"] = now.compoundName.map(norm)

        then_counts = dfn.groupby("cn").size()
        now_counts = now.groupby("cn").size()
        display = dfn.groupby("cn")["compound"].agg(
            lambda s: re.sub(r"\s+", " ", s.mode().iloc[0]).strip())
        for cn in sorted(set(then_counts.index) & set(now_counts.index)):
            if then_counts[cn] < MIN_DRIFT_THEN or now_counts[cn] < MIN_DRIFT_NOW:
                continue
            t = float(dfn[dfn.cn == cn].price_per_sqm.median())
            n_ = float(now[now.cn == cn].pricePerSqmEgp.median())
            drift.append({
                "name": display[cn],
                "then": i(t),
                "now": i(n_),
                "pct": round((n_ - t) / t * 100, 1),
            })
        drift.sort(key=lambda r: -r["pct"])
    out["drift"] = drift
    out["drift_median"] = round(float(np.median([d["pct"] for d in drift])), 1) if drift else None

    # Median area by bedroom count (spare stat)
    ba = df.dropna(subset=["bedrooms_num"])
    ba = ba[(ba.bedrooms_num >= 1) & (ba.bedrooms_num <= 5)]
    out["bed_area"] = {
        str(int(b)): i(g.area_sqm.median()) for b, g in ba.groupby("bedrooms_num")
    }

    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", default="data/processed/cleaned_pf.csv",
                    help="path to cleaned_pf.csv (default: repo path)")
    ap.add_argument("--drift-csv", default=DRIFT_URL,
                    help="September 2026 comparison CSV (path or URL); 'none' to skip")
    ap.add_argument("--out-dir", default="dashboard",
                    help="dashboard folder to write js/data.js and data/dashboard.json into")
    args = ap.parse_args()

    drift = None if args.drift_csv.lower() == "none" else args.drift_csv
    data = build(args.csv, drift)

    out_dir = Path(args.out_dir)
    (out_dir / "js").mkdir(parents=True, exist_ok=True)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)

    payload = json.dumps(data, ensure_ascii=False)
    (out_dir / "js" / "data.js").write_text(
        "// Generated by scripts/build_data.py - do not edit by hand.\n"
        "window.DASHBOARD_DATA = " + payload + ";\n",
        encoding="utf-8",
    )
    (out_dir / "data" / "dashboard.json").write_text(payload + "\n", encoding="utf-8")

    print(f"listings: {data['n']:,}")
    print(f"cube segments: {len(data['cube'])}, estimator pairs: {len(data['est'])}, "
          f"explorer rows: {len(data['explorer'])}, drift compounds: {len(data['drift'])}")
    print(f"wrote {out_dir}/js/data.js and {out_dir}/data/dashboard.json")


if __name__ == "__main__":
    main()
