"""Make the link-preview image (1200x630) shown when the website is shared on LinkedIn, X, Slack etc.

Runs every month in the pipeline, so the numbers in the picture stay current.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "images" / "social-card.png"

NAVY, BLUE, LIGHT, ORANGE, MUTED = "#0c2d4e", "#185FA5", "#c9d7e6", "#F0997B", "#8fa9c4"


def fmt(n):
    return f"{n:,.0f}".replace(",", " ")


def main():
    vm = pd.read_csv(DATA / "vacancies_region_monthly.csv")
    w = vm[vm["region_code"] == "SSS"].sort_values("month_code").reset_index(drop=True)
    last, ago = w.iloc[-1], w.iloc[-13]
    yoy = (last["vacancies"] / ago["vacancies"] - 1) * 100
    jpv = last["jobseekers"] / last["vacancies"]
    month = pd.Timestamp(last["month_code"].replace("M", "-") + "-01").strftime("%B %Y")

    rate = None
    js_path = DATA / "jobseekers_by_area.csv"
    if js_path.exists():
        js = pd.read_csv(js_path)
        j = js[js["area_code"] == "SSS"].sort_values("month_code")
        if len(j):
            rate = j.iloc[-1]["unemployment_rate"]

    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=NAVY)
    fig.text(0.05, 0.86, "Finland Job Market Dashboard", color="white", fontsize=38, fontweight="bold")
    fig.text(0.05, 0.79, f"Vacancies, jobseekers, graduates, pay and a 12-month forecast · latest data {month}",
             color=LIGHT, fontsize=16)

    tiles = [("Open vacancies", fmt(last["vacancies"]), f"{yoy:+.1f} % vs a year ago".replace("-", "−")),
             ("Jobseekers per vacancy", f"{jpv:.1f}", f"a year ago {ago['jobseekers'] / ago['vacancies']:.1f}")]
    if rate is not None:
        tiles.append(("Unemployment rate", f"{rate:.1f} %", "KEHA register"))
    for i, (label, value, sub) in enumerate(tiles):
        x = 0.05 + i * 0.31
        fig.text(x, 0.66, label, color=LIGHT, fontsize=17)
        fig.text(x, 0.555, value, color="white", fontsize=44, fontweight="bold")
        fig.text(x, 0.505, sub, color=ORANGE if i == 0 and yoy < 0 else LIGHT, fontsize=15)

    ax = fig.add_axes([0.05, 0.13, 0.9, 0.3], facecolor=NAVY)
    x = pd.to_datetime(w["date"])
    ax.fill_between(x, w["vacancies"], color=BLUE, alpha=0.45, lw=0)
    ax.plot(x, w["vacancies"], color="white", lw=2)
    ax.scatter([x.iloc[-1]], [last["vacancies"]], color=ORANGE, s=60, zorder=3)
    ax.set_xlim(x.min(), x.max())
    ax.set_ylim(0, w["vacancies"].max() * 1.08)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_yticks([])
    ax.tick_params(colors=MUTED, labelsize=13, length=0)
    ax.text(0.0, 1.02, "Open vacancies per month since 2009, whole country", transform=ax.transAxes, color=MUTED, fontsize=13)

    fig.text(0.05, 0.04, "rislam21.github.io/Finland-Job-Market", color="white", fontsize=17, fontweight="bold")
    fig.text(0.95, 0.04, "Rabiul Islam · data: KEHA Centre & Statistics Finland · updates monthly",
             color=MUTED, fontsize=13, ha="right")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=100, facecolor=NAVY)
    print(f"social card: {OUT.relative_to(ROOT)} ({month})")


if __name__ == "__main__":
    main()
