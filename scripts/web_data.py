"""
Small summary files for the public web dashboard (index.html on GitHub Pages).
The full occupation file is ~23 MB - too heavy for a web page - so the page reads these instead.

Writes data/web/occupations_latest.csv, data/web/data_ai_monthly.csv, data/web/accuracy_summary.csv
"""

from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
WEB = DATA / "web"


def region_name(region, code):
    return "Whole country" if code == "SSS" else region.split(" ", 1)[1]


# Education field (Statistics Finland 2016 classification) -> related occupations (ISCO-08 code prefixes).
# An approximation used by the career compass; the first matching field wins, longest prefixes first.
FIELD_OCCUPATIONS = {
    "06": ["25", "35"],                                            # ICT
    "09": ["22", "32", "53", "2634", "2635", "3412"],              # Health and welfare
    "01": ["23", "5312"],                                          # Education
    "05": ["211", "212", "213", "314"],                            # Natural sciences, mathematics, statistics
    "07": ["21", "31"],                                            # Engineering, manufacturing, construction
    "04": ["12", "24", "261", "33"],                               # Business, administration and law
    "02": ["264", "265", "343"],                                   # Arts and humanities
    "03": ["262", "263"],                                          # Social sciences, journalism, information
    "08": ["2132", "2250", "3142", "61", "62"],                    # Agriculture, forestry, veterinary
    "10": ["51", "54"],                                            # Services
}
FIELD_NAMES = {"01": "Education", "02": "Arts and humanities", "03": "Social sciences, journalism and information",
               "04": "Business, administration and law", "05": "Natural sciences, mathematics and statistics",
               "06": "Information and Communication Technologies (ICT)",
               "07": "Engineering, manufacturing and construction",
               "08": "Agriculture, forestry, fisheries and veterinary", "09": "Health and welfare", "10": "Services"}


def field_of(occ_code):
    best, length = None, 0
    for field, prefixes in FIELD_OCCUPATIONS.items():
        for p in prefixes:
            if occ_code.startswith(p) and len(p) > length:
                best, length = field, len(p)
    return best


def career_compass(occ):
    occ = occ.copy()
    occ["field_code"] = occ["occupation_code"].map(field_of)
    m = occ.dropna(subset=["field_code"])
    fo = m[["occupation_code", "occupation", "field_code"]].drop_duplicates().sort_values("occupation_code")
    fo.to_csv(WEB / "field_occupations.csv", index=False)
    by_reg = m.groupby(["field_code", "RegionName", "month_code"])[["vacancies", "jobseekers"]].sum().reset_index()
    whole = m.groupby(["field_code", "month_code"])[["vacancies", "jobseekers"]].sum().reset_index()
    whole["RegionName"] = "Whole country"
    fm = pd.concat([whole, by_reg], ignore_index=True)
    for c in ["vacancies", "jobseekers"]:
        fm[c] = fm[c].round().astype("Int64")
    fm.to_csv(WEB / "field_monthly.csv", index=False)
    if (DATA / "salaries_by_occupation.csv").exists():
        pay = pd.read_csv(DATA / "salaries_by_occupation.csv", dtype={"occupation_code": str})
        pay = pay[pay["year"] == pay["year"].max()].copy()
        pay["field_code"] = pay["occupation_code"].map(field_of)
        pay = pay.dropna(subset=["field_code", "median_pay", "earners"])
        fp = (pay.groupby("field_code").apply(lambda g: pd.Series({
            "median_pay_weighted": round((g["median_pay"] * g["earners"]).sum() / g["earners"].sum()),
            "earners": int(g["earners"].sum()), "occupations": len(g), "pay_year": int(g["year"].iloc[0])}),
            include_groups=False).reset_index())
        fp["field"] = fp["field_code"].map(FIELD_NAMES)
        fp.to_csv(WEB / "field_pay.csv", index=False)
    print(f"career compass: {fo['field_code'].nunique()} fields, {len(fo)} occupations mapped")


def main():
    WEB.mkdir(exist_ok=True)
    occ = pd.read_csv(DATA / "vacancies_region_occupation.csv", dtype={"occupation_code": str})
    occ["RegionName"] = [region_name(r, c) for r, c in zip(occ["region"], occ["region_code"])]
    latest = occ["month_code"].max()

    last = occ[occ["month_code"] == latest]
    cols = ["occupation_code", "occupation", "major_group", "is_data_ai"]
    whole = last.groupby(cols)[["vacancies", "jobseekers"]].sum(min_count=1).reset_index()
    whole["RegionName"] = "Whole country"
    by_reg = last[["RegionName"] + cols + ["vacancies", "jobseekers"]]
    ol = pd.concat([whole, by_reg], ignore_index=True)
    ol = ol[(ol["vacancies"].fillna(0) > 0) | (ol["jobseekers"].fillna(0) > 0)]
    ol["month_code"] = latest
    for c in ["vacancies", "jobseekers"]:
        ol[c] = ol[c].round().astype("Int64")
    ol.to_csv(WEB / "occupations_latest.csv", index=False)

    career_compass(occ)

    d = occ[occ["is_data_ai"]]
    da = pd.concat([
        d.groupby("month_code")[["vacancies", "jobseekers"]].sum().reset_index().assign(RegionName="Whole country"),
        d.groupby(["RegionName", "month_code"])[["vacancies", "jobseekers"]].sum().reset_index(),
    ], ignore_index=True)
    for c in ["vacancies", "jobseekers"]:
        da[c] = da[c].round().astype("Int64")
    da.to_csv(WEB / "data_ai_monthly.csv", index=False)

    acc = pd.read_csv(DATA / "forecast_accuracy.csv")
    s = (acc.groupby(["RegionName", "source", "horizon"])
         .agg(mape=("abs_error_pct", "mean"), inside_80=("inside_80", "mean"), n=("date", "size"))
         .reset_index())
    s["mape"] = s["mape"].round(1)
    s["inside_80"] = (s["inside_80"] * 100).round(0)
    s.to_csv(WEB / "accuracy_summary.csv", index=False)
    if (DATA / "graduate_outcomes.csv").exists():
        go = pd.read_csv(DATA / "graduate_outcomes.csv", dtype={"field_code": str, "level_code": str})
        go = go[go["level_code"].isin(["62", "63", "71", "72"]) & (go["field_code"] != "99")]
        cols = {"graduates_1y": "graduates", "employed_pct_1y": "employed_pct", "students_pct_1y": "studying_pct",
                "unemployed_pct_1y": "unemployed_pct", "other_pct_1y": "other_pct",
                "employed_pct_3y": "employed_3y_pct", "unemployed_pct_3y": "unemployed_3y_pct"}
        w = go[["year", "RegionName", "level_code", "level", "field_code", "field"] + list(cols)].rename(columns=cols)
        w.to_csv(WEB / "graduate_outcomes_summary.csv", index=False)
    if (DATA / "degrees_by_region.csv").exists():
        dr = pd.read_csv(DATA / "degrees_by_region.csv")
        dr[["RegionName", "year", "sector", "field", "degrees"]].to_csv(WEB / "degrees_summary.csv", index=False)
    print(f"web data: {len(ol)} occupation rows, {len(da)} data/AI rows, {len(s)} accuracy rows")


if __name__ == "__main__":
    main()
