import pandas as pd

SENSORS = ["temperature", "vibration", "pressure", "power_draw"]

def make_features(df):
    df = df.sort_values(["asset_id", "hour"]).copy()
    out = []
    for _, g in df.groupby("asset_id"):
        g = g.copy()
        for s in SENSORS:
            for w in (24, 72):
                g[f"{s}_mean_{w}"] = g[s].rolling(w, min_periods=6).mean()
                g[f"{s}_std_{w}"] = g[s].rolling(w, min_periods=6).std()
            g[f"{s}_slope_24"] = g[s].rolling(24, min_periods=6).mean().diff(24)
        out.append(g)
    return pd.concat(out).dropna()