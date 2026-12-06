# Data folder

| Path | Content |
|---|---|
| `raw/acoustic_features_raw.csv` | Original table before cleaning: one row per sound clip with `clip_id, machine_type, machine_id, condition, sampling_rate, duration_s, snr_db, data_source` and 16 acoustic features. |
| `processed/acoustic_features_clean.csv` | Final cleaned table used by the dashboard (adds `outlier_flag`). |
| `samples/<machine>_<condition>.wav` | One short example waveform per machine type and condition, used for spectra, spectrograms and the sliding-window animation. |

## IMPORTANT: what the committed data is

The committed files were produced by `python main.py --demo`. They come from **synthetic** machine sounds
(`analysis/synthetic.py`) so the project runs out of the box. `data_source` is `synthetic_demo` and the dashboard
shows a "Demo data" banner. **They are not real recordings** and do not satisfy the "actual acoustic information"
requirement by themselves. Before submitting, replace them with a real dataset (see the main README,
"Using a real dataset") and re-run the pipeline.

## Suggested real dataset

MIMII Dataset (Purohit et al., 2019): sounds of fans, pumps, slide rails and valves, with machine IDs, normal/abnormal
labels and 16 kHz sampling. It is distributed on Zenodo; check the licence on the Zenodo record before committing any
part of it (it was published under a Creative Commons licence that requires attribution). If redistribution is not
allowed, keep the WAV files out of Git (they are ignored by `.gitignore`) and commit only your derived feature table.
