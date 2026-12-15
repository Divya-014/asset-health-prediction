from ml.simulator import simulate_asset
from ml.features import make_features

raw = simulate_asset(1, "pump", will_fail=True, seed=1)
feats = make_features(raw)
print(feats.shape)
print(feats.columns.tolist()[:8])

import json
meta = json.load(open("models/model_metadata.json"))
print(all(f in feats.columns for f in meta["features"]))