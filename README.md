# Finland Job Market Dashboard

[![Update job market data](https://github.com/rislam21/Finland-Job-Market/actions/workflows/update-data.yml/badge.svg)](https://github.com/rislam21/Finland-Job-Market/actions/workflows/update-data.yml)

An automatically updated analysis of job vacancies and jobseekers in Finland by region and occupation, from 2009 to the present, built with **Python, GitHub Actions and Power BI**.

**Live web dashboard:** https://rislam21.github.io/Finland-Job-Market/ – in English and Finnish, with a **career compass** (choose a field of education and see open jobs, competition, pay, graduate employment and where the jobs are). Links can be shared with a region, field and language, e.g. [`?region=Pirkanmaa&field=06&lang=fi#compass`](https://rislam21.github.io/Finland-Job-Market/?region=Pirkanmaa&field=06&lang=fi#compass). The [About section](https://rislam21.github.io/Finland-Job-Market/#about) explains the methods, data sources and limitations. The site has a **left-side menu** where each section opens as its own tab, a **Home** page with a student-friendly career compass ("What can I expect after my degree?"), and a clickable **Regions map**. A **Month** selector turns the whole site back to any month since 2009, a **Monthly history** table lists every month for each region (with CSV download), a **"What changed"** summary at the top is written automatically from each month's new data, the forecast section shows **past forecasts against what really happened**, and every chart has a **⬇ CSV** button, and all data files can be [downloaded in full](https://rislam21.github.io/Finland-Job-Market/#download).

**Contact:** Rabiul Islam · [mdrabi@utu.fi](mailto:mdrabi@utu.fi) · [LinkedIn](https://www.linkedin.com/in/rabiul-islam24)

**Pipeline:** StatFin PxWeb API → Python (pandas) → data quality checks → 12-month forecast + monitoring → GitHub Actions (monthly) → CSV in this repo → Power BI (scheduled refresh) and a public web dashboard (GitHub Pages)

![Overview page](docs/images/overview.png)


## Blog

The website has a blog (`#blog`) with two kinds of posts:

- **Monthly reports**, written automatically from each month's data by `scripts/blog.py` (English and Finnish).
- **Articles** you write yourself.

**To publish an article:** add a Markdown file to `blog/posts/`, named `<short-name>.en.md` (optionally also `<short-name>.fi.md` in Finnish), starting like this:

```
---
title: My article title
date: 2026-12-19
summary: One or two sentences shown on the blog page.
tags: Article
---

Your text here. **Bold**, *italic*, [links](https://example.com), lists and ## headings work.
```

When you commit it, GitHub Actions rebuilds the blog list and the RSS feed (`blog/feed.xml`) automatically.

The **Social & share** page (`#social`) has links to LinkedIn, GitHub, email and the RSS feed, share buttons, and a ready-made post with the latest numbers.

## Key findings (October 2026 data)

1. **Competition for jobs has almost quadrupled.** The yearly average of open vacancies fell from 191,000 in 2022 to 72,000 in 2025 (−62%). There were 51,944 vacancies in October 2026 (−5.1% year on year) against 578,516 jobseekers: **11.1 jobseekers per vacancy**, compared with 3.0 in 2022.
2. **Hiring is seasonal.** Between 2010 and 2025, vacancies peaked in February–March and were lowest in July and December.
3. **Regions differ a lot.** Uusimaa has 29% of the vacancies that are tied to one region, but 18.5 jobseekers per vacancy. Lapland is the tightest market (5.0), and North Karelia has the most competition (43.3). Compared with a year earlier, South Karelia (+116%), Kymenlaakso (+36%) and Southwest Finland (+9%) grew, while North Karelia fell (−27%).
4. **Most open jobs are hands-on and service work.** The top occupations are health care assistants (1,765), shop sales assistants (1,476) and building electricians (1,210). Craft and trades plus service and sales work account for 55% of vacancies; professionals account for 12%.
5. **Doctors are the clearest shortage.** Among occupations with at least 100 vacancies, specialist medical practitioners are the only one with fewer jobseekers than vacancies (0.7 per vacancy). Building structure cleaners (1.5), forestry labourers (2.0) and early childhood educators (2.1) follow. At the other end, teachers' aides have 55 jobseekers per vacancy.
6. **Data and AI jobs are scarce in this register and concentrated in two regions.** In October 2026 there were 119 vacancies in data, AI and software occupations, against 12,618 registered jobseekers in those occupations (up 37% from November 2024). In 2026, 76% of these vacancies were in Uusimaa and 15% in Pirkanmaa.

7. **Unemployment is high and getting more long-term.** The registered unemployment rate (KEHA) was 11.9% in October 2026 (8.8% in October 2022). Statistics Finland's Labour Force Survey, which uses the international ILO definition, gives 10.0% for the same month; the two statistics measure unemployment differently. Long-term unemployed (over a year) rose from 88,000 to 142,000 in four years (+62%).
8. **Shortage jobs don't pay more.** Among occupations with at least 50 vacancies, there is no link between pay and the number of jobseekers per vacancy (Spearman correlation 0.0). The median pay of shortage occupations is about the same as of other occupations; doctors are the exception.
9. **30% of vacancies now have no fixed location.** Since the "flexible" location category appeared in 2025, its share has grown from 8.5% to 29.8% of all vacancies.
10. **In Southwest Finland, Turku has the highest unemployment** (14.4%), and the rural municipalities around it the lowest (Rusko 5.6%, Sauvo 5.8%, Lieto 5.9%). Uusikaupunki had the biggest rise in a year (+29% unemployed).

11. **Foreign citizens are unemployed much more often.** 432,654 foreign citizens lived in Finland at the end of 2025 (7.7% of the population, up from 4.2% in 2015). In 2025 there were 14.3 unemployed jobseekers per 100 working-age foreign citizens, against 8.7 for Finnish citizens. The gap is largest in Kymenlaakso (18.6 vs 10.3) and smallest in Lapland (10.0 vs 7.9). In South-East Finland the number of foreign citizens grew fastest since 2022: +34% in Kymenlaakso and +49% in South Karelia.

12. **Record numbers of graduates, especially in ICT.** 73,252 higher-education degrees were completed in 2025 (36,274 at universities of applied sciences and 36,978 at universities), 27% more than in 2022. ICT degrees rose 57% to 7,277. At the same time, UAS ICT graduates of 2023 had 14% unemployment one year after graduating (twice the 7% of 2021 graduates), while health and welfare graduates had only 2–4%. More ICT graduates are entering a market with fewer data and software vacancies.

13. **Foreign graduates have nearly doubled.** 8,744 higher-education degrees (including doctorates) went to foreign citizens in 2025, 11.6% of all degrees and 91% more than in 2020. The share is highest in doctoral degrees (31%), ICT (27%) and university master's degrees (18%). The largest groups were citizens of China, Bangladesh, Pakistan, Sri Lanka and India. With 13,866 foreign new students in 2025, the number will keep growing. According to the Finnish National Agency for Education (Vipunen), about half of foreign graduates stay in Finland; 52% of the 2021 graduates were employed in Finland three years later.

> **Caveat:** many professional and tech jobs are advertised on other channels (LinkedIn, company sites, private job boards) and never reach the public employment services. These figures describe the public register, not the whole job market.

## 12-month forecast
`scripts/forecast.py` forecasts vacancies 12 months ahead for the whole country and all 19 regions, and runs every month in GitHub Actions together with the data update. The full analysis is in [`notebooks/forecasting.ipynb`](notebooks/forecasting.ipynb).

- **Models:** seasonal-naive baseline, Holt-Winters with damped trend, a global Ridge model trained on all 20 series, and an ensemble of the last two.
- **Evaluation:** rolling-origin backtest with 44 origins (Dec 2014 – Sep 2025), 20 series and 12 horizons.
- **Result:** the ensemble cuts error by about **25%** compared with the baseline (MAPE 21.8% vs 29.1% across all series; 16.9% for the whole country). One month ahead the error is about 6%.
- **Honest limit:** the advantage over the baseline disappears at about 11–12 months, and errors are largest in shock years (COVID, the 2021–22 boom and the 2023–24 fall).
- **Uncertainty:** every forecast comes with an 80% range based on the model's own past errors at each horizon.
- **Monitoring:** every forecast is saved (`data/forecast_history.csv`) and later compared with what really happened (`data/forecast_accuracy.csv`): error per horizon and how often reality fell inside the 80% range. The history is seeded with the backtest; live checks start with the next monthly update.

![Forecast page](docs/images/forecast.png)

| File | Contents |
|---|---|
| `data/forecast.csv` | Last 36 months of actuals plus the 12-month forecast with an 80% range, per region |
| `data/forecast_backtest.csv` | Backtest error (MAPE) per model, region and horizon |
| `data/forecast_models.csv` | Overall score of each model and which one is used |
| `data/forecast_history.csv` | Every forecast ever made (backtest + live) |
| `data/forecast_accuracy.csv` | Past forecasts compared with actual values |

## Dashboard

| Page | Content |
|---|---|
| **Yleiskatsaus** (Overview) | Latest vacancies, change vs. last year, jobseekers, jobseekers per vacancy, monthly trend since 2009, vacancies by region |
| **Ammatit** (Occupations) | Top 15 occupations, data and AI jobs trend, region selector |
| **Työvoimapula** (Labour shortage) | Jobseekers per vacancy by occupation, colour-coded, region selector |
| **Ennuste** (Forecast) | 12-month forecast with an 80% range for the whole country or any region, plus an accuracy note |

![Occupations page](docs/images/occupations.png)
![Labour shortage page](docs/images/shortage.png)

Every DAX measure uses the newest month in the data, so the dashboard moves forward by itself when new data arrives.

## Data
- **Source:** KEHA Centre, Employment Service Statistics, published via Statistics Finland's StatFin database (table 12tu: *Jobseekers and vacancies by occupation in each province during the month*).
- **Update frequency:** monthly. Each month is published around the end of the following month.
- **Limitations:**
  - The data covers only vacancies reported to the public employment services (Job Market Finland), so it undercounts the whole job market.
  - Figures count vacancies *during the month*, not vacancies open on one specific day.
  - Some small cells are hidden for confidentiality (empty values).

| File | Contents |
|---|---|
| `data/vacancies_region_monthly.csv` | Whole country and every region, totals per month since 2009 |
| `data/vacancies_region_occupation.csv` | Region × occupation (ISCO-08, 4-digit), last 24 months, vacancies + jobseekers |
| `data/last_updated.csv` | When the data was last refreshed and the latest month |
| `data/vacancies_location_type.csv` | Vacancies with a flexible location, abroad or unknown, per month |
| `data/jobseekers_by_area.csv` | Whole country and regions, monthly since 2009: unemployment rate, under 25, over 50, long-term, foreign nationals, laid off (table 12r5) |
| `data/municipalities_monthly.csv` | All municipalities, last 36 months, same measures; `in_southwest` marks the 27 municipalities of Southwest Finland |
| `data/salaries_by_occupation.csv` | Median, mean, 10th and 90th percentile monthly pay by occupation (Statistics Finland table 15au) |
| `data/foreign_population_by_area.csv` | Whole country, regions and municipalities, 2010–: foreign citizens, born abroad, foreign-language speakers, foreign background – numbers and % (table 159t) |
| `data/foreign_unemployment_by_region.csv` | Working-age (15–64) foreign and Finnish citizens (table 11rg) vs yearly average unemployed jobseekers (KEHA) |
| `data/graduates_by_field.csv` | New students, students and degrees at universities of applied sciences and universities, by field (31 fields), whole country and Southwest Finland, 2010– (table 12dc) |
| `data/degrees_by_region.csv` | Degrees, students and new students for every region (all fields and ICT), built from municipality data with Statistics Finland's municipality–region classification |
| `data/graduate_outcomes.csv` | Employed, studying, unemployed and other, 1 and 3 years after graduation, by degree level and field, whole country and all 19 regions (table 111l) |
| `data/foreign_graduates.csv` | New students, students and degrees by citizenship (all, Finnish, foreign), degree level and field, 2020– (table 13sn) |
| `data/foreign_graduates_by_country.csv` | The same by country of citizenship (all fields) |
| `data/shortage_vs_pay.csv` | Latest vacancies and jobseekers per occupation joined with median pay |
| `data/web/` | Small summary files for the web dashboard, incl. the career compass (education field ↔ occupation mapping, field trends, pay) |

## How the automation works
`.github/workflows/update-data.yml` runs on the 2nd, 10th and 20th of every month, and whenever the pipeline code changes:

1. `finland_vacancies.py` downloads vacancies and jobseekers by region and occupation.
2. `extra_data.py` downloads jobseeker groups, municipalities, foreign population, graduates and salaries (if this source fails, the rest still updates).
3. `forecast.py` re-runs the backtest, writes the forecast and updates the monitoring files.
4. `validate.py` runs 51 data quality checks (continuous months, no negative values, regions add up, forecast ranges in order, salary percentiles in order, 27 Southwest Finland municipalities, graduate outcomes add up to all graduates…). **If any check fails, the run stops and the old data stays.**
5. `web_data.py` writes small summary files for the web dashboard, including the facts for the monthly "What changed" summary and the forecast-vs-actual comparison.
6. `social_card.py` redraws the link-preview image (`docs/images/social-card.png`) with the newest numbers, so shared links on LinkedIn always show current figures.
7. The CSVs are committed only if something changed. You can also run it manually from the **Actions** tab with **Run workflow**.

### Data quality gate
```mermaid
flowchart TD
    A[Download monthly data<br/>StatFin API · GitHub Actions] --> G
    subgraph G[Quality gate: validate.py, 51 checks]
        S[Structure<br/>files, columns, codes]
        C[Completeness<br/>no missing months or regions]
        R[Valid ranges<br/>no negatives, shares 0-100 %]
        K[Consistency<br/>parts add up to the total]
        F[Freshness<br/>newest month, files in step]
        P[Forecast sanity<br/>range in order]
    end
    G --> D{All checks passed?}
    D -- Yes --> Y[Publish: commit CSVs,<br/>website and Power BI update]
    D -- No --> N[Stop: old data stays,<br/>GitHub emails an alert]
```
The result of every run is saved to `data/web/quality_report.csv` and shown on the website ([Data quality checks](https://rislam21.github.io/Finland-Job-Market/#quality)).


## Run locally
```bash
pip install -r requirements.txt
python scripts/finland_vacancies.py   # download data (and quick-look charts)
python scripts/extra_data.py          # jobseeker groups, municipalities, salaries
python scripts/forecast.py            # backtest models, write the forecast and monitoring (about 20 s)
python scripts/validate.py            # data quality checks
python scripts/web_data.py            # summary files for index.html
```

## Power BI
In Power BI Desktop choose **Get data → Web** and use these raw file links:
```
https://raw.githubusercontent.com/rislam21/Finland-Job-Market/main/data/vacancies_region_monthly.csv
https://raw.githubusercontent.com/rislam21/Finland-Job-Market/main/data/vacancies_region_occupation.csv
https://raw.githubusercontent.com/rislam21/Finland-Job-Market/main/data/last_updated.csv
https://raw.githubusercontent.com/rislam21/Finland-Job-Market/main/data/forecast.csv
```
After publishing to the Power BI Service, set up a scheduled refresh under the semantic model's settings. No gateway is needed.

Step-by-step build guides with every DAX measure:
- [Page 1 guide (PDF)](docs/Finland_Job_Market_Dashboard_Page1_Guide.pdf)
- [Pages 2–3 and publishing guide (PDF)](docs/Finland_Job_Market_Dashboard_Pages2-3_Guide.pdf)

## Project structure
```
.github/workflows/update-data.yml   monthly automation (data + forecast)
scripts/finland_vacancies.py        downloads data from the StatFin PxWeb API
scripts/extra_data.py               jobseeker groups, municipalities, foreign population, graduates, salaries
scripts/forecast.py                 models, backtest, 12-month forecast and monitoring
scripts/validate.py                 data quality checks (stop the pipeline if data looks wrong)
scripts/web_data.py                 summary files for the web dashboard
scripts/social_card.py              link-preview image for social media
index.html                          public web dashboard (GitHub Pages, Chart.js)
notebooks/forecasting.ipynb         forecasting analysis, explained step by step
data/                               CSV files read by Power BI (updated automatically)
docs/                               Power BI build guides (PDF) and dashboard screenshots
```

## Skills demonstrated
Python (requests, pandas, scikit-learn, scipy) · time-series forecasting, backtesting and model monitoring · data quality testing · REST API (PxWeb, JSON-stat) · GitHub Actions automation · Power Query · DAX · Power BI dashboard design · JavaScript (Chart.js) web dashboard · labour market data analysis · documentation

## Author
Rabiul Islam, MSc student in ICT (Data Analytics), University of Turku · [github.com/rislam21](https://github.com/rislam21)
