# ASTRA: data and analysis code

**Paper:** Multi-Environment Sensor Characterization of the ASTRA Edge Irrigation Node With Kalman Filtering and Traceable Decisions

**Author:** Rahas Sharma, Kendriya Vidyalaya No. 1 Akhnoor, Jammu, India  
**Contact:** rahas.sudan10@gmail.com  
**Status:** Prepared for submission to IEEE Transactions on AgriFood Electronics. It extends a conference paper presented at IEEE INDICON 2026.

---

## Datasets

| File | Description |
|------|-------------|
| `D1_indoor_bench_capture.csv` | Indoor bench I — 3–4 Aug 2026, 24.5 h, 295 samples (moisture, soil temp, air temp, humidity) |
| `D2_indoor_bench_log.xlsx` | Indoor bench II — 6–7 Oct 2026, 34.7 h, 414 samples (moisture, soil temp, air temp, humidity, EC) |
| `D3_outdoor_firebase_export.json` | Outdoor field capture — 12–28 Oct 2026, 16 days, 3,957 samples (moisture, soil temp, air temp, humidity, EC, illuminance) |
| `D4_decision_log.csv` | Decision log — 28 Oct – 3 Nov 2026, 6 days, 5,471 events (source, action, reason, moisture value, band, check) |

All four original datasets are included in this package.

D1 is also publicly available at: https://github.com/astraindicon-beep/ASTRA_INDICON

---

## Scripts

Python 3. Install the dependencies with `pip install -r requirements.txt`. The datasets are read from the script folder unless `ASTRA_DATA` points elsewhere.

| Script | Output | Paper items |
|--------|--------|-------------|
| `astra_data.py` | Shared loaders and Kalman filter. Masks firmware default values in D3 | All |
| `analyze_sensors.py` | `stats_sensors.json` | Sec. V-A, V-C, V-D, V-E; Table III |
| `analyze_kalman.py` | `stats_kalman.json` | Sec. V-F; Table IV |
| `analyze_declog.py` | `stats_declog.json` | Sec. V-G; Table V |
| `counterfactual.py` | Printed results | Sec. V-H; Table VI |
| `sensing_chain.py` | Printed results | Sec. V-B (August raw-count map and bench noise) |
| `make_figures.py` | `figures/*.pdf` | Figs. 3-6 |
| `parse_declog.py` | CSV from the decision-log PDF export | Preparation of D4 |
| `simulate_projection.py` | `stats_projection.json` | Water-balance simulation; not reported in this paper |

Figs. 1-2 are drawn in the manuscript source.

## How to reproduce

```bash
pip install -r requirements.txt
python analyze_sensors.py
python analyze_kalman.py
python analyze_declog.py
python counterfactual.py .
python sensing_chain.py D1_indoor_bench_capture.csv
python make_figures.py
```

The replay in Sec. V-H is open loop on one log from one node; see the paper for its limits.
