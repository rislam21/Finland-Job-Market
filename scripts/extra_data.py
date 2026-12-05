"""
Extra datasets for the Finland Job Market project.

1. Jobseeker groups and unemployment by area (StatFin table 12r5, KEHA Centre):
   whole country, 19 regions and all municipalities - unemployment rate, young (<25),
   older (>50), long-term unemployed, foreign nationals, people with disabilities,
   laid off, vacancies.
     data/jobseekers_by_area.csv        whole country + regions, every month since 2009
     data/municipalities_monthly.csv    every municipality, last 36 months
                                        (in_southwest = Southwest Finland / Varsinais-Suomi)

2. Salaries by occupation (StatFin table 15au, Statistics Finland earnings statistics):
     data/salaries_by_occupation.csv    median, mean, 10th and 90th percentile monthly pay
     data/shortage_vs_pay.csv           latest month vacancies and jobseekers per occupation
                                        (whole country) joined with median pay

Run after finland_vacancies.py (shortage_vs_pay needs its occupation file).
"""

import re
import time
from pathlib import Path

import pandas as pd

from finland_vacancies import get_metadata, query

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

URL_AREA = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/tyonv/12r5.px"
URL_PAY = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/pra/15au.px"
MUNICIPALITY_MONTHS = 36

AREA_CONTENT = {
    "HAKIJALOPUSSA": "jobseekers",
    "TYOTTOMATLOPUSSA": "unemployed",
    "TYOVOIMATK": "workforce",
    "TYOTOSUUS": "unemployment_rate",
    "TYOTTOMAT25": "unemployed_under_25",
    "TYOTTOMAT50": "unemployed_over_50",
    "PITKAAIKAISTYOTTOMAT": "long_term_unemployed",
    "TYOTTOMATULK": "unemployed_foreign",
    "TYOTTOMATSAIR": "unemployed_disabled_or_ill",
    "LOMAUTETTU": "laid_off",
    "AVPAIKATLOPUSSA": "vacancies_end_of_month",
    "UUDETAVP": "new_vacancies",
}

# Southwest Finland (Varsinais-Suomi) municipality codes
SOUTHWEST = {"019", "202", "284", "304", "322", "400", "423", "430", "445", "480", "481", "503",
             "529", "538", "561", "577", "631", "636", "680", "704", "734", "738", "761", "833",
             "853", "895", "918"}

PAY_CONTENT = {
    "koko_psaaja_kans_med": "median_pay",
    "koko_psaaja_kans_ka": "mean_pay",
    "koko_psaaja_kans_p10": "pay_p10",
    "koko_psaaja_kans_p90": "pay_p90",
    "koko_psaaja_lkm": "earners",
}


def var_by(variables, test):
    for v in variables:
        if test(v):
            return v
    raise RuntimeError("variable not found")


def long_to_wide(df, area_code, month_code, content_code, names):
    df = df.rename(columns={area_code + "_code": "area_code", area_code: "area",
                            month_code + "_code": "month_code"})
    df["measure"] = df[content_code + "_code"].map(names)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    wide = df.pivot_table(index=["area_code", "area", "month_code"], columns="measure",
                          values="value", aggfunc="first").reset_index()
    wide.columns.name = None
    wide["date"] = pd.to_datetime(wide["month_code"].str.replace("M", "-"), format="%Y-%m")
    for c in names.values():
        if c in wide and c != "unemployment_rate":
            wide[c] = wide[c].round().astype("Int64")
    return wide


# ------------------------------------------------------------------ 1. areas
def jobseekers_by_area():
    meta = get_metadata(URL_AREA)
    area = var_by(meta, lambda v: "SSS" in v["values"] and any(x.startswith("KU") for x in v["values"]))
    month = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}M\d{2}", x) for x in v["values"]))
    content = var_by(meta, lambda v: "TYOTTOMATLOPUSSA" in v["values"])
    labels = dict(zip(area["values"], area["valueTexts"]))
    codes = [c for c in AREA_CONTENT if c in content["values"]]
    names = {c: AREA_CONTENT[c] for c in codes}

    regions = ["SSS"] + [a for a in area["values"] if re.fullmatch(r"MK\d\d", a)]
    print(f"Pulling jobseeker groups: {len(regions)} areas x {len(month['values'])} months ...")
    parts = []
    months = month["values"]
    for i in range(0, len(months), 60):            # chunks keep each request small
        parts.append(query({area["code"]: regions, month["code"]: months[i:i + 60],
                            content["code"]: codes}, URL_AREA))
        time.sleep(1.5)
    df = long_to_wide(pd.concat(parts, ignore_index=True), area["code"], month["code"],
                      content["code"], names)
    df["level"] = df["area_code"].map(lambda c: "Whole country" if c == "SSS" else "Region")
    df["RegionName"] = df.apply(lambda r: "Whole country" if r["area_code"] == "SSS"
                                else r["area"].split(" ", 1)[1], axis=1)
    df.to_csv(DATA / "jobseekers_by_area.csv", index=False)

    munis = [a for a in area["values"] if a.startswith("KU")]
    recent = months[-MUNICIPALITY_MONTHS:]
    print(f"Pulling {len(munis)} municipalities x {len(recent)} months ...")
    parts = []
    for i in range(0, len(recent), 6):
        parts.append(query({area["code"]: munis, month["code"]: recent[i:i + 6],
                            content["code"]: codes}, URL_AREA))
        time.sleep(1.5)
    mu = long_to_wide(pd.concat(parts, ignore_index=True), area["code"], month["code"],
                      content["code"], names)
    mu["municipality_code"] = mu["area_code"].str[2:]
    mu["in_southwest"] = mu["municipality_code"].isin(SOUTHWEST)
    mu = mu.rename(columns={"area": "municipality"})
    mu.to_csv(DATA / "municipalities_monthly.csv", index=False)
    sw = sorted(mu.loc[mu["in_southwest"], "municipality"].unique())
    print(f"  Southwest Finland municipalities found: {len(sw)}: {', '.join(sw)}")
    return labels


# ------------------------------------------------------------------ 2. salaries
def salaries():
    meta = get_metadata(URL_PAY)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}\*?", x) for x in v["values"]))
    occ = var_by(meta, lambda v: "2512" in v["values"])
    content = var_by(meta, lambda v: "koko_psaaja_kans_med" in v["values"])
    others = [v for v in meta if v not in (year, occ, content)]
    sel = {year["code"]: year["values"], content["code"]: [c for c in PAY_CONTENT if c in content["values"]],
           occ["code"]: [o for o in occ["values"] if re.fullmatch(r"\d{4}", o)]}
    for v in others:                                # sector, sex -> totals
        sel[v["code"]] = ["S0"] if "S0" in v["values"] else ["SSS"]
    print("Pulling salaries by occupation ...")
    df = query(sel, URL_PAY)
    df["measure"] = df[content["code"] + "_code"].map(PAY_CONTENT)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.rename(columns={occ["code"] + "_code": "occupation_code", occ["code"]: "occupation",
                            year["code"] + "_code": "year_code"})
    wide = df.pivot_table(index=["occupation_code", "occupation", "year_code"], columns="measure",
                          values="value", aggfunc="first").reset_index()
    wide.columns.name = None
    wide["year"] = wide["year_code"].str[:4].astype(int)
    wide["preliminary"] = wide["year_code"].str.endswith("*")
    wide = wide.drop(columns="year_code")
    for c in PAY_CONTENT.values():
        if c in wide:
            wide[c] = wide[c].round().astype("Int64")
    wide.to_csv(DATA / "salaries_by_occupation.csv", index=False)
    return wide


def shortage_vs_pay(pay):
    occ = pd.read_csv(DATA / "vacancies_region_occupation.csv", dtype={"occupation_code": str})
    latest = occ["month_code"].max()
    o = (occ[occ["month_code"] == latest].groupby(["occupation_code", "occupation", "major_group"])
         [["vacancies", "jobseekers"]].sum(min_count=1).reset_index())
    o["jobseekers_per_vacancy"] = (o["jobseekers"] / o["vacancies"]).round(2)
    last_year = pay["year"].max()
    p = pay[pay["year"] == last_year][["occupation_code", "median_pay", "pay_p10", "pay_p90", "earners"]]
    out = o.merge(p, on="occupation_code", how="left")
    out["month_code"] = latest
    out["pay_year"] = last_year
    out.to_csv(DATA / "shortage_vs_pay.csv", index=False)
    print(f"  shortage_vs_pay: {out['median_pay'].notna().sum()} of {len(out)} occupations have pay data")


if __name__ == "__main__":
    jobseekers_by_area()
    pay = salaries()
    shortage_vs_pay(pay)
    print("Done.")
