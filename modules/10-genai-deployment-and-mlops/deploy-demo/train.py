"""Step 1: train a model and save it to a file.

Run:  python train.py
Makes: model.joblib
"""
import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# The four measurements the model will use
FEATURES = [
    "culmen_length_mm",
    "culmen_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]

# The column we want to predict
TARGET = "species"

# Read the data from the CSV file
penguins = pd.read_csv("penguins_size.csv")

# X = the measurements, y = the answer
X = penguins[FEATURES]
y = penguins[TARGET]

# Keep 25% back to test the model on penguins it has never seen
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.25,
    random_state=42,
    stratify=y,
)

# The pipeline: every step the data goes through, in order
model = Pipeline(
    steps=[
        ("fill_missing", SimpleImputer(strategy="median")),  # 2 rows have gaps
        ("scale", StandardScaler()),                         # put columns on one scale
        ("classify", LogisticRegression(max_iter=1000)),     # the model itself
    ]
)

# Train every step in one call
model.fit(X_train, y_train)

# How good is it on the held-back penguins?
test_accuracy = model.score(X_test, y_test)
print("Test accuracy:", round(test_accuracy, 3))

# Save the whole pipeline (fill gaps + scale + model) to one file
joblib.dump(model, "model.joblib")
print("Saved model.joblib")
