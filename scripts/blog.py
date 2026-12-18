"""Blog for the website.

- Monthly report posts are written automatically from data/web/summary.csv (English and Finnish).
- Your own articles are Markdown files in blog/posts/, named <slug>.en.md (and optionally <slug>.fi.md),
  starting with a small header:

      ---
      title: My title
      date: 2026-12-19
      summary: One or two sentences shown on the blog page.
      tags: Article
      ---

- The script then writes blog/posts.json (read by the website) and blog/feed.xml (RSS feed).
"""
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "blog" / "posts"
SITE = "https://rislam21.github.io/Finland-Job-Market/"
N_REPORTS = 6

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_FI = ["tammikuu", "helmikuu", "maaliskuu", "huhtikuu", "toukokuu", "kesäkuu", "heinäkuu", "elokuu", "syyskuu", "lokakuu", "marraskuu", "joulukuu"]


REG_FI = {"Southwest Finland": "Varsinais-Suomi", "South Karelia": "Etelä-Karjala", "South Savo": "Etelä-Savo", "North Savo": "Pohjois-Savo",
          "North Karelia": "Pohjois-Karjala", "Central Finland": "Keski-Suomi", "South Ostrobothnia": "Etelä-Pohjanmaa", "Ostrobothnia": "Pohjanmaa",
          "Central Ostrobothnia": "Keski-Pohjanmaa", "North Ostrobothnia": "Pohjois-Pohjanmaa", "Lapland": "Lappi", "Åland": "Ahvenanmaa"}


def fi(name):
    return REG_FI.get(name, name)


def num(v, d=1, lang="en"):
    s = f"{v:,.{d}f}".replace(",", " ")
    return s.replace(".", ",") if lang == "fi" else s


def signed(v, d=1, lang="en"):
    if v is None or pd.isna(v):
        return "–"
    return ("+" if v > 0 else "−" if v < 0 else "±") + num(abs(v), d, lang)


def occ(name):
    return re.sub(r"^\d{4} ", "", str(name))


def monthly_report(r, lang):
    y, m = int(r.month_code[:4]), int(r.month_code[5:])
    mn = (MONTHS_EN if lang == "en" else MONTHS_FI)[m - 1]
    ym = f"{y}-{m:02d}"
    link = f"{SITE}?month={ym}&lang={lang}#overview"
    up = r.vac_yoy >= 0
    if lang == "en":
        title = f"Finland's job market in {mn} {y}: vacancies {signed(r.vac_yoy)} %"
        summary = (f"Open vacancies {'rose' if up else 'fell'} {num(abs(r.vac_yoy))} % from a year ago to {num(r.vacancies, 0)}, "
                   f"with {num(r.jpv)} jobseekers per vacancy.")
        body = [f"Here is what the newest official data from KEHA Centre and Statistics Finland shows for **{mn} {y}**.", "",
                "## Key numbers", "",
                f"- **Open vacancies:** {num(r.vacancies, 0)} ({signed(r.vac_yoy)} % from a year ago)",
                f"- **Jobseekers:** {num(r.jobseekers, 0)} ({signed(r.js_yoy)} %)",
                f"- **Competition:** {num(r.jpv)} jobseekers per vacancy (a year ago {num(r.jpv_ya)})"]
        if pd.notna(r.get("rate")):
            body.append(f"- **Registered unemployment rate:** {num(r.rate)} % ({signed(r.rate - r.rate_ya)} percentage points)")
        if pd.notna(r.get("longterm")):
            body.append(f"- **Long-term unemployed:** {num(r.longterm, 0)} ({signed(r.longterm_yoy)} %)")
        if pd.notna(r.get("group_up")):
            body += ["", "## Occupations", "",
                     f"The biggest rise in vacancies by occupation group was in **{r.group_up}** ({signed(r.group_up_pct, 0)} %), "
                     f"and the biggest fall in **{r.group_down}** ({signed(r.group_down_pct, 0)} %)."]
            if pd.notna(r.get("occ_up")):
                body.append(f"For single occupations, **{occ(r.occ_up)}** gained the most vacancies (+{num(r.occ_up_n, 0)}) "
                            f"and **{occ(r.occ_down)}** lost the most ({signed(r.occ_down_n, 0)}).")
        if pd.notna(r.get("best_region")):
            body += ["", "## Regions", "",
                     f"Vacancies grew fastest in **{r.best_region}** ({signed(r.best_region_pct, 0)} %) and fell most in "
                     f"**{r.worst_region}** ({signed(r.worst_region_pct, 0)} %). Unemployment is highest in **{r.high_rate_region}** "
                     f"({num(r.high_rate)} %) and lowest in **{r.low_rate_region}** ({num(r.low_rate)} %)."]
        if pd.notna(r.get("dataai")):
            body += ["", f"**Data and AI vacancies:** {num(r.dataai, 0)}" + (f" ({signed(r.dataai_yoy, 0)} % from a year ago)." if pd.notna(r.get('dataai_yoy')) else ".")]
        body += ["", f"[Explore {mn} {y} in the dashboard →]({link})", "",
                 "*This report is written automatically from the data every month. Vacancies include only jobs reported to public employment services.*"]
        tag = "Monthly report"
    else:
        title = f"Työmarkkinat {mn}ssa {y}: avoimet paikat {signed(r.vac_yoy, 1, 'fi')} %"
        summary = (f"Avoimet työpaikat {'lisääntyivät' if up else 'vähenivät'} {num(abs(r.vac_yoy), 1, 'fi')} % vuodentakaisesta "
                   f"{num(r.vacancies, 0, 'fi')} paikkaan; työnhakijoita oli {num(r.jpv, 1, 'fi')} paikkaa kohden.")
        body = [f"Näin KEHA-keskuksen ja Tilastokeskuksen uusin data kertoo ajankohdasta **{mn} {y}**.", "",
                "## Tärkeimmät luvut", "",
                f"- **Avoimet työpaikat:** {num(r.vacancies, 0, 'fi')} ({signed(r.vac_yoy, 1, 'fi')} % vuodentakaisesta)",
                f"- **Työnhakijat:** {num(r.jobseekers, 0, 'fi')} ({signed(r.js_yoy, 1, 'fi')} %)",
                f"- **Kilpailu:** {num(r.jpv, 1, 'fi')} työnhakijaa paikkaa kohden (vuosi sitten {num(r.jpv_ya, 1, 'fi')})"]
        if pd.notna(r.get("rate")):
            body.append(f"- **Rekisteröity työttömyysaste:** {num(r.rate, 1, 'fi')} % ({signed(r.rate - r.rate_ya, 1, 'fi')} prosenttiyksikköä)")
        if pd.notna(r.get("longterm")):
            body.append(f"- **Pitkäaikaistyöttömät:** {num(r.longterm, 0, 'fi')} ({signed(r.longterm_yoy, 1, 'fi')} %)")
        if pd.notna(r.get("best_region")):
            body += ["", "## Alueet", "",
                     f"Avoimet paikat kasvoivat nopeimmin alueella **{fi(r.best_region)}** ({signed(r.best_region_pct, 0, 'fi')} %) ja vähenivät eniten "
                     f"alueella **{fi(r.worst_region)}** ({signed(r.worst_region_pct, 0, 'fi')} %). Työttömyys on korkein alueella **{fi(r.high_rate_region)}** "
                     f"({num(r.high_rate, 1, 'fi')} %) ja matalin alueella **{fi(r.low_rate_region)}** ({num(r.low_rate, 1, 'fi')} %)."]
        if pd.notna(r.get("dataai")):
            body += ["", f"**Data- ja tekoälypaikat:** {num(r.dataai, 0, 'fi')}" + (f" ({signed(r.dataai_yoy, 0, 'fi')} % vuodentakaisesta)." if pd.notna(r.get('dataai_yoy')) else ".")]
        body += ["", f"[Tutki ajankohtaa {mn} {y} koontinäytöllä →]({link})", "",
                 "*Tämä katsaus kirjoitetaan automaattisesti datasta joka kuukausi. Avoimiin paikkoihin sisältyvät vain julkisiin työvoimapalveluihin ilmoitetut paikat.*"]
        tag = "Kuukausikatsaus"
    head = ["---", f"title: {title}", f"date: {ym}-28", f"summary: {summary}", f"tags: {tag}", "auto: true", "---", ""]
    return "\n".join(head + body) + "\n"


def parse(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        _, head, body = text.split("---", 2)
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    words = len(re.findall(r"\w+", body))
    return meta, body, max(1, round(words / 200))


def main():
    POSTS.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(ROOT / "data" / "web" / "summary.csv")
    w = s[s["RegionName"] == "Whole country"].sort_values("month_code").tail(N_REPORTS)
    keep = set()
    for _, r in w.iterrows():
        slug = "report-" + r.month_code.replace("M", "-")
        for lang in ("en", "fi"):
            f = POSTS / f"{slug}.{lang}.md"
            f.write_text(monthly_report(r, lang), encoding="utf-8")
            keep.add(f.name)
    for f in POSTS.glob("report-*.md"):           # keep only the latest N reports
        if f.name not in keep:
            f.unlink()

    posts = {}
    for f in sorted(POSTS.glob("*.md")):
        m = re.match(r"(.+)\.(en|fi)\.md$", f.name)
        if not m:
            continue
        slug, lang = m.groups()
        meta, body, mins = parse(f)
        p = posts.setdefault(slug, {"slug": slug, "date": meta.get("date", ""), "auto": meta.get("auto") == "true"})
        p[lang] = {"title": meta.get("title", slug), "summary": meta.get("summary", ""), "tags": meta.get("tags", ""), "minutes": mins, "file": f"blog/posts/{f.name}"}
    out = sorted(posts.values(), key=lambda p: p["date"], reverse=True)
    (ROOT / "blog" / "posts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    items = []
    for p in out[:20]:
        e = p.get("en") or p.get("fi")
        d = datetime.strptime(p["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        url = f"{SITE}#blog/{p['slug']}"
        items.append(f"<item><title>{escape(e['title'])}</title><link>{url}</link><guid>{url}</guid>"
                     f"<pubDate>{format_datetime(d)}</pubDate><description>{escape(e['summary'])}</description></item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f"<title>Finland Job Market – blog</title><link>{SITE}#blog</link>"
            "<description>Monthly reports and articles on Finland's job market, from official open data.</description>"
            + "".join(items) + "</channel></rss>\n")
    (ROOT / "blog" / "feed.xml").write_text(feed, encoding="utf-8")
    print(f"blog: {len(out)} posts ({sum(p['auto'] for p in out)} automatic monthly reports)")


if __name__ == "__main__":
    main()
