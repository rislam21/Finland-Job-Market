# Finland Job Market Dashboard

[![Update job market data](https://github.com/rislam21/Finland-Job-Market/actions/workflows/update-data.yml/badge.svg)](https://github.com/rislam21/Finland-Job-Market/actions/workflows/update-data.yml)

An automatically updated analysis of job vacancies and jobseekers in Finland by region and occupation, from 2009 to the present, built with **Python, GitHub Actions and Power BI**.

**Pipeline:** StatFin PxWeb API → Python (pandas) → 12-month forecast → GitHub Actions (monthly) → CSV in this repo → Power BI (scheduled refresh)

![Overview page](docs/images/overview.png)

## Key findings (October 2026 data)

1. **Competition for jobs has almost quadrupled.** The yearly average of open vacancies fell from 191,000 in 2022 to 72,000 in 2025 (−62%). There were 51,944 vacancies in October 2026 (−5.1% year on year) against 578,516 jobseekers: **11.1 jobseekers per vacancy**, compared with 3.0 in 2022.
2. **Hiring is seasonal.** Between 2010 and 2025, vacancies peaked in February–March and were lowest in July and December.
3. **Regions differ a lot.** Uusimaa has 29% of all vacancies but 18.5 jobseekers per vacancy. Lapland is the tightest market (5.0), and North Karelia has the most competition (43.3). Compared with a year earlier, South Karelia (+116%), Kymenlaakso (+36%) and Southwest Finland (+9%) grew, while North Karelia fell (−27%).
4. **Most open jobs are hands-on and service work.** The top occupations are health care assistants (1,765), shop sales assistants (1,476) and building electricians (1,210). Craft and trades plus service and sales work account for 55% of vacancies; professionals account for 12%.
5. **Doctors are the clearest shortage.** Among occupations with at least 100 vacancies, specialist medical practitioners are the only one with fewer jobseekers than vacancies (0.7 per vacancy). Building structure cleaners (1.5), forestry labourers (2.0) and early childhood educators (2.1) follow. At the other end, teachers' aides have 55 jobseekers per vacancy.
6. **Data and AI jobs are scarce in this register and concentrated in two regions.** In October 2026 there were 119 vacancies in data, AI and software occupations, against 12,618 registered jobseekers in those occupations (up 37% from November 2024). In 2026, 76% of these vacancies were in Uusimaa and 15% in Pirkanmaa.

> **Caveat:** many professional and tech jobs are advertised on other channels (LinkedIn, company sites, private job boards) and never reach the public employment services. These figures describe the public register, not the whole job market.

## 12-month forecast
`scripts/forecast.py` forecasts vacancies 12 months ahead for the whole country and all 19 regions, and runs every month in GitHub Actions together with the data update. The full analysis is in [`notebooks/forecasting.ipynb`](notebooks/forecasting.ipynb).

- **Models:** seasonal-naive baseline, Holt-Winters with damped trend, a global Ridge model trained on all 20 series, and an ensemble of the last two.
- **Evaluation:** rolling-origin backtest with 44 origins (Dec 2014 – Sep 2025), 20 series and 12 horizons.
- **Result:** the ensemble cuts error by about **25%** compared with the baseline (MAPE 21.8% vs 29.1% across all series; 16.9% for the whole country). One month ahead the error is about 6%.
- **Honest limit:** the advantage over the baseline disappears at about 11–12 months, and errors are largest in shock years (COVID, the 2021–22 boom and the 2023–24 fall).
- **Uncertainty:** every forecast comes with an 80% range based on the model's own past errors at each horizon.

![Forecast page](docs/images/forecast.png)

| File | Contents |
|---|---|
| `data/forecast.csv` | Last 36 months of actuals plus the 12-month forecast with an 80% range, per region |
| `data/forecast_backtest.csv` | Backtest error (MAPE) per model, region and horizon |
| `data/forecast_models.csv` | Overall score of each model and which one is used |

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

## How the automation works
`.github/workflows/update-data.yml` runs on the 2nd, 10th and 20th of every month, and whenever the pipeline code changes. It downloads the latest data, re-trains the forecast models, and commits the CSVs only if something changed. You can also run it manually from the **Actions** tab with **Run workflow**.

## Run locally
```bash
pip install -r requirements.txt
python scripts/finland_vacancies.py   # download data (and quick-look charts)
python scripts/forecast.py            # backtest models and write the forecast (about 20 s)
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
scripts/forecast.py                 models, backtest and 12-month forecast
notebooks/forecasting.ipynb         forecasting analysis, explained step by step
data/                               CSV files read by Power BI (updated automatically)
docs/                               Power BI build guides (PDF) and dashboard screenshots
```

## Skills demonstrated
Python (requests, pandas, scikit-learn, scipy) · time-series forecasting and backtesting · REST API (PxWeb, JSON-stat) · GitHub Actions automation · Power Query · DAX · Power BI dashboard design · labour market data analysis · documentation

## Author
Rabiul Islam, MSc student in ICT (Data Analytics), University of Turku · [github.com/rislam21](https://github.com/rislam21)
