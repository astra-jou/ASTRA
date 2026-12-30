"""Raw-value map and bench noise for Section V-B.
Usage: python sensing_chain.py D1_indoor_bench_capture.csv"""
import sys
import numpy as np
import pandas as pd

d = pd.read_csv(sys.argv[1])
slope, offset = np.polyfit(d.moisture_raw, d.moisture_pct, 1)
v = d[d.soil_temp_c > -100].moisture_pct.reset_index(drop=True)
resid = v - v.rolling(5, center=True, min_periods=1).mean()
R = float((resid ** 2).sum() / (len(v) - 1))
print(f"raw values {d.moisture_raw.min()}..{d.moisture_raw.max()}")
print(f"map m = {offset:.2f} - {abs(slope):.4f} c")
print(f"whole-record R {R:.4f}, sigma {np.sqrt(R):.3f}")
