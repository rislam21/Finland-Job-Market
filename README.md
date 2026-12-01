# Finland Job Market Dashboard

An automatically updated analysis of job vacancies and jobseekers in Finland by region and occupation, 2009 to the present.

**Pipeline:** StatFin PxWeb API → Python (GitHub Actions, monthly) → CSV in this repo → Power BI (scheduled refresh)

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
| `data/vacancies_region_occupation.csv` | Region × occupation (ISCO 4-digit), last 24 months, vacancies + jobseekers |
| `data/last_updated.csv` | When the data was last refreshed and the latest month |

## How the automation works
`.github/workflows/update-data.yml` runs on the 2nd, 10th and 20th of every month. It downloads the latest data and commits the CSVs only if something changed. You can also run it manually from the **Actions** tab with **Run workflow**.

## Run locally
```bash
pip install -r requirements.txt
python scripts/finland_vacancies.py
```

## Power BI
In Power BI Desktop choose **Get data → Web** and use these raw file links:
```
https://raw.githubusercontent.com/rislam21/finland-job-market/main/data/vacancies_region_monthly.csv
https://raw.githubusercontent.com/rislam21/finland-job-market/main/data/vacancies_region_occupation.csv
https://raw.githubusercontent.com/rislam21/finland-job-market/main/data/last_updated.csv
```
After publishing to the Power BI Service, set up a scheduled refresh under the semantic model's settings. No gateway is needed.

## Dashboard pages
1. **Overview:** national trend, latest month, change vs. the same month last year
2. **Regions:** map and ranking of Finland's regions
3. **Occupations:** top occupations per region
4. **Data & AI jobs:** demand for data, AI and software roles
5. **Labour shortage:** jobseekers per vacancy by occupation and region
