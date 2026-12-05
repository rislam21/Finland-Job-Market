"""
Finland job vacancies & jobseekers by region and occupation
Source: KEHA Centre, Employment Service Statistics, via Statistics Finland StatFin (PxWeb API)
Table 12tu: "Jobseekers and vacancies by occupation in each province during the month"

Free, no API key.  pip install -r requirements.txt

Usage:
    python scripts/finland_vacancies.py              # data + charts
    python scripts/finland_vacancies.py --no-charts  # data only (used by GitHub Actions)

Outputs:
    data/vacancies_region_monthly.csv      - every region, every month since 2009 (totals)
    data/vacancies_region_occupation.csv   - region x occupation, last N months,
                                             with vacancies AND jobseekers
    data/last_updated.csv                  - timestamp + latest month (for the dashboard)
    charts/*.png                           - quick-look charts
"""

import argparse
import itertools
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/tyonv/12tu.px"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHARTS = ROOT / "charts"

LAST_N_MONTHS = 24      # 24 so the dashboard can compare with the same month last year
FOCUS_REGION = "MK02"   # Southwest Finland (Turku); MK01 = Uusimaa

CONTENT = {"AVPAIKATYHT": "vacancies", "HAKIJAYHT": "jobseekers"}

# ISCO-08 codes for data / AI / software roles
DATA_AI_CODES = {
    "2120": "Statisticians & mathematicians",
    "2511": "Systems analysts",
    "2512": "Software developers",
    "2513": "Web & multimedia developers",
    "2514": "Applications programmers",
    "2519": "Software & app developers n.e.c.",
    "2521": "Database designers & admins",
    "2529": "Database & network prof. n.e.c.",
}

ISCO_MAJOR = {
    "0": "Armed forces", "1": "Managers", "2": "Professionals",
    "3": "Technicians & associate professionals", "4": "Clerical support workers",
    "5": "Service & sales workers", "6": "Agricultural & forestry workers",
    "7": "Craft & trades workers", "8": "Plant & machine operators",
    "9": "Elementary occupations",
}


# ---------------------------------------------------------------- API helpers
def get_metadata(url=URL):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()["variables"]


def find_vars(variables):
    """Identify variables by their values, so the script works whatever the
    variable codes are called."""
    roles = {}
    for v in variables:
        vals = v["values"]
        if "AVPAIKATYHT" in vals:
            roles["content"] = v
        elif all(re.fullmatch(r"\d{4}M\d{2}", x) for x in vals):
            roles["month"] = v
        elif "MK01" in vals:
            roles["region"] = v
        elif any(re.fullmatch(r"\d{4}", x) for x in vals):
            roles["occupation"] = v
        else:
            roles["status"] = v  # labour market status
    missing = {"content", "month", "region", "occupation"} - roles.keys()
    if missing:
        raise RuntimeError(f"Could not identify variables: {missing}")
    return roles


def query(selection, url=URL):
    """selection: {variable_code: [values]} -> long DataFrame"""
    body = {
        "query": [
            {"code": code, "selection": {"filter": "item", "values": vals}}
            for code, vals in selection.items()
        ],
        "response": {"format": "json-stat2"},
    }
    for _ in range(5):
        r = requests.post(url, json=body, timeout=120)
        if r.status_code == 429:          # rate limit: ~10 requests / 10 s
            time.sleep(15)
            continue
        r.raise_for_status()
        return jsonstat2_to_df(r.json())
    raise RuntimeError("Too many rate-limit retries")


def jsonstat2_to_df(js):
    """Minimal json-stat2 parser (no extra library needed)."""
    dims = js["id"]
    codes, labels = [], []
    for d in dims:
        cat = js["dimension"][d]["category"]
        idx = cat["index"]
        order = sorted(idx, key=idx.get) if isinstance(idx, dict) else idx
        codes.append(order)
        labels.append([cat["label"].get(c, c) for c in order])
    rows = []
    ranges = [range(len(c)) for c in codes]
    for combo, value in zip(itertools.product(*ranges), js["value"]):
        row = {}
        for d, i, c, l in zip(dims, combo, codes, labels):
            row[d + "_code"] = c[i]
            row[d] = l[i]
        row["value"] = value
        rows.append(row)
    return pd.DataFrame(rows)


def tidy(df, v):
    """Friendly column names, one column per measure (vacancies, jobseekers)."""
    ren = {}
    for role in ["region", "month", "occupation", "content"]:
        ren[v[role]["code"]] = role
        ren[v[role]["code"] + "_code"] = role + "_code"
    df = df.rename(columns=ren)
    df["measure"] = df["content_code"].map(CONTENT)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # secret cells -> NaN
    idx = ["region_code", "region", "month_code", "occupation_code", "occupation"]
    wide = df.pivot_table(index=idx, columns="measure", values="value", aggfunc="first").reset_index()
    wide.columns.name = None
    for col in CONTENT.values():          # whole numbers, so "10" not "10.0" (works in any locale)
        if col in wide:
            wide[col] = wide[col].round().astype("Int64")
    wide["date"] = pd.to_datetime(wide["month_code"].str.replace("M", "-"), format="%Y-%m")
    return wide


# ---------------------------------------------------------------- main
def main(make_plots=True):
    DATA.mkdir(exist_ok=True)
    v = find_vars(get_metadata())
    region, month, occ, content = v["region"], v["month"], v["occupation"], v["content"]
    status = v.get("status")

    def base(**overrides):
        sel = {content["code"]: list(CONTENT)}
        if status:
            sel[status["code"]] = ["SSS"]   # total over labour market status
        sel.update(overrides)
        return sel

    real_regions = [r for r in region["values"] if re.fullmatch(r"MK\d\d", r) and r != "MK90"]
    four_digit = [o for o in occ["values"] if re.fullmatch(r"\d{4}", o)]

    # ---- 1. Totals per region, all months
    print("Pulling regional monthly totals ...")
    df1 = tidy(query(base(**{
        region["code"]: ["SSS"] + real_regions,
        occ["code"]: ["SSS"],
        month["code"]: month["values"],
    })), v)
    df1 = df1.drop(columns=["occupation_code", "occupation"])
    df1.to_csv(DATA / "vacancies_region_monthly.csv", index=False)

    # ---- 1b. Vacancies without a fixed region (flexible / remote, abroad, unknown)
    other = [r for r in ["MKJO", "MK90", "X"] if r in region["values"]]
    if other:
        print("Pulling vacancies by location type ...")
        lt = tidy(query(base(**{
            region["code"]: other,
            occ["code"]: ["SSS"],
            month["code"]: month["values"],
        })), v)
        lt = lt.pivot_table(index="month_code", columns="region_code", values="vacancies").rename(
            columns={"MKJO": "flexible", "MK90": "abroad", "X": "unknown"})
        tot = df1[df1["region_code"] == "SSS"].set_index("month_code")["vacancies"].rename("whole_country")
        known = (df1[df1["region_code"] != "SSS"].groupby("month_code")["vacancies"].sum()
                 .rename("known_region"))
        lt = pd.concat([tot, known, lt], axis=1).reset_index().rename(columns={"index": "month_code"})
        lt["date"] = pd.to_datetime(lt["month_code"].str.replace("M", "-"), format="%Y-%m")
        lt["flexible_share_pct"] = (lt["flexible"] / lt["whole_country"] * 100).round(1)
        for c in ["whole_country", "known_region", "flexible", "abroad", "unknown"]:
            if c in lt:
                lt[c] = lt[c].round().astype("Int64")
        lt.to_csv(DATA / "vacancies_location_type.csv", index=False)

    # ---- 2. Region x occupation, last N months (one request per month)
    print(f"Pulling region x occupation for last {LAST_N_MONTHS} months ...")
    parts = []
    for m in month["values"][-LAST_N_MONTHS:]:
        print("  ", m)
        parts.append(query(base(**{
            region["code"]: real_regions,
            occ["code"]: four_digit,
            month["code"]: [m],
        })))
        time.sleep(1.5)
    df2 = tidy(pd.concat(parts, ignore_index=True), v)
    df2["major_group"] = df2["occupation_code"].str[0].map(ISCO_MAJOR)
    df2["is_data_ai"] = df2["occupation_code"].isin(DATA_AI_CODES)
    df2.to_csv(DATA / "vacancies_region_occupation.csv", index=False)

    pd.DataFrame([{
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "latest_month": month["values"][-1],
    }]).to_csv(DATA / "last_updated.csv", index=False)

    if make_plots:
        make_charts(df1, df2)
    print("Done. Latest month:", month["values"][-1])


# ---------------------------------------------------------------- charts
def make_charts(df1, df2):
    import matplotlib.pyplot as plt
    CHARTS.mkdir(exist_ok=True)

    regional = df1[df1["region_code"] != "SSS"]
    recent = regional[regional["date"] >= regional["date"].max() - pd.DateOffset(years=1)]
    top5 = recent.groupby("region")["vacancies"].sum().nlargest(5).index
    fig, ax = plt.subplots(figsize=(10, 5))
    for name in top5:
        s = regional[regional["region"] == name].set_index("date")["vacancies"].rolling(12).mean()
        ax.plot(s.index, s, label=name)
    ax.set_title("Vacancies during the month, 12-month rolling mean (5 largest regions)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(CHARTS / "trend_by_region.png", dpi=150)

    focus = df2[df2["region_code"] == FOCUS_REGION]
    if not focus.empty:
        top = focus.groupby("occupation")["vacancies"].sum().nlargest(15).sort_values()
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.barh(top.index, top.values)
        ax.set_title(f"Top 15 occupations – {focus['region'].iloc[0]} (last {LAST_N_MONTHS} months)")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(CHARTS / f"top_occupations_{FOCUS_REGION}.png", dpi=150)

    data_ai = df2[df2["is_data_ai"]]
    by_region = data_ai.groupby("region")["vacancies"].sum().sort_values()
    by_region = by_region[by_region > 0]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(by_region.index, by_region.values)
    ax.set_title(f"Data, AI & software vacancies by region (last {LAST_N_MONTHS} months)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(CHARTS / "data_ai_by_region.png", dpi=150)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no-charts", action="store_true")
    main(make_plots=not p.parse_args().no_charts)
