"""Use the trained model: give it one penguin, get its species.

Run:  python predict.py 39.1 18.7 181 3750
      (bill length mm, bill depth mm, flipper length mm, body mass g)
"""
import sys

import joblib
import pandas as pd

# Load the model that train.py saved
model = joblib.load("model.joblib")

# Stop with a clear message if the four numbers are missing
if len(sys.argv) != 5:
    print("Give 4 numbers: bill length, bill depth, flipper length, body mass")
    print("Example: 39.1 18.7 181 3750")
    sys.exit(1)

# Read the four numbers typed after "predict.py"
bill_length = float(sys.argv[1])
bill_depth = float(sys.argv[2])
flipper_length = float(sys.argv[3])
body_mass = float(sys.argv[4])

# Put them in a one-row table with the same column names as training
one_penguin = pd.DataFrame(
    [
        {
            "culmen_length_mm": bill_length,
            "culmen_depth_mm": bill_depth,
            "flipper_length_mm": flipper_length,
            "body_mass_g": body_mass,
        }
    ]
)

# Ask the model
species = model.predict(one_penguin)[0]
print("Predicted species:", species)
