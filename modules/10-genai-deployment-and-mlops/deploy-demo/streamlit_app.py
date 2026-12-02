"""Step 7: a web page anyone can use, no code needed (slide 41).

Run:  streamlit run streamlit_app.py
A browser tab opens. Move the sliders, the answer updates.
Nothing typed into the page is logged or stored.
"""
import joblib
import pandas as pd
import streamlit as st

# Load the saved pipeline once and keep it in memory (caching, slide 39)
@st.cache_resource
def load_model():
    return joblib.load("model.joblib")


model = load_model()

# Page title and one line of help
st.title("Which penguin is this?")
st.write("Move the sliders to describe a penguin. The model guesses its species.")

# One slider per measurement: label, smallest, largest, starting value
culmen_length = st.slider("Bill length (mm)", 30.0, 60.0, 44.0)
culmen_depth = st.slider("Bill depth (mm)", 13.0, 22.0, 17.0)
flipper_length = st.slider("Flipper length (mm)", 170, 235, 200)
body_mass = st.slider("Body mass (g)", 2700, 6300, 4200)

# Put the four numbers into a one-row table, same columns as training
one_penguin = pd.DataFrame(
    [
        {
            "culmen_length_mm": culmen_length,
            "culmen_depth_mm": culmen_depth,
            "flipper_length_mm": flipper_length,
            "body_mass_g": body_mass,
        }
    ]
)

# Ask the model
species = model.predict(one_penguin)[0]
probabilities = model.predict_proba(one_penguin)[0]
confidence = probabilities.max()

# Show the answer
st.subheader("Prediction: " + species)
st.write("Confidence: " + str(round(confidence * 100)) + "%")

# Show how sure it is about each species
chances = pd.DataFrame({"species": model.classes_, "probability": probabilities})
st.bar_chart(chances, x="species", y="probability")
