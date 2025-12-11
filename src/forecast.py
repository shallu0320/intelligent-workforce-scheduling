# src/forecast.py
import pandas as pd

def simple_hourly_forecast(df_requests):
    """
    Naive forecast using historical mean by weekday+hour.
    Returns table with expected_requests for each (weekday,hour).
    """
    df = df_requests.copy()
    df["hour"] = df["datetime"].dt.hour
    df["weekday"] = df["datetime"].dt.weekday
    table = df.groupby(["weekday","hour"])["requests"].mean().reset_index()
    table.rename(columns={"requests":"expected_requests"}, inplace=True)
    return table

def generate_forecast_for_date(target_date, df_requests):
    """
    Build hourly forecast rows for the target_date (24 rows).
    """
    table = simple_hourly_forecast(df_requests)
    start = pd.to_datetime(target_date).normalize()
    rows = []
    for h in range(24):
        dt = start + pd.Timedelta(hours=h)
        weekday = dt.weekday()
        match = table[(table["weekday"]==weekday) & (table["hour"]==h)]
        expected = float(match["expected_requests"].values[0]) if len(match) else 0.0
        rows.append({"datetime": dt, "expected_requests": expected})
    return pd.DataFrame(rows)
