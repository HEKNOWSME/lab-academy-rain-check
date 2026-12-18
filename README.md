# Rain check

> **Lab Academy starter.** This is the tested reference build of Python Labs for AI Engineers, Lab 11:
> [Lab 11: ship it](https://claudistack.vercel.app/learn/python-for-ai-labs/lab-11-ship-it). Start your own copy with **Use this template** above, or:
>
> ```bash
> gh repo create my-rain-check --template HEKNOWSME/lab-academy-rain-check --public --clone
> ```
>
> Then follow the lesson: run the tests, push, and watch GitHub Actions go green. Make it yours by changing
> one thing the lesson's *Your project* asks for, and keep the tests passing.

A command-line tool for a farming cooperative: how did this season's rain compare with the same dates in
other years? It reads daily weather saved from the free [Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api),
checks the file, and reports total rain, rainy days, the longest dry spell and the hottest day, against every
earlier year the file covers. Only the Python standard library is needed.

```text
$ python raincheck.py kigali.json --from 2024-03-01 --to 2024-05-31
Rain check, 2024-03-01 to 2024-05-31 (92 days)
  Rain: 197.8 mm on 39 rainy days (1 mm or more)
  Same dates, 24 earlier years: average 296.3 mm (from 198.5 to 462.8); 0 of 24 years had less rain
  Longest dry spell: 14 days, 2024-03-06 to 2024-03-19
  Hottest day: 2024-03-22, 29.7 °C
```

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt     # only pytest, for the tests
pytest -q                           # 8 passed
python raincheck.py kigali.json --from 2024-09-01 --to 2024-12-31 --json report.json
```

## Get data for your own place

Open this address in a browser (change latitude, longitude and dates) and save the page as `myplace.json`:

```text
https://archive-api.open-meteo.com/v1/archive?latitude=-1.95&longitude=30.06&start_date=2000-01-01&end_date=2024-12-31&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=Africa%2FKigali
```

## Limits

The values are **modelled** (a weather reanalysis on a grid of about 10 km), not readings from a rain gauge
in a field: good for comparing years, not for one farm's exact rainfall. A period that the file does not cover
completely is refused, and earlier years count only when the file covers their dates completely.

## Data

Weather data by [Open-Meteo.com](https://open-meteo.com/), CC BY 4.0.
