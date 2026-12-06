# AIM-02 Acoustic Anomaly Detection

**Name:** Gabilan  **Student No.:** TUPM-26-2636
**Course:** Exploratory Data Science, Technological University of the Philippines, Manila

A Flask web application and analysis pipeline that compares **sound measurements from industrial machines**
(fan, pump, slider, valve) across known conditions (**normal** vs **abnormal**). It builds on my Activity 10 Flask app
(registration/login with hashed passwords, roles, profile upload, student CRUD) and adds a protected dashboard,
research views, and exported graphs, animations and tables.

> **Data status.** The data committed in this repository is a **synthetic demo** (`data_source = synthetic_demo`) so
> the project runs immediately. The pipeline is written for real recordings: see
> [Using a real dataset](#using-a-real-dataset). Replace the demo data before the final submission.

## What it does

1. **Load** WAV recordings (or a table of acoustic features) with sampling rate, machine ID and condition label.
2. **Extract** 16 clip-level features: RMS, peak, crest factor, zero-crossing rate, kurtosis, skewness, spectral
   centroid / bandwidth / roll-off / flatness / entropy, dominant frequency, spectral flux, three band-energy ratios.
3. **Clean**: standardise labels, drop duplicates, invalidate impossible values, impute missing values per machine type
   (never using the label), flag robust outliers but keep them (in anomaly detection the unusual clips are the signal).
4. **Analyse**: Mann-Whitney U with Benjamini-Hochberg correction, Cohen's d and single-feature AUROC per machine type;
   Isolation Forest and Mahalanobis detectors **trained on normal clips only** and tested on held-out normal + abnormal clips.
5. **Visualise**: 8 static graphs and 3 animations (GIF + MP4) in `outputs/`, a dashboard with filters, feature
   distributions and an animated sound-window chart.

## Project structure

```
EDS_TUPM-26-2636_Gabilan/
├── app.py                 # Flask entry point: routes, auth, protected dashboard / research / output views
├── main.py                # optional pipeline runner (python main.py ...)
├── models.py, forms.py    # accounts and validated forms (from Activity 10)
├── analysis/
│   ├── config.py          # paths, feature list, captions
│   ├── loading.py         # feature CSV / WAV-folder loading
│   ├── features.py        # feature extraction (numpy + scipy)
│   ├── cleaning.py        # cleaning steps + summary log
│   ├── stats.py           # tests, effect sizes, anomaly detectors
│   ├── visualization.py   # static graphs and animations
│   ├── synthetic.py       # synthetic demo sound generator (demo only)
│   ├── dashboard.py       # data helpers for the dashboard
│   └── pipeline.py        # end-to-end pipeline
├── templates/             # base layout, auth pages, dashboard, research views, Activity 10 pages
├── static/                # css/style.css, js/dashboard.js, images/, uploads/ (not committed)
├── data/                  # raw/, processed/, samples/ (+ data/README.md)
├── outputs/
│   ├── static/            # 8 exported graphs (.png), served only to logged-in users
│   ├── animations/        # 3 exported animations (.gif and .mp4), served only to logged-in users
│   └── tables/            # saved numerical results and cleaning summary (.csv)
├── tests/test_analysis.py
├── docs/Lab10_Flask_Answers.md
├── requirements.txt
└── .gitignore
```

## Setup and run

Requires Python 3.11+ (tested for the pipeline on 3.12.3).

```powershell
py -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python main.py                   # (optional) regenerate data + outputs, about 1 minute
python app.py                    # http://127.0.0.1:5000/
```

1. Open `/register`. **The first account becomes the admin**; later ones are viewers (Activity 10 behaviour).
2. Log in. You land on `/dashboard`. Graphs, Animations and Tables are in the navigation bar.
3. Optional: set a real secret key first (`$env:SECRET_KEY="long-random-string"` in PowerShell).

`outputs/` is **not** public static content: `/outputs/<kind>/<file>` requires login, only serves `.png`, `.gif`/`.mp4`
and `.csv` from three whitelisted folders, and blocks path traversal.

If you change `models.py` after a first run, delete `instance/app.db` so the tables are recreated.

## Using a real dataset

**Option A: WAV recordings (e.g. MIMII).** Arrange or point to a folder like
`<machine_type>/<id_xx>/<normal|abnormal>/*.wav` (the MIMII layout works as it is):

```powershell
python main.py --wav-dir D:\datasets\mimii
python main.py --wav-dir D:\datasets\mimii --max-per-group 100    # quicker trial run
```

Features are extracted per clip, one example clip per machine type and condition is copied to `data/samples/`
(for spectra and the sliding-window animation), and everything else runs as usual. Keep the WAVs themselves out of Git.

**Option B: a table of features.** CSV with the columns `clip_id, machine_type, machine_id, condition, sampling_rate`
plus the feature columns named in `analysis/config.py`:

```powershell
python main.py --features-csv my_features.csv
```

Without waveforms the spectra/spectrogram graphs and the two waveform animations are skipped; the feature-space
animation is still produced. Then update `data/README.md` with the source, licence and citation.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Requirement checklist

| Requirement | Where |
|---|---|
| `app.py` Flask entry point; optional `main.py` | `app.py`, `main.py` |
| `models.py`, `forms.py` from Activity 10 | kept; password minimum raised to 8 characters |
| `analysis/` loading, filtering, cleaning, statistics, visualization | `analysis/` |
| `templates/`: layout, auth, protected dashboard, research views | `base.html`, `login/register.html`, `dashboard.html`, `research_*.html` |
| `static/`: CSS, JavaScript, animations, images | `static/css`, `static/js/dashboard.js`, `static/images` |
| `data/`: original and cleaned dataset | `data/raw/`, `data/processed/` |
| `outputs/static/` (>= 3 graphs, protected) | 8 PNGs |
| `outputs/animations/` (>= 2 animations, protected) | 3 animations (GIF + MP4) |
| `outputs/tables/` results + cleaning summary | 6 CSV files |
| `requirements.txt`, `README.md`, `.gitignore` | this repository |

## Changes compared with Activity 10

- Login now lands on the dashboard and honours a safe `next` parameter (same-site only).
- New protected routes: `/dashboard`, `/research/graphs|animations|tables`, `/outputs/<kind>/<file>`, `/plot/distribution.png`, `/api/window-features`.
- Dashboard filters are validated against whitelists before use.
- Activity 10 features (students CRUD, roles, profile image upload, CSRF, hashed passwords) are unchanged.

## Testing status

- **Verified:** the full pipeline ran end to end and the 9 unit tests pass (Python 3.12.3).
- **Smoke-tested with stand-ins:** the new routes were exercised with a Flask test client using stub versions of
  Flask-Login / Flask-SQLAlchemy / Flask-WTF (anonymous users redirected to login, logged-in users served, bad filter
  values rejected, path traversal returns 404). The real extensions could not be installed offline, so
  **register / login / profile upload have not been run in this version. Please run them once locally** before submitting.
