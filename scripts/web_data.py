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


def _yoy(now, ago):
    return round((now / ago - 1) * 100, 1) if ago and ago > 0 and pd.notna(now) else None


def _since(series, month, higher=True):
    """Latest earlier year where the same calendar month was at least as high (or low). None = highest/lowest on record."""
    s = series.dropna()
    cur = s.get(month)
    if cur is None:
        return None
    mm = month[-3:]
    same = s[[m for m in s.index if m.endswith(mm) and m < month]]
    hit = same[same >= cur] if higher else same[same <= cur]
    return int(hit.index.max()[:4]) if len(hit) else "record"


def what_changed(occ, n_months=36):
    """Facts for the 'What changed' summary: one row per region and month, for the last n_months."""
    vm = pd.read_csv(DATA / "vacancies_region_monthly.csv")
    vm["RegionName"] = [region_name(r, c) for r, c in zip(vm["region"], vm["region_code"])]
    js = pd.read_csv(DATA / "jobseekers_by_area.csv") if (DATA / "jobseekers_by_area.csv").exists() else None
    months = sorted(vm["month_code"].unique())
    out = pd.concat([_what_changed_month(occ, vm, js, m, months[months.index(m) - 1]) for m in months[-n_months:]], ignore_index=True)
    out.to_csv(WEB / "summary.csv", index=False)
    return out


def _what_changed_month(occ, vm, js, latest, prev):
    yago = f"{int(latest[:4]) - 1}{latest[4:]}"

    occ_w = occ.groupby(["month_code", "major_group", "occupation"])[["vacancies"]].sum().reset_index().assign(RegionName="Whole country")
    occ_all = pd.concat([occ_w, occ[["RegionName", "month_code", "major_group", "occupation", "vacancies"]]], ignore_index=True)
    rows = []
    for reg, g in vm.groupby("RegionName"):
        g = g.set_index("month_code").sort_index()
        if latest not in g.index:
            continue
        r = {"RegionName": reg, "month_code": latest,
             "vacancies": g.at[latest, "vacancies"], "vac_yoy": _yoy(g.at[latest, "vacancies"], g["vacancies"].get(yago)),
             "vac_mom": _yoy(g.at[latest, "vacancies"], g["vacancies"].get(prev)),
             "jobseekers": g.at[latest, "jobseekers"], "js_yoy": _yoy(g.at[latest, "jobseekers"], g["jobseekers"].get(yago)),
             "jpv": round(g.at[latest, "jobseekers"] / g.at[latest, "vacancies"], 1) if g.at[latest, "vacancies"] else None,
             "jpv_ya": round(g.at[yago, "jobseekers"] / g.at[yago, "vacancies"], 1) if yago in g.index and g.at[yago, "vacancies"] else None,
             "js_high_since": _since(g["jobseekers"], latest, True), "vac_low_since": _since(g["vacancies"], latest, False)}
        if js is not None:
            j = js[js["RegionName"] == reg].set_index("month_code").sort_index()
            if latest in j.index:
                r.update(rate=j.at[latest, "unemployment_rate"], rate_ya=j["unemployment_rate"].get(yago),
                         longterm=j.at[latest, "long_term_unemployed"], longterm_yoy=_yoy(j.at[latest, "long_term_unemployed"], j["long_term_unemployed"].get(yago)),
                         under25_yoy=_yoy(j.at[latest, "unemployed_under_25"], j["unemployed_under_25"].get(yago)),
                         foreign_yoy=_yoy(j.at[latest, "unemployed_foreign"], j["unemployed_foreign"].get(yago)))
        o = occ_all[occ_all["RegionName"] == reg]
        mg = o.groupby(["major_group", "month_code"])["vacancies"].sum().unstack()
        if latest in mg and yago in mg:
            mg = mg[mg[yago] >= (100 if reg == "Whole country" else 20)]
            ch = ((mg[latest] / mg[yago] - 1) * 100).dropna().sort_values()
            if len(ch) >= 2:
                r.update(group_up=ch.index[-1], group_up_pct=round(ch.iloc[-1], 1), group_down=ch.index[0], group_down_pct=round(ch.iloc[0], 1))
        oc = o.groupby(["occupation", "month_code"])["vacancies"].sum().unstack()
        if latest in oc and yago in oc:
            d = (oc[latest].fillna(0) - oc[yago].fillna(0)).sort_values()
            r.update(occ_up=d.index[-1], occ_up_n=int(d.iloc[-1]), occ_down=d.index[0], occ_down_n=int(d.iloc[0]))
        da = occ[occ["is_data_ai"] & ((occ["RegionName"] == reg) | (reg == "Whole country"))].groupby("month_code")["vacancies"].sum()
        r.update(dataai=da.get(latest), dataai_yoy=_yoy(da.get(latest), da.get(yago)))
        rows.append(r)
    out = pd.DataFrame(rows)
    regs = out[out["RegionName"] != "Whole country"].dropna(subset=["vac_yoy"])
    if len(regs) and "rate" in out:
        w = out["RegionName"] == "Whole country"
        out.loc[w, "best_region"] = regs.loc[regs["vac_yoy"].idxmax(), "RegionName"]
        out.loc[w, "best_region_pct"] = regs["vac_yoy"].max()
        out.loc[w, "worst_region"] = regs.loc[regs["vac_yoy"].idxmin(), "RegionName"]
        out.loc[w, "worst_region_pct"] = regs["vac_yoy"].min()
        rr = out[out["RegionName"] != "Whole country"].dropna(subset=["rate"])
        out.loc[w, "high_rate_region"] = rr.loc[rr["rate"].idxmax(), "RegionName"]
        out.loc[w, "high_rate"] = rr["rate"].max()
        out.loc[w, "low_rate_region"] = rr.loc[rr["rate"].idxmin(), "RegionName"]
        out.loc[w, "low_rate"] = rr["rate"].min()
        out["rate_rank"] = out["rate"].where(out["RegionName"] != "Whole country").rank(ascending=False, method="min")
        out["n_regions"] = len(rr)
    return out


def forecast_vs_actual():
    """Past forecasts next to what really happened, for the accuracy-over-time chart."""
    acc = pd.read_csv(DATA / "forecast_accuracy.csv")
    hist = pd.read_csv(DATA / "forecast_history.csv")
    keep = [1, 3, 6, 12]
    a = acc[acc["horizon"].isin(keep)][["RegionName", "source", "origin", "date", "horizon", "forecast", "lower_80", "upper_80", "actual"]]
    done = set(zip(a["RegionName"], a["origin"], a["date"]))
    pending = hist[(hist["source"] == "live") & hist["horizon"].isin(keep)]
    pending = pending[[(r, o, d) not in done for r, o, d in zip(pending["RegionName"], pending["origin"], pending["date"])]]
    out = pd.concat([a, pending[["RegionName", "source", "origin", "date", "horizon", "forecast", "lower_80", "upper_80"]]], ignore_index=True)
    out.to_csv(WEB / "forecast_vs_actual.csv", index=False)
    return out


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

    # one small file per month, loaded by the website only when someone picks that month
    om = WEB / "occupations"
    om.mkdir(exist_ok=True)
    keep = set()
    for m, g in occ.groupby("month_code"):
        w = g.groupby(cols)[["vacancies", "jobseekers"]].sum(min_count=1).reset_index().assign(RegionName="Whole country")
        o = pd.concat([w, g[["RegionName"] + cols + ["vacancies", "jobseekers"]]], ignore_index=True)
        o = o[(o["vacancies"].fillna(0) > 0) | (o["jobseekers"].fillna(0) > 0)].assign(month_code=m)
        for c in ["vacancies", "jobseekers"]:
            o[c] = o[c].round().astype("Int64")
        o.to_csv(om / f"{m}.csv", index=False)
        keep.add(f"{m}.csv")
    for f in om.glob("*.csv"):
        if f.name not in keep:
            f.unlink()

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
    sm = what_changed(occ)
    fva = forecast_vs_actual()
    print(f"what changed: {len(sm)} regions; forecast vs actual: {len(fva)} rows")
    print(f"web data: {len(ol)} occupation rows, {len(da)} data/AI rows, {len(s)} accuracy rows")


if __name__ == "__main__":
    main()
