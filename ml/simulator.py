import numpy as np
import pandas as pd

BASE = {"pump": (60, 2.0, 5.0, 15), "chiller": (45, 1.5, 8.0, 120),
        "generator": (75, 3.0, 4.0, 200), "ahu": (35, 1.0, 3.0, 30),
        "elevator": (40, 1.2, 2.0, 25)}

def simulate_asset(asset_id, asset_type, days=120, will_fail=True, seed=0):
    rng = np.random.default_rng(seed)
    n = days * 24
    t = np.arange(n)
    bt, bv, bp, bw = BASE[asset_type]
    fail_h = int(rng.integers(int(n * .6), n)) if will_fail else None
    onset = fail_h - int(rng.integers(5 * 24, 15 * 24)) if will_fail else n + 1
    prog = np.clip((t - onset) / max(1, (fail_h or n) - onset), 0, 1) if will_fail else np.zeros(n)
    df = pd.DataFrame({
        "asset_id": asset_id, "asset_type": asset_type, "hour": t,
        "temperature": bt + 3*np.sin(2*np.pi*t/24) + rng.normal(0, 1.2, n) + 20*prog**2,
        "vibration": bv + rng.normal(0, .25, n) + 4*prog**2,
        "pressure": bp + rng.normal(0, .15, n) - 1.5*prog,
        "power_draw": bw + rng.normal(0, bw*.03, n) + bw*.15*prog,
    })
    spikes = rng.choice(n, size=max(1, n // 400), replace=False)
    df.loc[spikes, "vibration"] += rng.uniform(1, 2)
    if will_fail:
        df = df[df.hour < fail_h].copy()
        df["hours_to_failure"] = fail_h - df.hour
    else:
        df["hours_to_failure"] = np.nan
    return df.sample(frac=.98, random_state=seed).sort_values("hour")