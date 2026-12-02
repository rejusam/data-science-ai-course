"""Step 3: automatic checks. CI runs these on every push.

Run:  pytest -q
If any check fails, the new version is not deployed.
"""
import joblib
import pandas as pd
from fastapi.testclient import TestClient

# A real penguin from the data file (row 1, an Adelie)
ADELIE = {
    "culmen_length_mm": 39.1,
    "culmen_depth_mm": 18.7,
    "flipper_length_mm": 181,
    "body_mass_g": 3750,
}


def test_model_file_loads():
    # The saved file must open
    model = joblib.load("model.joblib")
    assert model is not None


def test_model_is_accurate_enough():
    # The model must still be good on the whole data set
    model = joblib.load("model.joblib")
    penguins = pd.read_csv("penguins_size.csv")
    X = penguins[["culmen_length_mm", "culmen_depth_mm", "flipper_length_mm", "body_mass_g"]]
    y = penguins["species"]
    accuracy = model.score(X, y)
    assert accuracy >= 0.90


def test_api_predicts_adelie(monkeypatch):
    # Give the app a test token, then load it
    monkeypatch.setenv("API_TOKEN", "test-token")
    import importlib
    import app
    importlib.reload(app)
    client = TestClient(app.app)

    # Send one penguin with the right token
    response = client.post("/predict", json=ADELIE, headers={"x-token": "test-token"})
    assert response.status_code == 200
    assert response.json()["species"] == "Adelie"


def test_api_refuses_wrong_token(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test-token")
    import importlib
    import app
    importlib.reload(app)
    client = TestClient(app.app)

    # Wrong token must be refused
    response = client.post("/predict", json=ADELIE, headers={"x-token": "guess"})
    assert response.status_code == 401


def test_api_refuses_nonsense_input(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test-token")
    import importlib
    import app
    importlib.reload(app)
    client = TestClient(app.app)

    # A penguin with negative weight must be rejected before the model sees it
    bad_penguin = dict(ADELIE)
    bad_penguin["body_mass_g"] = -5
    response = client.post("/predict", json=bad_penguin, headers={"x-token": "test-token"})
    assert response.status_code == 422


def test_streamlit_page_shows_a_prediction():
    # Run the Streamlit page without a browser and read what it shows
    from streamlit.testing.v1 import AppTest
    page = AppTest.from_file("streamlit_app.py").run()
    assert not page.exception
    assert page.subheader[0].value.startswith("Prediction: ")
