"""Open-loop replay of invariants R7-R9 on D4 and of the Kalman stage on D3.
Usage: python counterfactual.py <folder with D3, D4 and astra_data.py>"""
import os, re, sys
sys.path.append(sys.argv[1]); os.environ["ASTRA_DATA"] = sys.argv[1]
from astra_data import *

df = load_d4().sort_values("t", kind="stable").reset_index(drop=True)
df["action"] = df.action.str.strip()

# firmware-commanded runs
runs, on = [], None
for _, r in df[df.source == "Firmware"].iterrows():
    if r.action == "Pump ON":
        on = r
    elif on is not None:
        runs.append(dict(t0=on.t, t1=r.t, m0=on.moist, m1=r.moist, fs="failsafe" in r.reason))
        on = None
runs = pd.DataFrame(runs)
runs["min"] = (runs.t1 - runs.t0).dt.total_seconds() / 60
night = (runs.t0 >= "2026-10-28 23:00") & (runs.t1 <= "2026-10-29 08:30")
print("runs", len(runs), "failsafe", int(runs.fs.sum()), "night", int(night.sum()),
      "total on h", round(runs["min"].sum() / 60, 2), "night on h", round(runs["min"][night].sum() / 60, 2))

# R7: trip at the end of a 30-min run whose rise is below the margin
full = runs["min"] >= 29.5
for d in (1, 2, 5):
    trip = full & ((runs.m1 - runs.m0) < d)
    first = runs[night & trip].head(1)
    print("R7 margin", d, "full runs", int(full.sum()), "trips", int(trip.sum()), "night", int((trip & night).sum()),
          "other", int((trip & ~night).sum()), "first night trip", str(first.t1.iloc[0]) if len(first) else None)

# R7 latched at its first night trip (margin 1): later night runs prevented
trip = runs[night & full & ((runs.m1 - runs.m0) < 1)].iloc[0]
later = runs[night & (runs.t0 >= trip.t1)]
print("R7 latched: later night runs", len(later), "hours", round(later["min"].sum() / 60, 2))

# R8: restarts attempted right after a failsafe stop, and a latched replay of the night
fw = df[df.source == "Firmware"].reset_index()
for d in (1, 2, 5):
    n = blocked = 0
    for a, b in zip(fw.itertuples(), fw.iloc[1:].itertuples()):
        if "failsafe" in a.reason and b.action == "Pump ON":
            mid = df.loc[a.index + 1:b.index]
            ack = mid.source.isin(["Farmer Override", "Farmer Response"]).any()
            n += 1
            blocked += not (ack or b.moist >= a.moist + d)
    first = fw[fw.reason.str.contains("failsafe") & (fw.t >= "2026-10-28 23:00")].iloc[0]
    later = df.loc[first["index"] + 1:]
    free = later[later.source.isin(["Farmer Override", "Farmer Response"]) |
                 ((later.source == "Firmware") & (later.moist >= first.moist + d))].iloc[0]
    held = runs[(runs.t0 >= first.t) & (runs.t1 <= free.t)]
    print("R8 margin", d, "restarts", n, "blocked", blocked, "night latch", str(first.t), "->", str(free.t),
          free.source, "cycles held", len(held), "on h avoided", round(held["min"].sum() / 60, 2))

# R9 proxy: backend input unchanged for longer than W minutes
be = df[df.source == "backend_engine"].copy()
be["v"] = be.reason.str.extract(r"[Mm]oisture (\d+(?:\.\d+)?)%")[0].astype(float)
be = be[be.v.notna()]
run = (be.v != be.v.shift()).cumsum()
age = (be.t - be.groupby(run).t.transform("first")).dt.total_seconds() / 60
g = be.groupby(run).agg(v=("v", "first"), t0=("t", "min"), t1=("t", "max"))
stale = run == (g.t1 - g.t0).idxmax()
for w in (15, 30, 60):
    rej = age > w
    print("R9 W", w, "rows", len(be), "rejected", int(rej.sum()), "episodes", int(run[rej].nunique()),
          "46% rows", int(stale.sum()), "46% rejected", int((rej & stale).sum()))

# snapshot mismatch: would a common value change the comparison?
we = df[df.source == "Watering Engine"].copy()
we["v"] = we.reason.str.extract(r"[Mm]oisture (\d+(?:\.\d+)?)%")[0].astype(float)
we["th"] = we.reason.str.extract(r"the (\d+)% threshold")[0].astype(float)
we = we[we.v.notna()]
big = we[(we.v - we.moist).abs() > 5]
th = big[big.th.notna()]
big_b = big[big.band.notna()]
lo_hi = big_b.band.str.split("–", expand=True).astype(float)
zone = lambda x: np.where(x <= lo_hi[0], 0, np.where(x >= lo_hi[1], 2, 1))
print("mismatch rows", len(we), "over5", len(big), "with threshold", len(th),
      "threshold side flips", int(((th.v < th.th) != (th.moist < th.th)).sum()),
      "with band", len(big_b), "band zone differs", int((zone(big_b.v) != zone(big_b.moist)).sum()))

# Kalman stage on D3: same decision rules on raw and filtered index,
# over the same contiguous valid runs (24 samples or more) as analyze_kalman.py
d3 = load_d3(include_tail=False)
dist = (d3.t >= pd.Timestamp("2026-10-14 12:00", tz=TZ)) & (d3.t < pd.Timestamp("2026-10-15 17:28", tz=TZ))
valid = ((d3.moisture > 0) & (d3.moisture < 100) & ~dist).values
gap = d3.t.diff().dt.total_seconds().fillna(300).values
sid = np.cumsum((gap > 900) | ~valid)
runs3 = [np.where((sid == s) & valid)[0] for s in np.unique(sid[valid])]
runs3 = [d3.moisture.values[r] for r in runs3 if len(r) >= 24]
n = sum(len(z) for z in runs3)
filt = {"raw": runs3}
for name, Q in (("Q", 0.01), ("Qstar", 0.3)):
    filt[name] = [kalman_1d(z, Q, 0.4732)[0] for z in runs3]

def band(x, lo, hi):
    out, on = np.zeros(len(x), bool), False
    for i, v in enumerate(x):
        if v <= lo: on = True
        elif v >= hi: on = False
        out[i] = on
    return out

rules = {f"th{t}": (lambda x, t=t: x < t) for t in (35, 45, 50, 55, 60)}
rules.update({f"band{a}-{b}": (lambda x, a=a, b=b: band(x, a, b)) for a, b in ((45, 65), (50, 70), (55, 75))})
print("replay samples", n, "runs", len(runs3))
total = {k: 0 for k in filt}
for name, f in rules.items():
    o = {k: [f(z) for z in v] for k, v in filt.items()}
    row = []
    for k in filt:
        sw = int(sum((np.diff(a.astype(int)) != 0).sum() for a in o[k]))
        diff = int(sum((a != b).sum() for a, b in zip(o[k], o["raw"])))
        row += [k, sw, round(100 * diff / n, 2)]
        if name.startswith("th"): total[k] += sw
    print(name, row)
print("threshold switches", total)
