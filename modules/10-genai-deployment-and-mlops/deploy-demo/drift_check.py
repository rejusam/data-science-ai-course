"""Step 4: monitoring. Has the new data drifted away from the training data?

Run:  python drift_check.py
The 'new' data here is made up: we take real penguins and add 400 g to
every body mass, as if a new scale was badly calibrated.
"""
import pandas as pd
from scipy.stats import ks_2samp

# The data the model was trained on
training_data = pd.read_csv("penguins_size.csv").dropna()

# Made-up "this month's" data: same penguins, body mass shifted by 400 g
new_data = training_data.copy()
new_data["body_mass_g"] = new_data["body_mass_g"] + 400

# Below this p-value we call it drift
ALERT_LEVEL = 0.01

columns_to_check = [
    "culmen_length_mm",
    "culmen_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]

for column in columns_to_check:
    # KS test: are these two sets of numbers from the same distribution?
    result = ks_2samp(training_data[column], new_data[column])
    p_value = result.pvalue

    if p_value < ALERT_LEVEL:
        verdict = "DRIFT - check the data, maybe retrain"
    else:
        verdict = "ok"

    print(f"{column:20s} p = {p_value:.4f}   {verdict}")
