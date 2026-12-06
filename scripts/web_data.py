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
        names = {"tutkinto1vaiemmin": "graduates", "tyollinen1vpaastayhtosuus": "employed_pct",
                 "opiskelija1vpaastaosuus": "studying_pct", "tyoton1vpaastaosuus": "unemployed_pct",
                 "muu1vpaastaosuus": "other_pct", "tyollinen3vpaastayhtosuus": "employed_3y_pct",
                 "tyoton3vpaastaosuus": "unemployed_3y_pct"}
        w = (go[go["measure_code"].isin(names)].pivot_table(
            index=["year", "RegionName", "level_code", "level", "field_code", "field"], columns="measure_code",
            values="value").rename(columns=names).reset_index())
        w.columns.name = None
        w["level"] = w["level"].str.replace(r"^\d+ ", "", regex=True)
        w.to_csv(WEB / "graduate_outcomes_summary.csv", index=False)
    if (DATA / "graduates_by_field.csv").exists():
        gr = pd.read_csv(DATA / "graduates_by_field.csv", dtype={"field_code": str})
        gs = gr.groupby(["area_name", "year", "sector", "field_code", "field"])["degrees"].sum().reset_index()
        gs.to_csv(WEB / "degrees_summary.csv", index=False)
    print(f"web data: {len(ol)} occupation rows, {len(da)} data/AI rows, {len(s)} accuracy rows")


if __name__ == "__main__":
    main()
