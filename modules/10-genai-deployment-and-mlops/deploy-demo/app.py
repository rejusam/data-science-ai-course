"""Step 2: serve the saved model as a web API.

Run:  uvicorn app:app --reload
Open: http://127.0.0.1:8000/docs   (a page where you can try it)

Security: the API asks for a token. The token is read from the
environment variable API_TOKEN, never written in the code.
    export API_TOKEN=pick-a-long-random-string
No penguin measurements are logged or stored.
"""
import os

import joblib
import pandas as pd
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

# Load the trained pipeline once, when the server starts
model = joblib.load("model.joblib")

# Read the secret token from the environment (None if not set)
API_TOKEN = os.environ.get("API_TOKEN")

# Create the web app
app = FastAPI(title="Penguin species API")


class Penguin(BaseModel):
    """What one request must contain. Field rules reject nonsense input."""

    culmen_length_mm: float = Field(gt=0, lt=100)
    culmen_depth_mm: float = Field(gt=0, lt=50)
    flipper_length_mm: float = Field(gt=0, lt=300)
    body_mass_g: float = Field(gt=0, lt=10000)


@app.get("/health")
def health():
    """A quick 'are you alive?' check. Monitoring tools call this."""
    return {"status": "ok"}


@app.post("/predict")
def predict(penguin: Penguin, x_token: str = Header(default="")):
    """Take one penguin's measurements, return the predicted species."""

    # Refuse to run if the server was started without a token
    if API_TOKEN is None:
        raise HTTPException(status_code=500, detail="Server has no API_TOKEN set")

    # Refuse callers who did not send the right token
    if x_token != API_TOKEN:
        raise HTTPException(status_code=401, detail="Wrong or missing token")

    # Turn the request into a one-row table, same columns as training
    one_row = pd.DataFrame([penguin.model_dump()])

    # Ask the pipeline for its answer
    species = model.predict(one_row)[0]

    # Ask how sure it is (highest probability)
    probabilities = model.predict_proba(one_row)[0]
    confidence = float(probabilities.max())

    return {"species": species, "confidence": round(confidence, 3)}
