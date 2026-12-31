"""
Trains the wait-time model from smart_queue_dataset.csv and saves wait_model.joblib.

For every token it works out what was true when that person ARRIVED (people
already waiting, counters open, time of day) and learns how long they waited.
It is tested on the latest 20% of days, which it never trains on.

Run:
  python Train_Wait.py --csv "<path to smart_queue_dataset.csv>"
"""
import argparse

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

FEATURES = ["area", "people_waiting", "open_counters", "hour", "weekday"]


def build_features(df):
    parts = []
    for area, g in df.groupby("queue_id"):
        g = g.sort_values("arrival_time", kind="stable").reset_index(drop=True)
        t = g["arrival_time"].to_numpy()
        start = g["service_start"].to_numpy()
        # waiting = arrived before me, and not called yet when I arrived
        called = np.searchsorted(np.sort(start), t, side="right") - (start <= t)
        waiting = np.clip(np.arange(len(g)) - called, 0, None)

        # open counters = counters that called anyone in the hour before I arrived
        hour = np.timedelta64(60, "m")
        opened = np.zeros(len(g), dtype=int)
        for _, c in g.groupby("counter_id"):
            s = np.sort(c["service_start"].to_numpy())
            opened += np.searchsorted(s, t, "left") > np.searchsorted(s, t - hour, "left")

        parts.append(pd.DataFrame({
            "area": area,
            "people_waiting": waiting,
            "open_counters": np.clip(opened, 1, None),
            "hour": g["arrival_time"].dt.hour + g["arrival_time"].dt.minute / 60,
            "weekday": g["arrival_time"].dt.dayofweek,
            "day": g["arrival_time"].dt.normalize(),
            "service_min": (g["service_end"] - g["service_start"]).dt.total_seconds() / 60,
            "wait_min": (g["service_start"] - g["arrival_time"]).dt.total_seconds() / 60,
        }))
    return pd.concat(parts, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default="wait_model.joblib")
    a = ap.parse_args()

    df = pd.read_csv(a.csv, parse_dates=["arrival_time", "service_start", "service_end"])
    n = len(df)
    df = df.dropna(subset=["arrival_time", "service_start", "service_end"])
    df = df[(df.service_start >= df.arrival_time) & (df.service_end >= df.service_start)]
    print(f"Rows: {n:,}   usable: {len(df):,}")

    d = build_features(df)
    areas = sorted(d["area"].unique())
    d["area"] = d["area"].map({x: i for i, x in enumerate(areas)})

    days = np.sort(d["day"].unique())
    cut = days[int(len(days) * 0.8)]
    tr, te = d[d.day < cut], d[d.day >= cut]
    print(f"Train: {len(tr):,} tokens   Test: {len(te):,} tokens (from {pd.Timestamp(cut).date()})")

    model = HistGradientBoostingRegressor(
        max_iter=300, learning_rate=0.06, random_state=0,
        categorical_features=[0],
        # more people -> never a shorter wait; more counters -> never a longer one
        monotonic_cst=[0, 1, -1, 0, 0])
    model.fit(tr[FEATURES].to_numpy(float), tr["wait_min"])
    pred = np.clip(model.predict(te[FEATURES].to_numpy(float)), 0, None)

    service = tr.groupby("area")["service_min"].mean()
    formula = te.people_waiting * te.area.map(service).fillna(service.mean()) / te.open_counters
    mae = mean_absolute_error(te.wait_min, pred)
    mae_f = mean_absolute_error(te.wait_min, formula)
    mae_0 = mean_absolute_error(te.wait_min, np.full(len(te), tr.wait_min.mean()))

    print("\nAverage error on the test days (lower is better)")
    print(f"  Always guess the average wait: {mae_0:6.2f} min")
    print(f"  Simple formula:                {mae_f:6.2f} min")
    print(f"  Trained model:                 {mae:6.2f} min")
    busy = (te.people_waiting >= 3).to_numpy()
    if busy.any():
        print(f"  When 3+ are waiting:  formula {mean_absolute_error(te.wait_min[busy], formula[busy]):.2f}"
              f"   model {mean_absolute_error(te.wait_min[busy], pred[busy]):.2f} min")
    print(f"\nActual wait in the test days: average {te.wait_min.mean():.1f}, longest {te.wait_min.max():.1f} min")
    if mae >= mae_f:
        print("NOTE: the model did not beat the simple formula. Keep the formula in the app.")

    print("\nPeople waiting seen in training, per area:")
    limits = {}
    for i, name in enumerate(areas):
        s = tr[tr.area == i]
        if s.empty:
            continue
        limits[name] = int(s.people_waiting.max())
        print(f"  {name}: 0 to {limits[name]} people, up to {int(s.open_counters.max())} counters")

    joblib.dump({"model": model, "areas": areas, "max_people": limits, "mae": float(mae)}, a.out)
    print(f"\nSaved {a.out}")


if __name__ == "__main__":
    main()
