---
title: Why I built a dashboard of Finland's job market
date: 2026-12-19
summary: Finland's job market data is open, but spread over many tables. Here is why I built one place for it, how it works, and what surprised me.
tags: Article
---

When I started looking for work in data and AI in Finland, I wanted simple answers: **where are the jobs, how hard is the competition in my field, and what happens to graduates?** The data exists. KEHA Centre and Statistics Finland publish it openly. But it is spread over many tables, two agencies and several statistics that are easy to mix up.

So I built one place for it.

## How it works

- **Automated pipeline.** Python scripts download the newest data from the StatFin API every month. GitHub Actions runs everything, so nobody has to update it by hand.
- **Quality gate.** 51 automatic checks run before anything is published: regions must add up to the whole country, no months may be missing, and the forecast must make sense. If one check fails, nothing changes on the site.
- **Forecast with honest testing.** A 12-month forecast, tested on 44 past starting points. The site also shows where past forecasts went wrong.
- **For people, not only analysts.** A career compass for students, a regions map, a month selector back to 2009, and everything in Finnish and English.

## What surprised me

- **Competition differs hugely by field.** In public job listings, ICT has well over 100 jobseekers per vacancy, while health and welfare has around 11. Many ICT jobs are posted elsewhere, so the real gap is smaller, but the difference is still striking.
- **The 2021–22 hiring boom has fully reversed.** Vacancies are back near their lowest levels in years.
- **Regions move differently.** Some regions gain vacancies while others lose a quarter of theirs in the same year.

## What's next

I add a short automatic report every month, and I plan to write about specific topics, for example what the data means for international students.

If you have feedback or ideas, I'd love to hear from you. You can find me on [LinkedIn](https://www.linkedin.com/in/rabiul-islam24) or [GitHub](https://github.com/rislam21).

*– Rabiul Islam*
