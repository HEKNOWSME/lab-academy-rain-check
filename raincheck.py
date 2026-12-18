"""Rain check: how did this season's rain compare with other years?

    python raincheck.py kigali.json --from 2024-09-01 --to 2024-12-31
    python raincheck.py kigali.json --from 2024-09-01 --to 2024-12-31 --json report.json

Reads daily weather saved from the Open-Meteo historical weather API (JSON), checks it, and reports total
rain, rainy days, the longest dry spell and the hottest day for a period, compared with the same dates in
every earlier year of the file. Only the Python standard library is needed.
"""
from __future__ import annotations

import argparse
import json
import sys

# ---------------------------------------------------------------- load

FIELDS = {"time": "date", "temperature_2m_max": "tmax", "temperature_2m_min": "tmin", "precipitation_sum": "rain"}


def load_days(path):
    """Read an Open-Meteo daily JSON file into a list of days: {"date", "tmax", "tmin", "rain"}."""
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    if "daily" not in data:
        raise ValueError("not an Open-Meteo daily file: no 'daily' section")
    daily = data["daily"]
    missing = [name for name in FIELDS if name not in daily]
    if missing:
        raise ValueError(f"missing daily values: {', '.join(missing)}")
    lengths = {len(daily[name]) for name in FIELDS}
    if len(lengths) != 1:
        raise ValueError("daily lists have different lengths")
    units = data.get("daily_units", {})
    if units.get("precipitation_sum", "mm") != "mm":
        raise ValueError(f"rain must be in mm, not {units['precipitation_sum']}")
    days = []
    for values in zip(*(daily[name] for name in FIELDS)):
        days.append(dict(zip(FIELDS.values(), values)))
    return days


# ---------------------------------------------------------------- measure

def between(days, start, end):
    """The days from start to end, both included (dates as 'YYYY-MM-DD' text)."""
    return [day for day in days if start <= day["date"] <= end]


def total_rain(days):
    """Total rain in mm; days without a reading are skipped."""
    return round(sum(day["rain"] for day in days if day["rain"] is not None), 1)


def rainy_days(days, threshold=1.0):
    """Days with at least `threshold` mm of rain."""
    return sum(1 for day in days if day["rain"] is not None and day["rain"] >= threshold)


def longest_dry_spell(days, threshold=1.0):
    """Longest run of consecutive days with less than `threshold` mm: (length, first date, last date)."""
    best, run, start = (0, None, None), 0, None
    for day in days:
        if day["rain"] is not None and day["rain"] < threshold:
            run += 1
            if run == 1:
                start = day["date"]
            if run > best[0]:
                best = (run, start, day["date"])
        else:
            run = 0
    return best


def hottest_day(days):
    """The day with the highest maximum temperature, or None."""
    known = [day for day in days if day["tmax"] is not None]
    return max(known, key=lambda day: day["tmax"]) if known else None


def summary(days):
    dry = longest_dry_spell(days)
    hot = hottest_day(days)
    return {"days": len(days), "rain_mm": total_rain(days), "rainy_days": rainy_days(days),
            "longest_dry_spell": {"days": dry[0], "from": dry[1], "to": dry[2]},
            "hottest": {"date": hot["date"], "tmax": hot["tmax"]} if hot else None}


# ---------------------------------------------------------------- compare

def same_dates_other_years(days, start, end):
    """Total rain over the same calendar dates in every earlier year that the file covers completely.

    A period may cross the new year (September to January): its end moves with its start.
    """
    first_year, years = int(days[0]["date"][:4]), {}
    span = int(end[:4]) - int(start[:4])
    for year in range(first_year, int(start[:4])):
        a, b = f"{year}{start[4:]}", f"{year + span}{end[4:]}"
        part = between(days, a, b)
        if part and part[0]["date"] == a and part[-1]["date"] == b:
            years[year] = total_rain(part)
    return years


def report(days, start, end):
    period = between(days, start, end)
    if not period:
        raise ValueError(f"no days between {start} and {end} in the file")
    if period[0]["date"] != start or period[-1]["date"] != end:
        raise ValueError(f"the file covers only {period[0]['date']} to {period[-1]['date']} of this period")
    result = {"from": start, "to": end, **summary(period)}
    past = same_dates_other_years(days, start, end)
    if past:
        average = round(sum(past.values()) / len(past), 1)
        drier = sum(1 for value in past.values() if value < result["rain_mm"])
        result["past_years"] = {"years": len(past), "average_rain_mm": average,
                                "driest_mm": min(past.values()), "wettest_mm": max(past.values()),
                                "years_with_less_rain": drier}
    return result


def describe(result):
    lines = [f"Rain check, {result['from']} to {result['to']} ({result['days']} days)",
             f"  Rain: {result['rain_mm']} mm on {result['rainy_days']} rainy days (1 mm or more)"]
    past = result.get("past_years")
    if past:
        lines.append(f"  Same dates, {past['years']} earlier years: average {past['average_rain_mm']} mm "
                     f"(from {past['driest_mm']} to {past['wettest_mm']}); "
                     f"{past['years_with_less_rain']} of {past['years']} years had less rain")
    dry = result["longest_dry_spell"]
    if dry["days"]:
        lines.append(f"  Longest dry spell: {dry['days']} days, {dry['from']} to {dry['to']}")
    if result["hottest"]:
        lines.append(f"  Hottest day: {result['hottest']['date']}, {result['hottest']['tmax']} °C")
    return "\n".join(lines)


# ---------------------------------------------------------------- cli

def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare a period's rain with the same dates in earlier years.")
    parser.add_argument("file", help="Open-Meteo daily JSON file")
    parser.add_argument("--from", dest="start", required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--to", dest="end", required=True, help="last day, YYYY-MM-DD")
    parser.add_argument("--json", dest="out", help="also write the report to this JSON file")
    args = parser.parse_args(argv)
    try:
        result = report(load_days(args.file), args.start, args.end)
    except (OSError, ValueError) as error:
        print(f"Rain check: {error}", file=sys.stderr)
        return 1
    print(describe(result))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
    return 0


# ---------------------------------------------------------------- run
if __name__ == "__main__":
    sys.exit(main())
