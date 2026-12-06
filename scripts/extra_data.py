"""
Extra datasets for the Finland Job Market project.

1. Jobseeker groups and unemployment by area (StatFin table 12r5, KEHA Centre):
   whole country, 19 regions and all municipalities - unemployment rate, young (<25),
   older (>50), long-term unemployed, foreign nationals, people with disabilities,
   laid off, vacancies.
     data/jobseekers_by_area.csv        whole country + regions, every month since 2009
     data/municipalities_monthly.csv    every municipality, last 36 months
                                        (in_southwest = Southwest Finland / Varsinais-Suomi)

3. Foreign nationals living in Finland (StatFin tables 159t and 11rg, population structure):
     data/foreign_population_by_area.csv     whole country, regions, municipalities, 2010-:
                                             foreign citizens, born abroad, foreign-language speakers,
                                             foreign background - numbers and % of population
     data/foreign_unemployment_by_region.csv working-age (15-64) foreign citizens vs unemployed
                                             foreign nationals, compared with the whole population

4. Graduates (Statistics Finland: students and qualifications 12dc, transition to work 111l):
     data/graduates_by_field.csv       new students, students and degrees at universities of applied
                                       sciences (AMK) and universities, by field, whole country and
                                       Southwest Finland (by location of the institution), 2010-
     data/degrees_by_region.csv        the same for every region (all fields and ICT), built from
                                       municipality data with Statistics Finland's municipality-region key
     data/graduate_outcomes.csv        what graduates do 1 and 3 years after graduating (employed,
                                       studying, unemployed...), by degree level and field,
                                       whole country and every region (by region of residence)

5. Foreign students and graduates (Statistics Finland table 13sn, by citizenship, 2020-):
     data/foreign_graduates.csv            new students, students and degrees at UAS and universities
                                           by degree level and field: all, Finnish and foreign citizens
     data/foreign_graduates_by_country.csv the same by country of citizenship (all fields)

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
import requests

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


# ------------------------------------------------------------------ 3. foreign nationals
URL_FOREIGN = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/vaerak/159t.px"
URL_CITIZEN = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/vaerak/11rg.px"
FOREIGN_CONTENT = {
    "vaerak-vaesto": "population",
    "vaesto_kansa_ulk": "foreign_citizens",
    "vaesto_svaltio_ulk": "born_abroad",
    "vaesto_kieli_ulk": "foreign_language",
    "vaesto_tausta_ulk": "foreign_background",
    "vaesto_kansa_ulk_p": "foreign_citizens_pct",
    "vaesto_svaltio_ulk_p": "born_abroad_pct",
    "vaesto_kieli_ulk_p": "foreign_language_pct",
    "vaesto_tausta_ulk_p": "foreign_background_pct",
}
WORKING_AGE = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]
FIRST_YEAR = 2010


def foreign_population():
    meta = get_metadata(URL_FOREIGN)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    area = var_by(meta, lambda v: "SSS" in v["values"] and "MK01" in v["values"])
    content = var_by(meta, lambda v: "vaesto_kansa_ulk" in v["values"])
    years = [y for y in year["values"] if int(y) >= FIRST_YEAR]
    areas = [a for a in area["values"] if a == "SSS" or re.fullmatch(r"MK\d\d", a) or a.startswith("KU")]
    codes = [c for c in FOREIGN_CONTENT if c in content["values"]]
    print(f"Pulling foreign population: {len(areas)} areas x {len(years)} years ...")
    parts = []
    for i in range(0, len(years), 4):
        parts.append(query({year["code"]: years[i:i + 4], area["code"]: areas, content["code"]: codes}, URL_FOREIGN))
        time.sleep(1.5)
    df = pd.concat(parts, ignore_index=True)
    df["measure"] = df[content["code"] + "_code"].map(FOREIGN_CONTENT)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.rename(columns={area["code"] + "_code": "area_code", area["code"]: "area", year["code"] + "_code": "year"})
    w = df.pivot_table(index=["area_code", "area", "year"], columns="measure", values="value",
                       aggfunc="first").reset_index()
    w.columns.name = None
    w["year"] = w["year"].astype(int)
    w["level"] = w["area_code"].map(lambda c: "Whole country" if c == "SSS" else "Region" if c.startswith("MK")
                                    else "Municipality")
    w["RegionName"] = w.apply(lambda r: "Whole country" if r["area_code"] == "SSS"
                              else (str(r["area"]).split(" ", 1)[-1] if str(r["area"]).startswith("MK")
                                    else r["area"]) if r["level"] == "Region" else None, axis=1)
    w["municipality_code"] = w["area_code"].where(w["level"] == "Municipality").str[2:]
    w["in_southwest"] = w["municipality_code"].isin(SOUTHWEST)
    for c in FOREIGN_CONTENT.values():
        if c in w and not c.endswith("_pct"):
            w[c] = w[c].round().astype("Int64")
    w.to_csv(DATA / "foreign_population_by_area.csv", index=False)
    return w


def foreign_unemployment():
    meta = get_metadata(URL_CITIZEN)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    area = var_by(meta, lambda v: "SSS" in v["values"] and "MK01" in v["values"])
    nat = var_by(meta, lambda v: "ULK" in v["values"])
    age = var_by(meta, lambda v: "15-19" in v["values"])
    content = var_by(meta, lambda v: "vaerak-vaesto" in v["values"])
    others = [v for v in meta if v not in (year, area, nat, age, content)]
    sel = {year["code"]: [y for y in year["values"] if int(y) >= FIRST_YEAR],
           area["code"]: [a for a in area["values"] if a == "SSS" or re.fullmatch(r"MK\d\d", a)],
           nat["code"]: ["SSS", "ULK"], age["code"]: WORKING_AGE, content["code"]: ["vaerak-vaesto"]}
    for v in others:
        sel[v["code"]] = ["SSS"]
    print("Pulling working-age population by citizenship ...")
    df = query(sel, URL_CITIZEN)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.rename(columns={area["code"] + "_code": "area_code", area["code"]: "area", year["code"] + "_code": "year",
                            nat["code"] + "_code": "nat"})
    pop = (df.groupby(["area_code", "area", "year", "nat"])["value"].sum().unstack("nat")
           .rename(columns={"SSS": "population_15_64", "ULK": "foreign_citizens_15_64"}).reset_index())
    pop["year"] = pop["year"].astype(int)
    pop["RegionName"] = pop.apply(lambda r: "Whole country" if r["area_code"] == "SSS"
                                  else str(r["area"]).split(" ", 1)[-1] if str(r["area"]).startswith("MK")
                                  else r["area"], axis=1)

    j = pd.read_csv(DATA / "jobseekers_by_area.csv")
    j["year"] = j["month_code"].str[:4].astype(int)
    avg = (j.groupby(["area_code", "year"])[["unemployed", "unemployed_foreign"]].mean()
           .round().reset_index().rename(columns={"unemployed": "unemployed_avg",
                                                  "unemployed_foreign": "unemployed_foreign_avg"}))
    out = pop.merge(avg, on=["area_code", "year"], how="left")
    out["foreign_unemployed_per_100"] = (out["unemployed_foreign_avg"] / out["foreign_citizens_15_64"] * 100).round(1)
    out["finnish_unemployed_per_100"] = ((out["unemployed_avg"] - out["unemployed_foreign_avg"])
                                         / (out["population_15_64"] - out["foreign_citizens_15_64"]) * 100).round(1)
    out["all_unemployed_per_100"] = (out["unemployed_avg"] / out["population_15_64"] * 100).round(1)
    months = j.groupby("year")["month_code"].nunique()
    out["months_in_average"] = out["year"].map(months).astype("Int64")
    for c in ["population_15_64", "foreign_citizens_15_64", "unemployed_avg", "unemployed_foreign_avg"]:
        out[c] = out[c].round().astype("Int64")
    out = out.sort_values(["RegionName", "year"])
    out.to_csv(DATA / "foreign_unemployment_by_region.csv", index=False)
    last = out[out["year"] == out["year"].max()].set_index("RegionName")
    print(f"  {out['year'].max()}: unemployed per 100 working-age foreign citizens, whole country "
          f"{last.loc['Whole country', 'foreign_unemployed_per_100']} vs Finnish citizens "
          f"{last.loc['Whole country', 'finnish_unemployed_per_100']}")


# ------------------------------------------------------------------ 4. graduates
URL_GRAD = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/opiskt/12dc.px"
URL_OUTCOME = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/sijk/111l.px"
HIGHER_ED = {"41": "UAS bachelor's", "42": "UAS bachelor's (adult education)", "46": "UAS master's",
             "51": "University bachelor's and master's"}
GRAD_CONTENT = {"opiskt-aloit_1a": "new_students", "opiskt-opp_1a": "students", "opiskt-tutk_1a": "degrees"}


def graduates():
    meta = get_metadata(URL_GRAD)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    area = var_by(meta, lambda v: "SSS" in v["values"] and any(x.startswith("KU") for x in v["values"]))
    field = var_by(meta, lambda v: "061" in v["values"])
    etype = var_by(meta, lambda v: "51" in v["values"] and "41" in v["values"])
    content = var_by(meta, lambda v: "opiskt-tutk_1a" in v["values"])
    sw = [a for a in area["values"] if a.startswith("KU") and a[2:] in SOUTHWEST]
    years = [y for y in year["values"] if int(y) >= FIRST_YEAR]
    fields = [f for f in field["values"] if f != "SSS"]
    print(f"Pulling graduates: {len(years)} years, {len(sw)} Southwest Finland municipalities ...")
    parts = []
    for i in range(0, len(years), 3):
        parts.append(query({year["code"]: years[i:i + 3], area["code"]: ["SSS"] + sw, field["code"]: fields,
                            etype["code"]: [t for t in HIGHER_ED if t in etype["values"]],
                            content["code"]: list(GRAD_CONTENT)}, URL_GRAD))
        time.sleep(1.5)
    df = pd.concat(parts, ignore_index=True)
    df["value"] = pd.to_numeric(df["value"], errors="coerce").fillna(0)
    df["area_name"] = df[area["code"] + "_code"].map(lambda c: "Whole country" if c == "SSS" else "Southwest Finland")
    df["measure"] = df[content["code"] + "_code"].map(GRAD_CONTENT)
    df = df.rename(columns={year["code"] + "_code": "year", field["code"] + "_code": "field_code",
                            field["code"]: "field", etype["code"] + "_code": "type_code"})
    g = (df.groupby(["area_name", "year", "type_code", "field_code", "field", "measure"])["value"].sum()
         .unstack("measure").reset_index())
    g.columns.name = None
    g["type"] = g["type_code"].map(HIGHER_ED)
    g["sector"] = g["type_code"].map(lambda t: "University" if t == "51" else "UAS (AMK)")
    g["year"] = g["year"].astype(int)
    g["broad_field_code"] = g["field_code"].str[:2]
    for c in GRAD_CONTENT.values():
        g[c] = g[c].round().astype("Int64")
    g.to_csv(DATA / "graduates_by_field.csv", index=False)
    last = g[(g["year"] == g["year"].max())]
    print("  degrees", g["year"].max(), last.groupby(["area_name", "sector"])["degrees"].sum().to_dict())


CLASSIFICATION = ("https://data.stat.fi/api/classifications/v2/correspondenceTables/"
                  "kunta_1_{v}%23maakunta_1_{v}/maps?content=data&meta=min&lang=en")


def municipality_regions(version="20250101"):
    """Municipality code (3 digits) -> region code (MKxx), from Statistics Finland's classification service."""
    r = requests.get(CLASSIFICATION.format(v=version), timeout=60)
    r.raise_for_status()
    out = {}
    for item in r.json():
        src = (item.get("sourceItem") or {}).get("code") or str(item.get("sourceLocalId", "")).split("/")[0]
        tgt = (item.get("targetItem") or {}).get("code") or str(item.get("targetLocalId", "")).split("/")[0]
        if src and tgt:
            out[str(src).zfill(3)] = "MK" + str(tgt).zfill(2)
    return out


def region_names():
    j = pd.read_csv(DATA / "jobseekers_by_area.csv", usecols=["area_code", "RegionName"]).drop_duplicates()
    return dict(zip(j["area_code"], j["RegionName"]))


def degrees_by_region():
    mapping = municipality_regions()
    names = region_names()
    print(f"Municipality-region key: {len(mapping)} municipalities")
    meta = get_metadata(URL_GRAD)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    area = var_by(meta, lambda v: "SSS" in v["values"] and any(x.startswith("KU") for x in v["values"]))
    field = var_by(meta, lambda v: "061" in v["values"])
    etype = var_by(meta, lambda v: "51" in v["values"] and "41" in v["values"])
    content = var_by(meta, lambda v: "opiskt-tutk_1a" in v["values"])
    munis = [a for a in area["values"] if a.startswith("KU")]
    years = [y for y in year["values"] if int(y) >= FIRST_YEAR]
    parts = []
    for i in range(0, len(years), 4):
        parts.append(query({year["code"]: years[i:i + 4], area["code"]: ["SSS"] + munis,
                            field["code"]: ["SSS", "061"],
                            etype["code"]: [t for t in HIGHER_ED if t in etype["values"]],
                            content["code"]: list(GRAD_CONTENT)}, URL_GRAD))
        time.sleep(1.5)
    df = pd.concat(parts, ignore_index=True)
    df["value"] = pd.to_numeric(df["value"], errors="coerce").fillna(0)
    code = df[area["code"] + "_code"]
    df["area_code"] = code.where(code == "SSS", code.str[2:].map(mapping))
    unmapped = sorted(set(code[(code != "SSS") & df["area_code"].isna()]))
    if unmapped:
        print(f"  WARNING: {len(unmapped)} municipalities without a region: {unmapped[:10]}")
    df = df.dropna(subset=["area_code"])
    df["RegionName"] = df["area_code"].map(lambda c: "Whole country" if c == "SSS" else names.get(c, c))
    df["measure"] = df[content["code"] + "_code"].map(GRAD_CONTENT)
    df["field"] = df[field["code"] + "_code"].map({"SSS": "All fields", "061": "ICT"})
    df["sector"] = df[etype["code"] + "_code"].map(lambda t: "University" if t == "51" else "UAS (AMK)")
    df["year"] = df[year["code"] + "_code"].astype(int)
    g = (df.groupby(["RegionName", "area_code", "year", "sector", "field", "measure"])["value"].sum()
         .unstack("measure").reset_index())
    g.columns.name = None
    for c in GRAD_CONTENT.values():
        g[c] = g[c].round().astype("Int64")
    g.to_csv(DATA / "degrees_by_region.csv", index=False)
    print(f"  degrees_by_region: {g['RegionName'].nunique()} areas")


# measure codes of table 111l -> column names (1y/3y = one/three years after graduation)
OUTCOME_NAMES = {}
for _y in ("1", "3"):
    for _code, _name in [("tutkinto{y}vaiemmin", "graduates"), ("tyollinen{y}vpaastayht", "employed"),
                         ("tyollinen{y}vpaasta", "full_time_employed"),
                         ("tyollinenopiskelija{y}vpaasta", "employed_students"),
                         ("opiskelija{y}vpaasta", "students"), ("tyoton{y}vpaasta", "unemployed"),
                         ("muu{y}vpaasta", "other")]:
        OUTCOME_NAMES[_code.format(y=_y)] = f"{_name}_{_y}y"
        OUTCOME_NAMES[_code.format(y=_y) + "osuus"] = f"{_name}_pct_{_y}y"
OUTCOME_NAMES["tyollinen1vpaastayhtosuus"] = "employed_pct_1y"
OUTCOME_NAMES["tyollinen3vpaastayhtosuus"] = "employed_pct_3y"


def graduate_outcomes():
    meta = get_metadata(URL_OUTCOME)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    level = var_by(meta, lambda v: "63" in v["values"] and "72" in v["values"])
    region = var_by(meta, lambda v: "SS" in v["values"] and "02" in v["values"] and "19" in v["values"])
    field = var_by(meta, lambda v: "06" in v["values"] and "10" in v["values"] and v is not region)
    content = var_by(meta, lambda v: v["code"] == "contentscode")
    others = [v for v in meta if v not in (year, level, region, field, content)]
    levels = [l for l in ["62", "63", "71", "72", "82"] if l in level["values"]]
    regions = [r for r in region["values"] if r not in ("88",)]
    sel = {year["code"]: year["values"], level["code"]: levels, region["code"]: regions,
           field["code"]: field["values"], content["code"]: content["values"]}
    for v in others:
        sel[v["code"]] = ["S"] if "S" in v["values"] else [v["values"][0]]
    print("Pulling graduate outcomes ...")
    for c, t in zip(content["values"], content["valueTexts"]):
        print(f"  content {c}: {t}")
    parts = []
    years = year["values"]
    for i in range(0, len(years), 2):
        sel[year["code"]] = years[i:i + 2]
        parts.append(query(dict(sel), URL_OUTCOME))
        time.sleep(1.5)
    df = pd.concat(parts, ignore_index=True)
    df = df.rename(columns={year["code"] + "_code": "year", level["code"] + "_code": "level_code",
                            level["code"]: "level", region["code"] + "_code": "region_code",
                            field["code"] + "_code": "field_code", field["code"]: "field",
                            content["code"] + "_code": "measure_code", content["code"]: "measure"})
    names = region_names()
    df["RegionName"] = df["region_code"].map(lambda c: "Whole country" if c == "SS" else names.get("MK" + c, c))
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["measure"] = df["measure_code"].map(OUTCOME_NAMES)
    # wide format: one row per year, region, degree level and field (keeps the file small)
    w = df.pivot_table(index=["year", "RegionName", "level_code", "level", "field_code", "field"],
                       columns="measure", values="value", aggfunc="first").reset_index()
    w.columns.name = None
    w["level"] = w["level"].str.replace(r"^\d+ ", "", regex=True)
    w["year"] = w["year"].astype(int)
    for c in w.columns:
        if c.endswith(("_1y", "_3y")):
            w[c] = w[c].round().astype("Int64")
    w.to_csv(DATA / "graduate_outcomes.csv", index=False)
    print(f"  graduate_outcomes: {len(w)} rows, {w['RegionName'].nunique()} areas")


# ------------------------------------------------------------------ 5. foreign graduates
URL_NAT = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/opiskt/13sn.px"
HE_LEVELS = {"62": "UAS bachelor's", "71": "UAS master's", "63": "University bachelor's",
             "72": "University master's", "82": "Doctoral"}
NAT_CONTENT = {"aloit_5": "new_students", "opp_5": "students", "tutk_5": "degrees"}


def foreign_graduates():
    meta = get_metadata(URL_NAT)
    year = var_by(meta, lambda v: all(re.fullmatch(r"\d{4}", x) for x in v["values"]))
    sector = var_by(meta, lambda v: "40" in v["values"] and "50" in v["values"] and "62" not in v["values"])
    level = var_by(meta, lambda v: "62" in v["values"] and "72" in v["values"])
    field = var_by(meta, lambda v: "06" in v["values"] and "09" in v["values"] and v is not level)
    gender = var_by(meta, lambda v: set(v["values"]) <= {"SSS", "1", "2", "X"})
    nat = var_by(meta, lambda v: "246" in v["values"])
    content = var_by(meta, lambda v: "tutk_5" in v["values"])
    levels = [l for l in HE_LEVELS if l in level["values"]]
    labels = dict(zip(nat["values"], nat["valueTexts"]))
    base = {year["code"]: year["values"], sector["code"]: ["SSS"], level["code"]: levels,
            gender["code"]: ["SSS"], content["code"]: list(NAT_CONTENT)}

    def tidy(df, extra):
        df = df.copy()
        df["value"] = pd.to_numeric(df["value"], errors="coerce").fillna(0)
        df["measure"] = df[content["code"] + "_code"].map(NAT_CONTENT)
        df = df.rename(columns={year["code"] + "_code": "year", level["code"] + "_code": "level_code"} | extra)
        return df

    print("Pulling students and degrees by citizenship ...")
    a = tidy(query(base | {field["code"]: field["values"], nat["code"]: ["SSS", "246", "X"]}, URL_NAT),
             {field["code"] + "_code": "field_code", field["code"]: "field", nat["code"] + "_code": "nat"})
    w = a.pivot_table(index=["year", "level_code", "field_code", "field", "measure"], columns="nat",
                      values="value", aggfunc="sum").reset_index()
    w["Foreign"] = w["SSS"] - w["246"] - w.get("X", 0)
    w = w.rename(columns={"SSS": "All", "246": "Finnish"})
    long = w.melt(id_vars=["year", "level_code", "field_code", "field", "measure"],
                  value_vars=["All", "Finnish", "Foreign"], var_name="citizenship", value_name="value")
    out = long.pivot_table(index=["year", "level_code", "field_code", "field", "citizenship"], columns="measure",
                           values="value").reset_index()
    out.columns.name = None
    out["level"] = out["level_code"].map(HE_LEVELS)
    out["field"] = out["field"].str.replace(r"^SSS ", "", regex=True)
    out["year"] = out["year"].astype(int)
    for c in NAT_CONTENT.values():
        out[c] = out[c].round().astype("Int64")
    out.to_csv(DATA / "foreign_graduates.csv", index=False)

    b = tidy(query(base | {field["code"]: ["SSS"], nat["code"]: nat["values"]}, URL_NAT),
             {nat["code"] + "_code": "country_code"})
    c = b.pivot_table(index=["year", "level_code", "country_code"], columns="measure", values="value",
                      aggfunc="sum").reset_index()
    c.columns.name = None
    c["country"] = c["country_code"].map(labels)
    c = c[~c["country_code"].isin(["SSS", "246"])]
    c = c[(c[list(NAT_CONTENT.values())].sum(axis=1)) > 0]
    c["level"] = c["level_code"].map(HE_LEVELS)
    c["year"] = c["year"].astype(int)
    for col in NAT_CONTENT.values():
        c[col] = c[col].round().astype("Int64")
    c.to_csv(DATA / "foreign_graduates_by_country.csv", index=False)
    t = out[(out["field_code"] == "SSS") & (out["year"] == out["year"].max())].groupby("citizenship")["degrees"].sum()
    print(f"  degrees {out['year'].max()} (UAS + university + doctoral): {t.to_dict()}")


if __name__ == "__main__":
    jobseekers_by_area()
    for step in (foreign_population, foreign_unemployment, graduates, degrees_by_region, graduate_outcomes,
                 foreign_graduates):
        try:
            step()
        except Exception as e:                       # one source failing shouldn't stop the others
            print(f"WARNING: {step.__name__} failed: {e}")
    pay = salaries()
    shortage_vs_pay(pay)
    print("Done.")
