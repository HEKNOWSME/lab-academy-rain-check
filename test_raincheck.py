import json

import pytest

from raincheck import between, load_days, longest_dry_spell, main, rainy_days, report, total_rain


def day(date, rain, tmax=25.0):
    return {"date": date, "tmax": tmax, "tmin": 15.0, "rain": rain}


def write(tmp_path, dates, rain, units="mm"):
    data = {"daily_units": {"precipitation_sum": units},
            "daily": {"time": dates, "temperature_2m_max": [25.0] * len(dates),
                      "temperature_2m_min": [15.0] * len(dates), "precipitation_sum": rain}}
    path = tmp_path / "weather.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_totals_skip_missing_readings():
    days = [day("2024-03-01", 14.7), day("2024-03-02", None), day("2024-03-03", 0.2)]
    assert total_rain(days) == 14.9
    assert rainy_days(days) == 1


def test_longest_dry_spell_finds_the_longest_run_not_the_last():
    rain = [0, 0, 0, 5, 0, 0, 2, 0.5, 0.9]
    days = [day(f"2024-01-0{i + 1}", r) for i, r in enumerate(rain)]
    assert longest_dry_spell(days) == (3, "2024-01-01", "2024-01-03")


def test_a_missing_reading_breaks_a_dry_spell():
    days = [day("2024-01-01", 0), day("2024-01-02", None), day("2024-01-03", 0)]
    assert longest_dry_spell(days)[0] == 1


def test_between_includes_both_ends():
    days = [day(f"2024-01-0{i}", 1) for i in range(1, 6)]
    assert [d["date"] for d in between(days, "2024-01-02", "2024-01-04")] == ["2024-01-02", "2024-01-03", "2024-01-04"]


def test_report_compares_same_dates_in_complete_earlier_years(tmp_path):
    dates = ["2022-03-01", "2022-03-02", "2023-03-01", "2023-03-02", "2024-03-01", "2024-03-02"]
    result = report(load_days(write(tmp_path, dates, [1, 1, 3, 3, 5, 0])), "2024-03-01", "2024-03-02")
    assert result["rain_mm"] == 5
    assert result["past_years"] == {"years": 2, "average_rain_mm": 4.0, "driest_mm": 2, "wettest_mm": 6,
                                    "years_with_less_rain": 1}


def test_a_period_the_file_does_not_fully_cover_is_refused(tmp_path):
    days = load_days(write(tmp_path, ["2024-03-01", "2024-03-02"], [1, 2]))
    with pytest.raises(ValueError, match="covers only"):
        report(days, "2024-03-01", "2024-03-31")


def test_bad_files_give_clear_errors(tmp_path):
    with pytest.raises(ValueError, match="inch"):
        load_days(write(tmp_path, ["2024-03-01"], [1], units="inch"))
    path = tmp_path / "other.json"
    path.write_text('{"hourly": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="daily"):
        load_days(path)


def test_command_line_prints_and_writes_json(tmp_path, capsys):
    path = write(tmp_path, ["2023-03-01", "2024-03-01"], [2, 4])
    out = tmp_path / "report.json"
    assert main([str(path), "--from", "2024-03-01", "--to", "2024-03-01", "--json", str(out)]) == 0
    assert "Rain: 4 mm" in capsys.readouterr().out
    assert json.loads(out.read_text(encoding="utf-8"))["past_years"]["average_rain_mm"] == 2.0
    assert main([str(tmp_path / "missing.json"), "--from", "2024-03-01", "--to", "2024-03-01"]) == 1
