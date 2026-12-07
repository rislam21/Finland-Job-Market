"""
Data quality checks. GitHub Actions runs this after the downloads and before committing:
if any check fails, the run stops and the old (good) data stays in the repo.

    python scripts/validate.py
Exit code 0 = all checks passed, 1 = at least one failed.
"""

import sys
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def months_continuous(month_codes):
    d = pd.to_datetime(pd.Series(sorted(set(month_codes))).str.replace("M", "-"), format="%Y-%m")
    return (d.diff().dropna().dt.days.between(28, 31)).all()


def read(name, **kw):
    path = DATA / name
    if not path.exists():
        check(f"{name} exists", False, "file missing")
        return None
    df = pd.read_csv(path, **kw)
    check(f"{name} is not empty", len(df) > 0, f"{len(df)} rows")
    return df


# ------------------------------------------------------------------ core files
m = read("vacancies_region_monthly.csv")
if m is not None:
    check("monthly: required columns", {"region_code", "month_code", "vacancies", "jobseekers"} <= set(m.columns))
    check("monthly: whole country + 19 regions", m["region_code"].nunique() == 20, f"{m['region_code'].nunique()} areas")
    check("monthly: months are continuous", months_continuous(m["month_code"]))
    check("monthly: no negative values", (m[["vacancies", "jobseekers"]].fillna(0) >= 0).all().all())
    check("monthly: whole country has no gaps",
          m.loc[m["region_code"] == "SSS", ["vacancies", "jobseekers"]].notna().all().all())
    tot = m[m["region_code"] == "SSS"].set_index("month_code")["vacancies"]
    reg = m[m["region_code"] != "SSS"].groupby("month_code")["vacancies"].sum()
    share = (reg / tot).dropna()
    check("monthly: regions add up to at most the whole country", (share <= 1.001).all(),
          f"max share {share.max():.3f}")
    latest = m["month_code"].max()
    check("monthly: data is recent (latest month within 4 months)",
          (pd.Timestamp.today() - pd.to_datetime(latest.replace("M", "-"))).days < 125, latest)

o = read("vacancies_region_occupation.csv", dtype={"occupation_code": str})
if o is not None:
    check("occupation: codes are 4 digits (leading zeros kept)", o["occupation_code"].str.fullmatch(r"\d{4}").all())
    check("occupation: no negative values", (o[["vacancies", "jobseekers"]].fillna(0) >= 0).all().all())
    check("occupation: 24 months", o["month_code"].nunique() == 24, f"{o['month_code'].nunique()} months")
    if m is not None:
        check("occupation: same latest month as monthly file", o["month_code"].max() == m["month_code"].max(),
              f"{o['month_code'].max()} vs {m['month_code'].max()}")

f = read("forecast.csv")
if f is not None:
    fc = f[f["type"] == "Forecast"]
    check("forecast: 20 series x 12 months", len(fc) == 240, f"{len(fc)} rows")
    check("forecast: lower <= forecast <= upper",
          ((fc["lower_80"] <= fc["forecast"]) & (fc["forecast"] <= fc["upper_80"])).all())
    check("forecast: all values positive", (fc[["forecast", "lower_80"]] > 0).all().all())
    if m is not None:
        first = pd.to_datetime(fc["date"]).min()
        last_actual = pd.to_datetime(m["month_code"].max().replace("M", "-"))
        check("forecast: starts the month after the latest data", first == last_actual + pd.DateOffset(months=1),
              f"{first:%Y-%m}")

h = read("forecast_history.csv")
if h is not None:
    check("history: no duplicate forecasts",
          not h.duplicated(["origin", "RegionName", "date", "source"]).any())

# ------------------------------------------------------------------ extra files (optional)
for name in ["jobseekers_by_area.csv", "municipalities_monthly.csv"]:
    if (DATA / name).exists():
        a = read(name)
        num = [c for c in a.columns if c.startswith(("unemployed", "jobseekers", "long_term", "laid_off",
                                                     "vacancies", "new_vacancies", "workforce"))]
        check(f"{name}: no negative values", (a[num].fillna(0) >= 0).all().all())
        if "unemployment_rate" in a:
            r = a["unemployment_rate"].dropna()
            check(f"{name}: unemployment rate between 0 and 100", r.between(0, 100).all(),
                  f"{r.min()}–{r.max()}")
        if "in_southwest" in a:
            n = a.loc[a["in_southwest"], "municipality_code"].nunique()
            check(f"{name}: 27 Southwest Finland municipalities", n == 27, f"{n} found")

if (DATA / "foreign_population_by_area.csv").exists():
    fp = read("foreign_population_by_area.csv")
    check("foreign population: foreign citizens <= population",
          (fp["foreign_citizens"].fillna(0) <= fp["population"].fillna(0)).all())
    pc = fp["foreign_citizens_pct"].dropna()
    check("foreign population: shares between 0 and 100", pc.between(0, 100).all(), f"{pc.min()}–{pc.max()}")
    check("foreign population: whole country, 19 regions and municipalities present",
          set(fp["level"]) == {"Whole country", "Region", "Municipality"}
          and fp.loc[fp["level"] == "Region", "area_code"].nunique() == 19)

if (DATA / "foreign_unemployment_by_region.csv").exists():
    fu = read("foreign_unemployment_by_region.csv")
    r = fu["foreign_unemployed_per_100"].dropna()
    check("foreign unemployment: rate between 0 and 100", r.between(0, 100).all(), f"{r.min()}–{r.max()}")
    check("foreign unemployment: working-age foreign citizens <= working-age population",
          (fu["foreign_citizens_15_64"] <= fu["population_15_64"]).all())

if (DATA / "graduates_by_field.csv").exists():
    gr = read("graduates_by_field.csv", dtype={"field_code": str})
    check("graduates: no negative counts", (gr[["new_students", "students", "degrees"]].fillna(0) >= 0).all().all())
    tot = gr.groupby(["area_name", "year"])["degrees"].sum().unstack("area_name")
    check("graduates: Southwest Finland <= whole country", (tot["Southwest Finland"] <= tot["Whole country"]).all())
    check("graduates: more than 40,000 higher-education degrees a year nationally",
          (tot["Whole country"] > 40000).all(), f"min {tot['Whole country'].min()}")

if (DATA / "degrees_by_region.csv").exists():
    dr = read("degrees_by_region.csv")
    a = dr[dr["field"] == "All fields"].groupby(["year", dr["RegionName"] == "Whole country"])["degrees"].sum().unstack()
    gap = ((a[False] - a[True]).abs() / a[True]).max()
    check("degrees by region: regions add up to the whole country (within 2%)", gap < 0.02, f"max gap {gap:.1%}")
    check("degrees by region: 19 regions", dr.loc[dr["RegionName"] != "Whole country", "RegionName"].nunique() == 19,
          f"{dr['RegionName'].nunique() - 1} regions")

if (DATA / "graduate_outcomes.csv").exists():
    go = read("graduate_outcomes.csv", dtype={"field_code": str, "level_code": str})
    pct_cols = [c for c in go.columns if "_pct_" in c]
    check("graduate outcomes: shares between 0 and 100", go[pct_cols].stack().dropna().between(0, 100).all())
    k = go[(go["field_code"] == "SS")].dropna(subset=["graduates_1y", "employed_1y", "students_1y",
                                                     "unemployed_1y", "other_1y"])
    parts = k[["employed_1y", "students_1y", "unemployed_1y", "other_1y"]].sum(axis=1)
    diff = ((parts - k["graduates_1y"]).abs() / k["graduates_1y"]).max()
    check("graduate outcomes: employed + students + unemployed + others = all graduates", diff < 0.02,
          f"max difference {diff:.1%}")
    check("graduate outcomes: whole country and 19 regions", go["RegionName"].nunique() >= 20,
          f"{go['RegionName'].nunique()} areas")

if (DATA / "foreign_graduates.csv").exists():
    fg = read("foreign_graduates.csv", dtype={"field_code": str, "level_code": str})
    k = fg.pivot_table(index=["year", "level_code", "field_code"], columns="citizenship", values="degrees")
    check("foreign graduates: Finnish + foreign <= all", ((k["Finnish"] + k["Foreign"]) <= k["All"] + 0.5).all())
    check("foreign graduates: no negative counts", (fg[["new_students", "students", "degrees"]].fillna(0) >= 0).all().all())

if (DATA / "salaries_by_occupation.csv").exists():
    s = read("salaries_by_occupation.csv", dtype={"occupation_code": str})
    med = s["median_pay"].dropna()
    check("salaries: median pay between 1,000 and 20,000 EUR", med.between(1000, 20000).all(),
          f"{med.min()}–{med.max()}")
    full = s.dropna(subset=["pay_p10", "median_pay", "pay_p90"])
    bad = full[(full["pay_p10"] > full["median_pay"]) | (full["median_pay"] > full["pay_p90"])]
    if len(bad):
        print("  salary rows out of order:\n" + bad.head(5).to_string())
    check("salaries: p10 <= median <= p90 (at most 1% exceptions)", len(bad) <= 0.01 * len(full),
          f"{len(bad)} of {len(full)} rows out of order")

# ------------------------------------------------------------------ report
def group(name):
    n = name.lower()
    if any(k in n for k in ["recent", "same latest month", "starts the month after"]):
        return "Freshness"
    if n.startswith(("forecast:", "history:")):
        return "Forecast sanity"
    if any(k in n for k in ["required columns", "4 digits", "is not empty", "exists"]):
        return "Structure"
    if any(k in n for k in ["add up", "<=", " = "]) and "between" not in n:
        return "Consistency"
    if any(k in n for k in ["negative", "between", "positive"]):
        return "Valid ranges"
    return "Completeness"


failed = [r for r in results if not r[1]]
report = pd.DataFrame([(group(n), n, ok, d) for n, ok, d in results], columns=["group", "check", "passed", "detail"])
report["run_utc"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M")
(DATA / "web").mkdir(exist_ok=True)
report.to_csv(DATA / "web" / "quality_report.csv", index=False)
for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
