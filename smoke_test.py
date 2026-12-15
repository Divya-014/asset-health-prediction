import json
import joblib
import numpy as np
import pandas as pd
import sklearn

print("scikit-learn version:", sklearn.__version__)

# 1. Load the metadata
with open("models/model_metadata.json") as f:
    meta = json.load(f)
print("Expected sklearn version:", meta["sklearn_version"])
features = meta["features"]
print("Number of features:", len(features))

# 2. Load both models
failure_model = joblib.load("models/failure_model.joblib")
rul_model = joblib.load("models/rul_model.joblib")
print("Both models loaded OK")

# 3. Make one fake row of sensor features (in the exact order from metadata)
healthy = {
    "temperature_mean_24": 60, "temperature_std_24": 1.5,
    "temperature_mean_72": 60, "temperature_std_72": 1.5,
    "temperature_slope_24": 0,
    "vibration_mean_24": 2.0, "vibration_std_24": 0.3,
    "vibration_mean_72": 2.0, "vibration_std_72": 0.3,
    "vibration_slope_24": 0,
    "pressure_mean_24": 5.0, "pressure_std_24": 0.2,
    "pressure_mean_72": 5.0, "pressure_std_72": 0.2,
    "pressure_slope_24": 0,
    "power_draw_mean_24": 15, "power_draw_std_24": 0.5,
    "power_draw_mean_72": 15, "power_draw_std_72": 0.5,
    "power_draw_slope_24": 0,
}

# Same asset, but running hot and shaking a lot
failing = dict(healthy)
failing.update({
    "temperature_mean_24": 75, "temperature_mean_72": 70,
    "temperature_slope_24": 8,
    "vibration_mean_24": 5.5, "vibration_mean_72": 4.0,
    "vibration_slope_24": 2.0,
    "pressure_mean_24": 4.0, "pressure_slope_24": -0.8,
})

X = pd.DataFrame([healthy, failing])[features]

# 4. Predict
prob = failure_model.predict_proba(X)[:, 1]
rul = rul_model.predict(X)

for name, p, r in zip(["healthy", "failing"], prob, rul):
    print(f"{name:8s} -> failure probability: {p:.2f}, "
          f"health score: {round(100 * (1 - p))}, RUL: {r:.0f} hours")