# ACWR from heart rate

Acute:chronic workload ratio (EWMA) from my Garmin and Polar activities, all activity types.
The Streamlit app shows my daily training load from heart rate, the 7-day and 28-day EWMA and the ACWR from April 2025 to April 2026.

The app is deployed on Streamlit Community Cloud: (link coming soon)

## Files

- `app.py`: the Streamlit app (chart, heart-rate bands, EWMA model).
- `requirements.txt`: Python packages for the app.
- `build_daily_load.py`: reads the activity files and writes the daily load.
- `acwr_ewma.ipynb`: the same EWMA, ACWR and chart as a notebook.
- `data/daily_load.csv`: date, minutes in heart-rate bands 1-7, `hr_exertion`, `excluded`.
- `data/excluded_sessions.csv`: sessions left out because of poor heart-rate coverage.

## Method

1. Parse FIT / TCX / GPX files (also `.gz`): time and heart rate only, never GPS.
2. Count only time while the watch timer runs (FIT timer events, TCX laps). Inside the timer a heart-rate value lasts until the next sample for up to 60 s (Garmin) or 10 s (Polar); longer gaps are missing. Files without a timer split at gaps over 30 s.
3. Use sessions from 2025-03-19 (local day, Europe/Budapest).
4. Remove duplicates (same session on Polar and Garmin): the copy with good coverage wins, then Polar over Garmin.
5. Exclude a session if heart rate covers less than 80% of its timer time. Its whole day becomes missing, not 0.
6. HR exertion = minutes in each band x weight (HRmax 195): 25-45% x1, 45-55% x1, 55-65% x1.2, 65-75% x1.5, 75-85% x2.2, 85-95% x4.5, 95-105% x9. Days without sessions are rest days (0).
7. EWMA 7 and 28 days (`ewm(alpha=2/(N+1), adjust=False)`) with excluded days removed, ACWR = EWMA7 / EWMA28. Days before 2025-04-16 are marked "Building the baseline (data starts 19 Mar 2025)".

## Rebuild the CSV

```bash
pip install fitdecode
```

```bash
python build_daily_load.py path/to/activity/files
```

This rewrites `data/daily_load.csv` and `data/excluded_sessions.csv`.

## Run the app locally

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

Raw activity files contain GPS and are never committed (`.gitignore` blocks `.fit`, `.tcx`, `.gpx` and `.gz`).
